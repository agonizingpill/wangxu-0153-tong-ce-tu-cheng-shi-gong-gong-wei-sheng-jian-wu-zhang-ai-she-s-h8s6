from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_reject_nonconforming_field(self):
        self.rejected(400, 'save-navigation', {'request': None, 'x': 12, 'y': 4, 'minute': 22, 'radius': 10, 'min_door': 90, 'max_slope': 0.08, 'need': 'rails', 'query': 'oak'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'request-record', {'request': 'not-registered'}, role='viewer', code='missing_record')

    def test_requests_nearby(self):
        response = self.call('requests-nearby', {'low': 10, 'high': 20}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_equipment_demand(self):
        response = self.call('equipment-demand', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_navigation_history(self):
        response = self.call('navigation-history', {'facility': 'WC-3'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_rechecked_navigation(self):
        response = self.call('rechecked-navigation', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_request_opening_proofs(self):
        response = self.call('request-opening-proofs', {'opening': 'open1'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_exclude_unverified_equipment(self):
        response = self.call('search-access', {'request': 'req9', 'x': 12, 'y': 4, 'minute': 22, 'radius': 10, 'min_door': 90, 'max_slope': 0.08, 'need': 'changing', 'query': 'oak'}, role='viewer')
        self.assertEqual(response['reason'], 'no_verified_access')

    def test_reject_urgent_closure_on_recall(self):
        response = self.call('close-interval', {'closure': 'leak', 'facility': 'WC-3', 'begin': 20, 'end': 40, 'reason': 'flood'}, role='operator')

        self.rejected(409, 'save-navigation', {'request': 'req9', 'x': 12, 'y': 4, 'minute': 22, 'radius': 10, 'min_door': 90, 'max_slope': 0.08, 'need': 'rails', 'query': 'oak'}, role='operator', code='no_verified_access')
