from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('block-record', {'block': 'oak'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'register-block', {'block': None, 'district': 'north', 'x': 10, 'y': 2, 'accessible_paths': 2}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'register-block', {'block': 'oak', 'district': 'north', 'x': 10, 'y': 2, 'accessible_paths': 2}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'block-record', {'block': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'register-block', {'block': 'oak', 'district': 'north', 'x': 10, 'y': 2, 'accessible_paths': 2}, role='admin', code='constraint')

    def test_district_grid(self):
        response = self.call('district-grid', {'district': 'north'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_path_inventory(self):
        response = self.call('path-inventory', {'district': 'north'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reachable_columns(self):
        response = self.call('reachable-columns', {'left': 9, 'right': 15}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_crossing_rows(self):
        response = self.call('crossing-rows', {'low': 1, 'high': 3}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_closed_crossings(self):
        response = self.call('closed-crossings', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_multiple_paths(self):
        response = self.call('multiple-paths', {'floor': 2}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_invalid_coordinate(self):
        self.rejected(400, 'register-block', {'block': 'other', 'district': 'north', 'x': 999, 'y': 2, 'accessible_paths': 2}, role='admin', code='invalid_input')
