"""借椅单配车、随车名单与门宽查询回归。"""
import time

from runtime.storage import connect, transaction
from tests.base import ScenarioCase

NARROW = 80
WIDE = 90


def add_facility(conn, facility, door, measured, *, minute=10, block='oak',
                 alias=None, features='rails,alarm', slope=0.05):
    conn.execute(
        'INSERT INTO facilities(facility,block,alias,door,slope,room) VALUES(?,?,?,?,?,?)',
        (facility, block, alias or facility, door, slope, 'all_gender'),
    )
    conn.execute(
        'INSERT INTO inspections(inspection,facility,minute,features,door_measured,result) '
        "VALUES(?,?,?,?,?,'passed')",
        (f'check-{facility}', facility, minute, features, measured),
    )


def add_retired(conn, count, door=120):
    conn.executemany(
        'INSERT INTO facilities(facility,block,alias,door,slope,room,state) '
        "VALUES(?,?,?,?,?,?,'retired')",
        [(f'OLD{i:05d}', 'oak', f'old {i}', door, 0.05, 'all_gender') for i in range(count)],
    )


class DoorOptionsTests(ScenarioCase):
    def test_widening_retired_sites_do_not_hide_the_three_managed_toilets(self):
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-4', 85, 84)
            add_facility(conn, 'WC-5', 92, 91)
            add_retired(conn, 30000)

        response = self.call('door-options', {'minimum': NARROW}, role='viewer')
        names = [item['facility'] for item in response['records']]
        self.assertEqual(names, ['WC-3', 'WC-5', 'WC-4'])
        self.assertFalse(any(name.startswith('OLD') for name in names))

    def test_retired_site_does_not_come_back_through_alias(self):
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-9', 100, 99, alias='Oak closed annex')
            conn.execute("UPDATE facilities SET state='retired' WHERE facility='WC-9'")
        options = self.call('door-options', {'minimum': NARROW}, role='viewer')
        self.assertNotIn('WC-9', [item['facility'] for item in options['records']])


class VehicleRosterTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-4', 85, 84)
            add_facility(conn, 'WC-5', 92, 91)

    def test_narrow_reaches_three_and_wide_reaches_two(self):
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertEqual(response['rosters']['narrow']['names'], ['WC-3', 'WC-4', 'WC-5'])
        self.assertEqual(response['rosters']['wide']['names'], ['WC-3', 'WC-5'])
        self.assertEqual(response['rosters']['narrow']['count'], 3)
        self.assertEqual(response['rosters']['wide']['count'], 2)

    def test_wide_seat_is_dispatched_while_it_can_still_reach_anywhere(self):
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertEqual(response['selected'], 'wide')
        self.assertEqual(response['names'], ['WC-3', 'WC-5'])
        self.assertEqual(response['door'], WIDE)
        self.assertEqual(response['reason'], 'matched')

    def test_narrow_seat_is_the_fallback_when_only_it_reaches(self):
        with transaction(self.db) as conn:
            # 三处都够窄座 80，但都不到宽座 90。
            for facility, door, measured in (('WC-3', 88, 87), ('WC-4', 85, 84), ('WC-5', 84, 83)):
                conn.execute("UPDATE facilities SET door=? WHERE facility=?", (door, facility))
                conn.execute("UPDATE inspections SET door_measured=? WHERE facility=?", (measured, facility))
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertEqual(response['selected'], 'narrow')
        self.assertEqual(response['names'], ['WC-3', 'WC-4', 'WC-5'])
        self.assertEqual(response['door'], NARROW)

    def test_both_vehicles_without_a_reachable_facility_send_nothing(self):
        response = self.call(
            'vehicle-rosters',
            {'minute': 200, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertIsNone(response['selected'])
        self.assertEqual(response['count'], 0)
        self.assertEqual(response['reason'], 'no_vehicle')
        for view in response['vehicles']:
            self.assertEqual(view['count'], 0)
            self.assertEqual(view['reason'], 'no_facility')

    def test_registered_width_alone_is_not_enough(self):
        # 登记门宽够，但到访时最新有效实测只有 79 厘米。
        with transaction(self.db) as conn:
            conn.execute("UPDATE inspections SET door_measured=79 WHERE facility='WC-4'")
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertNotIn('WC-4', response['rosters']['narrow']['names'])
        self.assertEqual(response['rosters']['narrow']['count'], 2)

    def test_stale_or_failed_inspection_leaves_the_roster(self):
        with transaction(self.db) as conn:
            # WC-4 的最新有效单在到访前超过 40 分钟，已过期；WC-5 的最新单不合格。
            conn.execute(
                "INSERT INTO inspections(inspection,facility,minute,features,door_measured,result) "
                "VALUES('stale-check','WC-4',-50,'rails,alarm',95,'passed')"
            )
            conn.execute("DELETE FROM inspections WHERE facility='WC-4' AND inspection='check-WC-4'")
            conn.execute("UPDATE inspections SET result='failed' WHERE facility='WC-5'")
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertNotIn('WC-4', response['rosters']['narrow']['names'])
        self.assertNotIn('WC-5', response['rosters']['narrow']['names'])

    def test_void_inspection_no_longer_counts(self):
        with transaction(self.db) as conn:
            conn.execute("UPDATE inspections SET state='void' WHERE facility='WC-4'")
        response = self.call(
            'vehicle-rosters',
            {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='viewer',
        )
        self.assertNotIn('WC-4', response['rosters']['narrow']['names'])

    def test_reject_invalid_widths_and_missing_visit(self):
        self.rejected(400, 'vehicle-rosters',
                      {'minute': 22, 'narrow_door': 20, 'wide_door': WIDE},
                      role='viewer', code='invalid_input')
        self.rejected(400, 'vehicle-rosters',
                      {'minute': 22, 'wide_door': WIDE},
                      role='viewer', code='invalid_input')
        self.rejected(400, 'vehicle-rosters',
                      {'narrow_door': NARROW, 'wide_door': WIDE},
                      role='viewer', code='invalid_input')


class DispatchTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-4', 85, 84)
            add_facility(conn, 'WC-5', 92, 91)

    def body(self, request='loan-1'):
        return {'request': request, 'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE}

    def test_wide_vehicle_is_handed_over_with_its_two_sites(self):
        response = self.call('dispatch-vehicle', self.body(), role='operator')
        self.assertEqual(response['selected'], 'wide')
        self.assertEqual(response['door'], WIDE)
        self.assertEqual(response['names'], ['WC-3', 'WC-5'])
        self.assertEqual(response['count'], 2)

    def test_narrow_seat_is_dispatched_when_only_it_reaches(self):
        with transaction(self.db) as conn:
            for facility, door, measured in (('WC-3', 88, 87), ('WC-4', 85, 84), ('WC-5', 84, 83)):
                conn.execute("UPDATE facilities SET door=? WHERE facility=?", (door, facility))
                conn.execute("UPDATE inspections SET door_measured=? WHERE facility=?", (measured, facility))
        response = self.call('dispatch-vehicle', self.body(), role='operator')
        self.assertEqual(response['selected'], 'narrow')
        self.assertEqual(response['door'], NARROW)
        self.assertEqual(response['names'], ['WC-3', 'WC-4', 'WC-5'])

    def test_nothing_is_dispatched_when_both_vehicles_reach_nowhere(self):
        body = {**self.body(), 'minute': 200}
        self.rejected(409, 'dispatch-vehicle', body, code='no_vehicle')
        with connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM vehicle_dispatches').fetchone()[0], 0)
        # 重试仍是同一业务错误，仍不发车。
        self.rejected(409, 'dispatch-vehicle', body, code='no_vehicle')

    def test_lost_receipt_retry_does_not_dispatch_twice(self):
        first = self.call('dispatch-vehicle', self.body(), role='operator')
        # 回执丢了，只拿借椅单号重试。
        second = self.call('dispatch-vehicle', {'request': 'loan-1'}, role='operator')
        self.assertEqual(second['selected'], first['selected'])
        self.assertEqual(second['names'], first['names'])
        third = self.call('dispatch-vehicle', self.body(), role='operator')
        self.assertEqual(third['selected'], 'wide')
        with connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM vehicle_dispatches').fetchone()[0], 1)

    def test_same_form_with_other_terms_is_refused(self):
        self.call('dispatch-vehicle', self.body(), role='operator')
        self.rejected(409, 'dispatch-vehicle',
                      {**self.body(), 'wide_door': 120}, code='dispatch_locked')
        with connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM vehicle_dispatches').fetchone()[0], 1)

    def test_retry_never_dispatches_twice_even_with_same_idempotency_key(self):
        for _ in range(3):
            response = self.call('dispatch-vehicle', self.body(), role='operator', key='receipt-9')
            self.assertEqual(response['selected'], 'wide')
        with connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM vehicle_dispatches').fetchone()[0], 1)

    def test_viewer_cannot_dispatch(self):
        self.rejected(403, 'dispatch-vehicle', self.body(), role='viewer', code='forbidden')


class LateInspectionTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-4', 85, 84)
            add_facility(conn, 'WC-5', 92, 91)
        self.call(
            'dispatch-vehicle',
            {'request': 'loan-1', 'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE},
            role='operator',
        )

    def record(self):
        return self.call('vehicle-record', {'request': 'loan-1'}, role='viewer')

    def test_late_narrower_measurement_keeps_the_vehicle_and_narrows_the_roster(self):
        before = self.record()
        self.assertEqual((before['selected'], before['names']), ('wide', ['WC-3', 'WC-5']))

        # 晚到的巡检：到访时 WC-5 的门其实只有 76 厘米。
        self.call('report-inspection', {
            'inspection': 'late-5', 'facility': 'WC-5', 'minute': 15,
            'features': 'rails,alarm', 'door_measured': 76, 'result': 'passed',
        }, role='operator')

        after = self.record()
        self.assertEqual(after['selected'], 'wide')
        self.assertEqual(after['vehicle'], 'wide')
        self.assertEqual(after['names'], ['WC-3'])
        self.assertEqual(after['reason'], 'matched')

        # 名单按交出车型的门槛算：85 厘米窄座进得去，宽座要 90，仍不在名单里。
        self.call('report-inspection', {
            'inspection': 'late-5b', 'facility': 'WC-5', 'minute': 16,
            'features': 'rails,alarm', 'door_measured': 85, 'result': 'passed',
        }, role='operator')
        self.assertNotIn('WC-5', self.record()['names'])

    def test_late_measurement_can_also_reopen_a_narrowed_site(self):
        self.call('report-inspection', {
            'inspection': 'late-5', 'facility': 'WC-5', 'minute': 15,
            'features': 'rails,alarm', 'door_measured': 76, 'result': 'passed',
        }, role='operator')
        self.assertEqual(self.record()['names'], ['WC-3'])
        # 复查补正：到访时实测其实是 96 厘米，地点回到名单。
        self.call('report-inspection', {
            'inspection': 'correction-5', 'facility': 'WC-5', 'minute': 16,
            'features': 'rails,alarm', 'door_measured': 96, 'result': 'passed',
        }, role='operator')
        self.assertEqual(self.record()['names'], ['WC-3', 'WC-5'])

    def test_last_site_leaving_says_so_plainly(self):
        self.call('report-inspection', {
            'inspection': 'late-5', 'facility': 'WC-5', 'minute': 15,
            'features': 'rails,alarm', 'door_measured': 76, 'result': 'passed',
        }, role='operator')
        self.call('report-inspection', {
            'inspection': 'late-3', 'facility': 'WC-3', 'minute': 15,
            'features': 'rails,alarm', 'door_measured': 78, 'result': 'passed',
        }, role='operator')

        after = self.record()
        self.assertEqual(after['selected'], 'wide')
        self.assertEqual(after['count'], 0)
        self.assertEqual(after['names'], [])
        self.assertEqual(after['reason'], 'no_facility')

        # 晚到记录不会重新配车：原借椅单仍报同一款车。
        retry = self.call('dispatch-vehicle', {'request': 'loan-1'}, role='operator')
        self.assertEqual(retry['selected'], 'wide')
        self.assertEqual(retry['reason'], 'no_facility')

    def test_unknown_form_is_not_found(self):
        self.rejected(404, 'vehicle-record', {'request': 'ghost'}, role='viewer', code='missing_record')


class RosterLatencyTests(ScenarioCase):
    def test_forty_roster_queries_stay_under_the_budget_with_30000_retired_sites(self):
        with transaction(self.db) as conn:
            add_facility(conn, 'WC-4', 85, 84)
            add_facility(conn, 'WC-5', 92, 91)
            add_retired(conn, 30000)

        body = {'minute': 22, 'narrow_door': NARROW, 'wide_door': WIDE}
        self.call('vehicle-rosters', body, role='viewer')  # 预热
        readings = []
        for _ in range(40):
            started = time.perf_counter()
            response = self.call('vehicle-rosters', body, role='viewer')
            readings.append((time.perf_counter() - started) * 1000)
            self.assertEqual(response['rosters']['narrow']['count'], 3)
            self.assertEqual(response['rosters']['wide']['count'], 2)
        readings.sort()
        self.assertLess(readings[37], 4.0, f'38th roster read took {readings[37]:.3f} ms')
