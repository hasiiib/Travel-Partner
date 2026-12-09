USE travel_companion;

CREATE ROLE IF NOT EXISTS 'travel_readonly';
CREATE ROLE IF NOT EXISTS 'travel_trip_manager';
CREATE ROLE IF NOT EXISTS 'travel_app_role';

GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_open_trip_summary TO 'travel_readonly';
GRANT SELECT ON travel_companion.v_connection_request_summary TO 'travel_readonly';

GRANT SELECT, INSERT, UPDATE ON travel_companion.trips TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_stops TO 'travel_trip_manager';
GRANT SELECT, INSERT, UPDATE ON travel_companion.connection_requests TO 'travel_trip_manager';
GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_trip_manager';

-- The Compose/CI MYSQL_USER account is created before initialization.
-- Remove its broad bootstrap database grants, then give it only this role.
GRANT SELECT, INSERT, UPDATE ON travel_companion.users TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_profiles TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.locations TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trips TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_stops TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_route_geometry TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.travel_preferences TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.connection_requests TO 'travel_app_role';
GRANT SELECT, INSERT, DELETE ON travel_companion.user_blocks TO 'travel_app_role';
GRANT SELECT ON travel_companion.activity_logs TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_public_active_profiles TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_open_trip_summary TO 'travel_app_role';
GRANT SELECT ON travel_companion.v_connection_request_summary TO 'travel_app_role';

REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'travel_app'@'%';
GRANT travel_app_role TO 'travel_app'@'%';
SET DEFAULT ROLE travel_app_role TO 'travel_app'@'%';

-- Demonstrate GRANT/REVOKE on the academic trip-manager role.
GRANT SELECT ON travel_companion.users TO 'travel_trip_manager';
REVOKE SELECT ON travel_companion.users FROM 'travel_trip_manager';
