"""多路召回与设施导航凭证。"""
from domain.inputs import fail, integer, number, one, rows, text


def save_navigation(conn, body, role):
    request = text(body, 'request')
    x = integer(body, 'x', -300,300)
    y = integer(body, 'y', -300,300)
    minute = integer(body, 'minute')
    radius = integer(body, 'radius', 1,150)
    min_door = integer(body, 'min_door', 50,160)
    max_slope = number(body, 'max_slope', 0,1)
    need = text(body, 'need')
    query = text(body, 'query')
    available=search_access(conn,body,role)
    if not available['candidates']:
        fail('No verified match for current accessibility and operating hours',code='no_verified_access')
    picked=available['candidates'][0]

    row_id = conn.execute(
        'INSERT INTO access_requests (request, x, y, minute, radius, min_door, max_slope, need, query) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (request, x, y, minute, radius, min_door, max_slope, need, query,),
    ).lastrowid
    conn.execute('UPDATE access_requests SET selected=?,block_version=?,facility_revision=?,inspection=?,inspection_revision=?,opening=?,opening_revision=? WHERE request=?',(picked['facility'],picked['block_version'],picked['facility_revision'],picked['inspection'],picked['inspection_revision'],picked['opening'],picked['opening_revision'],request))
    recorded = one(
        conn,
        'SELECT request, x, y, minute, radius, min_door, max_slope, need, query FROM access_requests WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def request_record(conn, body, role):
    request = text(body, 'request')
    item = one(
        conn,
        'SELECT * FROM access_requests WHERE request=?',
        (request,),
        'Unknown access requests reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def requests_nearby(conn, body, role):
    low = integer(body, 'low', -300,300)
    high = integer(body, 'high', -300,300)

    data = rows(
        conn,
        'SELECT request,selected,minute FROM access_requests WHERE x BETWEEN ? AND ? ORDER BY minute  LIMIT 100',
        (low, high,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def equipment_demand(conn, body, role):

    data = rows(
        conn,
        'SELECT need,count(*) AS demand FROM access_requests GROUP BY need ORDER BY demand DESC  LIMIT 100',
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def navigation_history(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        'SELECT request,minute,state FROM access_requests WHERE selected=? ORDER BY minute,request  LIMIT 100',
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def rechecked_navigation(conn, body, role):

    data = rows(
        conn,
        "SELECT request,inspection,opening FROM access_requests WHERE state='review' ORDER BY request  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def request_opening_proofs(conn, body, role):
    opening = text(body, 'opening')

    data = rows(
        conn,
        'SELECT request,opening,opening_revision FROM access_requests WHERE opening=? ORDER BY request  LIMIT 100',
        (opening,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.inspection import current
from domain.opening import open_at


def search_access(conn,body,role):
    x=integer(body,'x',-300,300);y=integer(body,'y',-300,300);minute=integer(body,'minute');radius=integer(body,'radius',1,150)
    width=integer(body,'min_door',50,160);slope=number(body,'max_slope',0,1);need=text(body,'need');alias=text(body,'query').casefold()
    places=rows(conn,"SELECT f.*,b.x,b.y,b.version AS block_version FROM facilities f JOIN walk_blocks b USING(block) WHERE f.state='managed' AND b.state='reachable' ORDER BY f.facility")
    near=[];names=[];approved={}
    for place in places:
        d=((x-place['x'])**2+(y-place['y'])**2)**0.5
        proof=current(conn,place['facility'],minute); times=open_at(conn,place['facility'],minute)
        if not proof or not times or d>radius or place['slope']>slope or min(place['door'],proof['door_measured'])<width or need not in proof['features'].split(','):
            continue
        item=dict(facility=place['facility'],distance=round(d,4),block_version=place['block_version'],facility_revision=place['revision'],inspection=proof['inspection'],inspection_revision=proof['revision'],opening=times['opening'],opening_revision=times['revision'])
        approved[place['facility']]=item
        near.append((d,place['facility']))
        words=set(alias.split())&set(place['alias'].casefold().split())
        if words:
            names.append((-len(words),place['facility']))
    scores={}
    for route in (sorted(near),sorted(names)):
        for rank,(_,key) in enumerate(route,1):
            scores[key]=scores.get(key,0)+1/(10+rank)
    result=[dict(approved[key],score=round(value,6)) for key,value in sorted(scores.items(),key=lambda item:(-item[1],approved[item[0]]['distance'],item[0]))]
    return {'candidates':result[:20],'reason':'matched' if result else 'no_verified_access'}


def expire(conn):
    for item in rows(conn,"SELECT * FROM access_requests WHERE state='recommended' ORDER BY request"):
        found=search_access(conn,item,'operator')
        match=next((x for x in found['candidates'] if x['facility']==item['selected']),None)
        fields=('block_version','facility_revision','inspection_revision','opening_revision','inspection','opening')
        if not match or any(match[field]!=item[field] for field in fields):
            conn.execute("UPDATE access_requests SET state='review' WHERE request=?",(item['request'],))
