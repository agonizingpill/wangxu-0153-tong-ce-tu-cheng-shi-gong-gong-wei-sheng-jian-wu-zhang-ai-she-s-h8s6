"""实际开放与突发暂停。"""
from domain.inputs import fail, integer, one, rows, text


def announce_opening(conn, body, role):
    opening = text(body, 'opening')
    facility = text(body, 'facility')
    begin = integer(body, 'begin')
    end = integer(body, 'end')
    source = text(body, 'source')
    if begin>=end:
        fail('Opening end must follow its start',400,'opening_range')

    row_id = conn.execute(
        'INSERT INTO openings (opening, facility, begin, end, source) VALUES (?, ?, ?, ?, ?)',
        (opening, facility, begin, end, source,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT opening, facility, begin, end, source FROM openings WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def opening_record(conn, body, role):
    opening = text(body, 'opening')
    item = one(
        conn,
        'SELECT * FROM openings WHERE opening=?',
        (opening,),
        'Unknown openings reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def daily_hours(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        'SELECT opening,begin,end FROM openings WHERE facility=? ORDER BY begin,opening  LIMIT 100',
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def nearby_hours(conn, body, role):
    begin = integer(body, 'begin')
    end = integer(body, 'end')

    data = rows(
        conn,
        'SELECT facility,opening,end FROM openings WHERE begin<=? AND end>? ORDER BY end,facility  LIMIT 100',
        (begin, end,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def source_notices(conn, body, role):
    source = text(body, 'source')

    data = rows(
        conn,
        'SELECT opening,facility,revision FROM openings WHERE source=? ORDER BY opening  LIMIT 100',
        (source,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def cancelled_hours(conn, body, role):

    data = rows(
        conn,
        "SELECT opening,facility FROM openings WHERE state='cancelled' ORDER BY opening  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def planned_duration(conn, body, role):
    facility = text(body, 'facility')
    min = integer(body, 'min', 1,10000)

    data = rows(
        conn,
        'SELECT opening,end-begin AS duration FROM openings WHERE facility=? AND end-begin>=? ORDER BY begin  LIMIT 100',
        (facility, min,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def shutdown_notices(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        'SELECT closure,facility,begin,end FROM closures WHERE facility=? ORDER BY begin  LIMIT 100',
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def cancel_opening(conn, body, role):
    opening = text(body, 'opening')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM openings WHERE opening=?',
        (opening,),
    )
    if previous['state'] != 'announced':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE openings SET state=?, revision=revision+1 WHERE opening=?',
        ('cancelled', opening),
    )

    return dict(one(
        conn,
        'SELECT opening, state, revision FROM openings WHERE opening=?',
        (opening,),
    ))



def close_interval(conn, body, role):
    closure = text(body, 'closure')
    facility = text(body, 'facility')
    begin = integer(body, 'begin')
    end = integer(body, 'end')
    reason = text(body, 'reason')
    if begin>=end:
        fail('Specify a positive period for a facility closure',400,'closure_range')

    row_id = conn.execute(
        'INSERT INTO closures (closure, facility, begin, end, reason) VALUES (?, ?, ?, ?, ?)',
        (closure, facility, begin, end, reason,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT closure, facility, begin, end, reason FROM closures WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}




def open_at(conn,facility,minute):
    blocked=conn.execute('SELECT 1 FROM closures WHERE facility=? AND begin<=? AND end>?',(facility,minute,minute)).fetchone()
    if blocked:
        return None
    row=conn.execute("SELECT * FROM openings WHERE facility=? AND begin<=? AND end>? AND state='announced' ORDER BY begin DESC,opening LIMIT 1",(facility,minute,minute)).fetchone()
    return dict(row) if row else None
