"""设施可用性实测。"""
from domain.inputs import fail, integer, one, rows, text


def report_inspection(conn, body, role):
    inspection = text(body, 'inspection')
    facility = text(body, 'facility')
    minute = integer(body, 'minute')
    features = text(body, 'features')
    door_measured = integer(body, 'door_measured', 30,160)
    result = text(body, 'result')
    if result not in ('passed','failed') or not set(features.split(','))<= {'rails','alarm','changing','wash'}:
        fail('Record signed equipment flags and inspection result',400,'bad_checks')

    row_id = conn.execute(
        'INSERT INTO inspections (inspection, facility, minute, features, door_measured, result) VALUES (?, ?, ?, ?, ?, ?)',
        (inspection, facility, minute, features, door_measured, result,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT inspection, facility, minute, features, door_measured, result FROM inspections WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def inspection_record(conn, body, role):
    inspection = text(body, 'inspection')
    item = one(
        conn,
        'SELECT * FROM inspections WHERE inspection=?',
        (inspection,),
        'Unknown inspections reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def facility_checks(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        'SELECT inspection,minute,result FROM inspections WHERE facility=? ORDER BY minute DESC,inspection  LIMIT 100',
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def wide_measurements(conn, body, role):
    minimum = integer(body, 'minimum', 30,160)

    data = rows(
        conn,
        'SELECT inspection,facility,door_measured FROM inspections WHERE door_measured>=? ORDER BY door_measured  LIMIT 100',
        (minimum,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def alarm_inspections(conn, body, role):
    feature = text(body, 'feature')

    data = rows(
        conn,
        'SELECT inspection,facility,features FROM inspections WHERE instr(features,?)>0 ORDER BY inspection  LIMIT 100',
        (feature,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def discarded_checks(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        "SELECT inspection,revision FROM inspections WHERE facility=? AND state='void' ORDER BY inspection  LIMIT 100",
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def failed_checks(conn, body, role):
    facility = text(body, 'facility')

    data = rows(
        conn,
        "SELECT inspection,minute FROM inspections WHERE result='failed' AND facility=? ORDER BY minute  LIMIT 100",
        (facility,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def check_coverage(conn, body, role):
    minute = integer(body, 'minute')

    data = rows(
        conn,
        'SELECT facility,count(*) AS checks FROM inspections WHERE minute>=? GROUP BY facility  LIMIT 100',
        (minute,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def void_inspection(conn, body, role):
    inspection = text(body, 'inspection')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM inspections WHERE inspection=?',
        (inspection,),
    )
    if previous['state'] != 'published':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE inspections SET state=?, revision=revision+1 WHERE inspection=?',
        ('void', inspection),
    )

    return dict(one(
        conn,
        'SELECT inspection, state, revision FROM inspections WHERE inspection=?',
        (inspection,),
    ))




def current(conn,facility,minute):
    record=conn.execute("SELECT * FROM inspections WHERE facility=? AND minute<=? AND state='published' ORDER BY minute DESC,inspection LIMIT 1",(facility,minute)).fetchone()
    if not record or minute-record['minute']>40 or record['result']!='passed':
        return None
    return dict(record)
