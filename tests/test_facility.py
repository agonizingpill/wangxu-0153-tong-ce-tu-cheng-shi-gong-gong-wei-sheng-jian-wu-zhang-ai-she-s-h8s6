from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('facility-record', {'facility': 'WC-3'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'register-facility', {'facility': None, 'block': 'oak', 'alias': 'Oak public toilet', 'door': 95, 'slope': 0.05, 'room': 'all_gender'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'facility-record', {'facility': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'register-facility', {'facility': 'WC-3', 'block': 'oak', 'alias': 'Oak public toilet', 'door': 95, 'slope': 0.05, 'room': 'all_gender'}, role='operator', code='constraint')

    def test_block_facilities(self):
        response = self.call('block-facilities', {'block': 'oak'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_door_options(self):
        response = self.call('door-options', {'minimum': 90}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_slope_options(self):
        response = self.call('slope-options', {'maximum': 0.08}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_category_access(self):
        response = self.call('category-access', {'block': 'oak'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_retired_locations(self):
        response = self.call('retired-locations', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_alias_search(self):
        response = self.call('alias-search', {'alias': 'oak'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_unknown_facility_category(self):
        self.rejected(400, 'register-facility', {'facility': 'WC-3', 'block': 'oak', 'alias': 'Oak public toilet', 'door': 95, 'slope': 0.05, 'room': 'warehouse'}, role='operator', code='room_category')
