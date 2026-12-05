USE travel_companion;

CREATE ROLE IF NOT EXISTS 'travel_readonly';
CREATE ROLE IF NOT EXISTS 'travel_trip_manager';

GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_open_trip_summary TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_connection_request_summary TO 'travel_readonly';

GRANT SELECT, INSERT, UPDATE ON travel_companion.trips TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_stops TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.connection_requests TO 'travel_trip_manager';
GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_trip_manager';

-- Demonstrate least privilege: grant direct user-table access, then revoke it.
-- The role can use the masked profile view instead of reading email/password hashes.
GRANT SELECT ON travel_companion.users TO 'travel_trip_manager';
REVOKE SELECT ON travel_companion.users FROM 'travel_trip_manager';
