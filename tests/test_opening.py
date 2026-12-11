from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('opening-record', {'opening': 'open1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'announce-opening', {'opening': None, 'facility': 'WC-3', 'begin': 10, 'end': 90, 'source': 'municipal-office'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'opening-record', {'opening': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'announce-opening', {'opening': 'open1', 'facility': 'WC-3', 'begin': 10, 'end': 90, 'source': 'municipal-office'}, role='operator', code='constraint')

    def test_daily_hours(self):
        response = self.call('daily-hours', {'facility': 'WC-3'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_nearby_hours(self):
        response = self.call('nearby-hours', {'begin': 22, 'end': 22}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_source_notices(self):
        response = self.call('source-notices', {'source': 'municipal-office'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_cancelled_hours(self):
        response = self.call('cancelled-hours', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_planned_duration(self):
        response = self.call('planned-duration', {'facility': 'WC-3', 'min': 50}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_shutdown_notices(self):
        response = self.call('shutdown-notices', {'facility': 'WC-3'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_reversed_opening(self):
        self.rejected(400, 'announce-opening', {'opening': 'open1', 'facility': 'WC-3', 'begin': 91, 'end': 90, 'source': 'municipal-office'}, role='operator', code='opening_range')
