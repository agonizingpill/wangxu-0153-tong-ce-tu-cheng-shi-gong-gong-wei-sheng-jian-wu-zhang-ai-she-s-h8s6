"""业务命令和角色边界。"""
from domain import block, facility, inspection, opening, request

OPERATIONS = {
    'register-block': (block.register_block, ('admin',)),
    'block-record': (block.block_record, ('viewer', 'operator', 'admin')),
    'district-grid': (block.district_grid, ('viewer', 'operator', 'admin')),
    'path-inventory': (block.path_inventory, ('viewer', 'operator', 'admin')),
    'reachable-columns': (block.reachable_columns, ('viewer', 'operator', 'admin')),
    'crossing-rows': (block.crossing_rows, ('viewer', 'operator', 'admin')),
    'closed-crossings': (block.closed_crossings, ('operator', 'admin')),
    'multiple-paths': (block.multiple_paths, ('viewer', 'operator', 'admin')),
    'close-crossing': (block.close_crossing, ('admin',)),
    'register-facility': (facility.register_facility, ('operator', 'admin')),
    'facility-record': (facility.facility_record, ('viewer', 'operator', 'admin')),
    'block-facilities': (facility.block_facilities, ('viewer', 'operator', 'admin')),
    'door-options': (facility.door_options, ('viewer', 'operator', 'admin')),
    'slope-options': (facility.slope_options, ('viewer', 'operator', 'admin')),
    'category-access': (facility.category_access, ('viewer', 'operator', 'admin')),
    'retired-locations': (facility.retired_locations, ('operator', 'admin')),
    'alias-search': (facility.alias_search, ('viewer', 'operator', 'admin')),
    'retire-facility': (facility.retire_facility, ('admin',)),
    'report-inspection': (inspection.report_inspection, ('operator', 'admin')),
    'inspection-record': (inspection.inspection_record, ('viewer', 'operator', 'admin')),
    'facility-checks': (inspection.facility_checks, ('viewer', 'operator', 'admin')),
    'wide-measurements': (inspection.wide_measurements, ('viewer', 'operator', 'admin')),
    'alarm-inspections': (inspection.alarm_inspections, ('viewer', 'operator', 'admin')),
    'discarded-checks': (inspection.discarded_checks, ('operator', 'admin')),
    'failed-checks': (inspection.failed_checks, ('operator', 'admin')),
    'check-coverage': (inspection.check_coverage, ('viewer', 'operator', 'admin')),
    'void-inspection': (inspection.void_inspection, ('admin',)),
    'announce-opening': (opening.announce_opening, ('operator', 'admin')),
    'opening-record': (opening.opening_record, ('viewer', 'operator', 'admin')),
    'daily-hours': (opening.daily_hours, ('viewer', 'operator', 'admin')),
    'nearby-hours': (opening.nearby_hours, ('viewer', 'operator', 'admin')),
    'source-notices': (opening.source_notices, ('operator', 'admin')),
    'cancelled-hours': (opening.cancelled_hours, ('operator', 'admin')),
    'planned-duration': (opening.planned_duration, ('viewer', 'operator', 'admin')),
    'shutdown-notices': (opening.shutdown_notices, ('operator', 'admin')),
    'cancel-opening': (opening.cancel_opening, ('admin',)),
    'close-interval': (opening.close_interval, ('operator', 'admin')),
    'save-navigation': (request.save_navigation, ('operator', 'admin')),
    'request-record': (request.request_record, ('viewer', 'operator', 'admin')),
    'requests-nearby': (request.requests_nearby, ('viewer', 'operator', 'admin')),
    'equipment-demand': (request.equipment_demand, ('operator', 'admin')),
    'navigation-history': (request.navigation_history, ('viewer', 'operator', 'admin')),
    'rechecked-navigation': (request.rechecked_navigation, ('operator', 'admin')),
    'request-opening-proofs': (request.request_opening_proofs, ('operator', 'admin')),
    'search-access': (request.search_access, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def worker_once(conn):
    request.expire(conn)
