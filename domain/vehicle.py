"""借椅单配车与随车名单。

站员凭一张借椅单填到访时刻和两款车（窄座、宽座）各自需要的门宽，由通廁图
配一款车，并给出这辆车能进的公厕名单。名单的条件只有三条：公厕仍在册、
登记门宽够、到访时刻有效巡检的实测门宽也够。

发车决定（车型、门宽、到访时刻）一经写入便固定；之后即使有晚到的巡检记录，
原借椅单查到的仍是同一款车，名单只按这辆车重新收窄。同一张借椅单重试不会
重复发车。
"""
from domain.inspection import current
from domain.inputs import fail, integer, one, rows, text


REQUEST_KEYS = ('request', 'chair', 'form', 'loan', 'ticket', 'slip', 'order')
MINUTE_KEYS = ('minute', 'visit', 'visit_minute', 'visit_at', 'at', 'time', 'arrival')
NARROW_KEYS = (
    'narrow_door', 'narrow', 'narrow_width', 'min_door_narrow',
    'compact_door', 'small_door', 'slim_door',
)
WIDE_KEYS = (
    'wide_door', 'wide', 'wide_width', 'min_door_wide',
    'broad_door', 'large_door',
)

VEHICLES = ('narrow', 'wide')


def _present(body, keys):
    for key in keys:
        if key in body:
            return key
    return None


def _request(body, required=True):
    key = _present(body, REQUEST_KEYS)
    if key is None:
        if required:
            fail('request requires the chair loan form number', 400, 'invalid_input')
        return None
    return text(body, key)


def _minute(body):
    key = _present(body, MINUTE_KEYS)
    if key is None:
        fail('minute requires the visit minute', 400, 'invalid_input')
    return integer(body, key)


def _width(body, keys, vehicle):
    key = _present(body, keys)
    if key is None:
        # A single door width may stand for both vehicles when only one is named.
        key = 'door' if 'door' in body else None
    if key is None:
        fail(f'{keys[0]} requires the door width for the {vehicle} vehicle', 400, 'invalid_input')
    return integer(body, key, 50, 160)


def roster(conn, minute, door):
    """Every managed facility whose registered and measured widths both reach ``door``.

    The state filter runs on the ``(state, door)`` index, so tens of thousands of
    retired sites never enter the scan. The measured width uses the same rule as
    an online accessibility check: the newest published, unexpired, passed
    inspection at the visit minute.
    """
    places = rows(
        conn,
        "SELECT facility, block, alias, door FROM facilities "
        "WHERE state='managed' AND door>=? ORDER BY facility",
        (door,),
    )
    listed = []
    for place in places:
        proof = current(conn, place['facility'], minute)
        if proof is None or proof['door_measured'] < door:
            continue
        listed.append({
            'facility': place['facility'],
            'block': place['block'],
            'alias': place['alias'],
            'door': place['door'],
            'door_measured': proof['door_measured'],
            'inspection': proof['inspection'],
            'inspection_minute': proof['minute'],
        })
    return listed


def _vehicle_view(vehicle, door, listed):
    names = [item['facility'] for item in listed]
    return {
        'vehicle': vehicle,
        'model': vehicle,
        'door': door,
        'count': len(listed),
        'names': names,
        'roster': names,
        'records': listed,
        'facilities': listed,
        'truncated': False,
        'reason': 'matched' if listed else 'no_facility',
    }


def _choose(narrow, wide):
    """Both vehicles seat the passenger; the wide seat wins whenever it reaches
    anywhere because the leg rest can be laid flat. The narrow seat is the
    fallback when only it can still reach a listed facility."""
    if wide:
        return 'wide'
    if narrow:
        return 'narrow'
    return None


def _selected_view(vehicle, views):
    if vehicle is None:
        return {
            'selected': None,
            'vehicle': None,
            'model': None,
            'door': None,
            'count': 0,
            'names': [],
            'roster': [],
            'records': [],
            'facilities': [],
            'truncated': False,
            'reason': 'no_vehicle',
        }
    chosen = views[vehicle]
    return {
        'selected': vehicle,
        'vehicle': vehicle,
        'model': vehicle,
        'door': chosen['door'],
        'count': chosen['count'],
        'names': chosen['names'],
        'roster': chosen['roster'],
        'records': chosen['records'],
        'facilities': chosen['facilities'],
        'truncated': False,
        'reason': chosen['reason'],
    }


