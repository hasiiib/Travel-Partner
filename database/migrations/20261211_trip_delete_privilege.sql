-- Add only the privilege required for owner-authorized trip deletion.
-- The Flask route verifies ownership and blocks deletion after a passenger joins.
USE travel_companion;
GRANT DELETE ON travel_companion.trips TO 'travel_app_role';
