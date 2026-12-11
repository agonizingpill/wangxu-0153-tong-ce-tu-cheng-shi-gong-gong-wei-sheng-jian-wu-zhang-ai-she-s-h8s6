"""街区步行接入点。"""
from domain.inputs import fail, integer, one, rows, text


def register_block(conn, body, role):
    block = text(body, 'block')
    district = text(body, 'district')
    x = integer(body, 'x', -300,300)
    y = integer(body, 'y', -300,300)
    accessible_paths = integer(body, 'accessible_paths', 1,20)


    row_id = conn.execute(
        'INSERT INTO walk_blocks (block, district, x, y, accessible_paths) VALUES (?, ?, ?, ?, ?)',
        (block, district, x, y, accessible_paths,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT block, district, x, y, accessible_paths FROM walk_blocks WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def block_record(conn, body, role):
    block = text(body, 'block')
    item = one(
        conn,
        'SELECT * FROM walk_blocks WHERE block=?',
        (block,),
        'Unknown walk blocks reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def district_grid(conn, body, role):
    district = text(body, 'district')

    data = rows(
        conn,
        'SELECT block,x,y FROM walk_blocks WHERE district=? ORDER BY block  LIMIT 100',
        (district,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def path_inventory(conn, body, role):
    district = text(body, 'district')

    data = rows(
        conn,
        'SELECT district,sum(accessible_paths) AS paths FROM walk_blocks WHERE district=? GROUP BY district  LIMIT 100',
        (district,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def reachable_columns(conn, body, role):
    left = integer(body, 'left', -300,300)
    right = integer(body, 'right', -300,300)

    data = rows(
        conn,
        "SELECT block,y FROM walk_blocks WHERE x BETWEEN ? AND ? AND state='reachable' ORDER BY y,block  LIMIT 100",
        (left, right,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def crossing_rows(conn, body, role):
    low = integer(body, 'low', -300,300)
    high = integer(body, 'high', -300,300)

    data = rows(
        conn,
        'SELECT block,x FROM walk_blocks WHERE y BETWEEN ? AND ? ORDER BY x,block  LIMIT 100',
        (low, high,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def closed_crossings(conn, body, role):

    data = rows(
        conn,
        "SELECT block,version FROM walk_blocks WHERE state='blocked' ORDER BY block  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def multiple_paths(conn, body, role):
    floor = integer(body, 'floor', 1,20)

    data = rows(
        conn,
        'SELECT block,accessible_paths FROM walk_blocks WHERE accessible_paths>=? ORDER BY accessible_paths DESC,block  LIMIT 100',
        (floor,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def close_crossing(conn, body, role):
    block = text(body, 'block')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM walk_blocks WHERE block=?',
        (block,),
    )
    if previous['state'] != 'reachable':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['version'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE walk_blocks SET state=?, version=version+1 WHERE block=?',
        ('blocked', block),
    )

    return dict(one(
        conn,
        'SELECT block, state, version FROM walk_blocks WHERE block=?',
        (block,),
    ))