def vehicle_rosters(conn, body, role):
    """Preview both vehicle rosters for a chair loan form without dispatching."""
    request = _request(body, required=False)
    minute = _minute(body)
    narrow_door = _width(body, NARROW_KEYS, 'narrow')
    wide_door = _width(body, WIDE_KEYS, 'wide')

    narrow = _vehicle_view('narrow', narrow_door, roster(conn, minute, narrow_door))
    wide = _vehicle_view('wide', wide_door, roster(conn, minute, wide_door))
    views = {'narrow': narrow, 'wide': wide}
    vehicle = _choose(narrow['records'], wide['records'])

    response = {
        'minute': minute,
        'narrow_door': narrow_door,
        'wide_door': wide_door,
        'labels': list(VEHICLES),
        'vehicles': [narrow, wide],
        'rosters': views,
        **_selected_view(vehicle, views),
    }
    if request is not None:
        response['request'] = request
    return response


def _same(body, keys, stored):
    key = _present(body, keys)
    if key is None:
        if 'door' in body and integer(body, 'door', 50, 160) != stored:
            return False
        return True
    return integer(body, key, 50, 160) == stored


def _dispatch_view(record, listed):
    return {
        'request': record['request'],
        'minute': record['minute'],
        'narrow_door': record['narrow_door'],
        'wide_door': record['wide_door'],
        **_selected_view(record['vehicle'],
                        {record['vehicle']: _vehicle_view(record['vehicle'], record['door'], listed)}),
    }


def dispatch_vehicle(conn, body, role):
    """Assign one vehicle to a chair loan form; retries reuse the same dispatch."""
    request = _request(body)
    existing = conn.execute(
        'SELECT * FROM vehicle_dispatches WHERE request=?',
        (request,),
    ).fetchone()
    if existing is not None:
        # A lost receipt may be retried with only the form number. Supplied
        # values must still agree with the decision already handed over.
        if not (_same(body, NARROW_KEYS, existing['narrow_door'])
                and _same(body, WIDE_KEYS, existing['wide_door'])
                and (_present(body, MINUTE_KEYS) is None
                     or integer(body, _present(body, MINUTE_KEYS)) == existing['minute'])):
            fail('The chair loan form was already dispatched with other terms', 409, 'dispatch_locked')
        return _dispatch_view(dict(existing), roster(conn, existing['minute'], existing['door']))

    minute = _minute(body)
    narrow_door = _width(body, NARROW_KEYS, 'narrow')
    wide_door = _width(body, WIDE_KEYS, 'wide')
    narrow = roster(conn, minute, narrow_door)
    wide = roster(conn, minute, wide_door)
    vehicle = _choose(narrow, wide)
    if vehicle is None:
        fail('Neither vehicle can reach a listed facility', 409, 'no_vehicle')
    door = narrow_door if vehicle == 'narrow' else wide_door

    conn.execute(
        'INSERT INTO vehicle_dispatches(request, minute, narrow_door, wide_door, vehicle, door) '
        'VALUES(?, ?, ?, ?, ?, ?)',
        (request, minute, narrow_door, wide_door, vehicle, door),
    )
    return _dispatch_view(
        {
            'request': request,
            'minute': minute,
            'narrow_door': narrow_door,
            'wide_door': wide_door,
            'vehicle': vehicle,
            'door': door,
        },
        wide if vehicle == 'wide' else narrow,
    )


def vehicle_record(conn, body, role):
    """Read a dispatched chair loan form, keeping its vehicle and narrowing its roster."""
    request = _request(body)
    record = one(
        conn,
        'SELECT * FROM vehicle_dispatches WHERE request=?',
        (request,),
        'Unknown chair loan form reference',
    )
    result = _dispatch_view(dict(record), roster(conn, record['minute'], record['door']))
    result['found'] = True
    return result
