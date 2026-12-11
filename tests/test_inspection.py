from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('inspection-record', {'inspection': 'check1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'report-inspection', {'inspection': None, 'facility': 'WC-3', 'minute': 10, 'features': 'rails,alarm', 'door_measured': 93, 'result': 'passed'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'inspection-record', {'inspection': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'report-inspection', {'inspection': 'check1', 'facility': 'WC-3', 'minute': 10, 'features': 'rails,alarm', 'door_measured': 93, 'result': 'passed'}, role='operator', code='constraint')

    def test_facility_checks(self):
        response = self.call('facility-checks', {'facility': 'WC-3'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_wide_measurements(self):
        response = self.call('wide-measurements', {'minimum': 93}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_alarm_inspections(self):
        response = self.call('alarm-inspections', {'feature': 'alarm'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_discarded_checks(self):
        response = self.call('discarded-checks', {'facility': 'WC-3'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_failed_checks(self):
        response = self.call('failed-checks', {'facility': 'WC-3'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_check_coverage(self):
        response = self.call('check-coverage', {'minute': 10}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_unlisted_equipment_flag(self):
        self.rejected(400, 'report-inspection', {'inspection': 'check1', 'facility': 'WC-3', 'minute': 10, 'features': 'unknown', 'door_measured': 93, 'result': 'passed'}, role='operator', code='bad_checks')
