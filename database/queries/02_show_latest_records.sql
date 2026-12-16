-- Show the newest records in every main table (newest first, 10 rows each).
-- Use this to show records that were just added through the website.
-- Read-only: it only runs SELECT statements. Password and recovery-code
-- hashes are never shown.
--
-- Run (from the project folder, while the app is running):
--   docker compose exec -T db sh -c 'mysql -t -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/queries/02_show_latest_records.sql

USE travel_companion;

SELECT '1. Newest user accounts' AS section;
SELECT u.user_id, u.full_name, u.email, u.account_status, u.created_at,
       p.phone, p.gender, p.institution
FROM users u
LEFT JOIN user_profiles p ON p.user_id = u.user_id
ORDER BY u.created_at DESC, u.user_id DESC
LIMIT 10;

SELECT '2. Newest trips' AS section;
SELECT t.trip_id, owner.full_name AS owner,
       COALESCE(o.display_name, o.city) AS from_place,
       COALESCE(d.display_name, d.city) AS to_place,
       t.departure_at, t.seats_available, t.trip_status, t.vehicle_mode,
       t.fare_type, t.fare_total_paisa / 100 AS fare_taka, t.women_only, t.created_at
FROM trips t
JOIN users owner ON owner.user_id = t.owner_user_id
JOIN locations o ON o.location_id = t.origin_location_id
JOIN locations d ON d.location_id = t.destination_location_id
ORDER BY t.created_at DESC, t.trip_id DESC
LIMIT 10;

SELECT '3. Newest join requests' AS section;
SELECT r.request_id, r.trip_id, requester.full_name AS requester,
       r.request_status, r.message, r.created_at, r.responded_at
FROM connection_requests r
JOIN users requester ON requester.user_id = r.requester_user_id
ORDER BY r.created_at DESC, r.request_id DESC
LIMIT 10;

SELECT '4. Newest trip participants' AS section;
SELECT tp.trip_id, u.full_name AS participant, tp.participant_role,
       tp.participant_status, tp.joined_at, tp.confirmed_at
FROM trip_participants tp
JOIN users u ON u.user_id = tp.user_id
ORDER BY tp.joined_at DESC
LIMIT 10;

SELECT '5. Newest ratings' AS section;
SELECT tr.trip_id, rater.full_name AS rated_by, rated.full_name AS rated_user,
       tr.stars, tr.created_at
FROM trip_ratings tr
JOIN users rater ON rater.user_id = tr.rater_user_id
JOIN users rated ON rated.user_id = tr.rated_user_id
ORDER BY tr.created_at DESC
LIMIT 10;

SELECT '6. Newest saved places' AS section;
SELECT s.saved_location_id, u.full_name AS user_name,
       COALESCE(s.custom_name, s.preset_key) AS label, s.category,
       COALESCE(l.display_name, l.city) AS place, s.created_at
FROM saved_locations s
JOIN users u ON u.user_id = s.user_id
JOIN locations l ON l.location_id = s.location_id
ORDER BY s.created_at DESC, s.saved_location_id DESC
LIMIT 10;

SELECT '7. Newest notifications' AS section;
SELECT n.notification_id, u.full_name AS user_name, n.notification_type,
       n.title, n.created_at, n.read_at
FROM user_notifications n
JOIN users u ON u.user_id = n.user_id
ORDER BY n.created_at DESC, n.notification_id DESC
LIMIT 10;

SELECT '8. Newest activity log entries (written by triggers)' AS section;
SELECT a.log_id, u.full_name AS done_by, a.event_type, a.entity_type,
       a.entity_id, a.created_at
FROM activity_logs a
LEFT JOIN users u ON u.user_id = a.actor_user_id
ORDER BY a.created_at DESC, a.log_id DESC
LIMIT 10;

SELECT '9. Exact row count of every table' AS section;
SELECT 'users' AS table_name, COUNT(*) AS total_rows FROM users
UNION ALL SELECT 'user_profiles' AS table_name, COUNT(*) AS total_rows FROM user_profiles
UNION ALL SELECT 'travel_preferences' AS table_name, COUNT(*) AS total_rows FROM travel_preferences
UNION ALL SELECT 'locations' AS table_name, COUNT(*) AS total_rows FROM locations
UNION ALL SELECT 'saved_locations' AS table_name, COUNT(*) AS total_rows FROM saved_locations
UNION ALL SELECT 'trips' AS table_name, COUNT(*) AS total_rows FROM trips
UNION ALL SELECT 'trip_stops' AS table_name, COUNT(*) AS total_rows FROM trip_stops
UNION ALL SELECT 'trip_route_geometry' AS table_name, COUNT(*) AS total_rows FROM trip_route_geometry
UNION ALL SELECT 'connection_requests' AS table_name, COUNT(*) AS total_rows FROM connection_requests
UNION ALL SELECT 'trip_participants' AS table_name, COUNT(*) AS total_rows FROM trip_participants
UNION ALL SELECT 'user_trip_history' AS table_name, COUNT(*) AS total_rows FROM user_trip_history
UNION ALL SELECT 'trip_ratings' AS table_name, COUNT(*) AS total_rows FROM trip_ratings
UNION ALL SELECT 'trip_replacement_offers' AS table_name, COUNT(*) AS total_rows FROM trip_replacement_offers
UNION ALL SELECT 'user_notifications' AS table_name, COUNT(*) AS total_rows FROM user_notifications
UNION ALL SELECT 'user_blocks' AS table_name, COUNT(*) AS total_rows FROM user_blocks
UNION ALL SELECT 'activity_logs' AS table_name, COUNT(*) AS total_rows FROM activity_logs;
