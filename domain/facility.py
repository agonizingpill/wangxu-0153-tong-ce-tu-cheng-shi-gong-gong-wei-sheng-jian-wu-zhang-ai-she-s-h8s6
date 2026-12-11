"""公共卫生间名录。"""
from domain.inputs import fail, integer, number, one, rows, text


def register_facility(conn, body, role):
    facility = text(body, 'facility')
    block = text(body, 'block')
    alias = text(body, 'alias')
    door = integer(body, 'door', 50,160)
    slope = number(body, 'slope', 0,1)
    room = text(body, 'room')
    if room not in ('all_gender','women','men'):
        fail('Use the signed room type',400,'room_category')

    row_id = conn.execute(
        'INSERT INTO facilities (facility, block, alias, door, slope, room) VALUES (?, ?, ?, ?, ?, ?)',
        (facility, block, alias, door, slope, room,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT facility, block, alias, door, slope, room FROM facilities WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def facility_record(conn, body, role):
    facility = text(body, 'facility')
    item = one(
        conn,
        'SELECT * FROM facilities WHERE facility=?',
        (facility,),
        'Unknown facilities reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def block_facilities(conn, body, role):
    block = text(body, 'block')

    data = rows(
        conn,
        'SELECT facility,alias,room FROM facilities WHERE block=? ORDER BY facility  LIMIT 100',
        (block,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def door_options(conn, body, role):
    minimum = integer(body, 'minimum', 50,160)

    # 退管旧址仍保留登记门宽，必须先按在册状态过滤，否则门更宽的旧址
    # 会占满结果，真正可用的在册公厕反而被挤掉。
    data = rows(
        conn,
        "SELECT facility,door FROM facilities WHERE state='managed' AND door>=? ORDER BY door DESC,facility  LIMIT 100",
        (minimum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def slope_options(conn, body, role):
    maximum = number(body, 'maximum', 0,1)

    data = rows(
        conn,
        'SELECT facility,slope FROM facilities WHERE slope<=? ORDER BY slope,facility  LIMIT 100',
        (maximum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def category_access(conn, body, role):
    block = text(body, 'block')

    data = rows(
        conn,
        'SELECT room,count(*) AS units FROM facilities WHERE block=? GROUP BY room  LIMIT 100',
        (block,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def retired_locations(conn, body, role):

    data = rows(
        conn,
        "SELECT facility,alias,revision FROM facilities WHERE state='retired' ORDER BY facility  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def alias_search(conn, body, role):
    alias = text(body, 'alias')

    data = rows(
        conn,
        'SELECT facility,block,door FROM facilities WHERE instr(lower(alias),lower(?))>0 ORDER BY facility  LIMIT 100',
        (alias,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def retire_facility(conn, body, role):
    facility = text(body, 'facility')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM facilities WHERE facility=?',
        (facility,),
    )
    if previous['state'] != 'managed':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE facilities SET state=?, revision=revision+1 WHERE facility=?',
        ('retired', facility),
    )

    return dict(one(
        conn,
        'SELECT facility, state, revision FROM facilities WHERE facility=?',
        (facility,),
    ))
