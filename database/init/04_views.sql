USE travel_companion;

CREATE OR REPLACE VIEW v_public_active_profiles AS
SELECT user_id, full_name, account_status, created_at
FROM users
WHERE account_status = 'active';

CREATE OR REPLACE VIEW v_open_trip_summary AS
SELECT
    t.trip_id,
    t.owner_user_id,
    u.full_name AS owner_name,
    origin.city AS origin_city,
    destination.city AS destination_city,
    t.departure_at,
    t.seats_available,
    COUNT(ts.trip_stop_id) AS route_stop_count
FROM trips AS t
JOIN users AS u ON u.user_id = t.owner_user_id
JOIN locations AS origin ON origin.location_id = t.origin_location_id
JOIN locations AS destination ON destination.location_id = t.destination_location_id
LEFT JOIN trip_stops AS ts ON ts.trip_id = t.trip_id
WHERE t.trip_status = 'open'
GROUP BY
    t.trip_id, t.owner_user_id, u.full_name,
    origin.city, destination.city, t.departure_at, t.seats_available;

CREATE OR REPLACE VIEW v_connection_request_summary AS
SELECT
    cr.request_id,
    cr.trip_id,
    owner.user_id AS trip_owner_user_id,
    owner.full_name AS trip_owner_name,
    cr.requester_user_id,
    requester.full_name AS requester_name,
    cr.request_status,
    cr.message,
    cr.created_at,
    cr.responded_at
FROM connection_requests AS cr
JOIN trips AS t ON t.trip_id = cr.trip_id
JOIN users AS owner ON owner.user_id = t.owner_user_id
JOIN users AS requester ON requester.user_id = cr.requester_user_id;
