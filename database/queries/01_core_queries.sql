USE travel_companion;

-- Demo parameters. Change these values to explore other trips and users.
SET @search_trip_id = 1;
SET @target_user_id = 1;
SET @origin_location_id = 1;
SET @departure_window_minutes = 180;
SET @date_from = '2027-01-01 00:00:00';
SET @date_to = '2027-02-01 00:00:00';

-- Q01. Route-aware match: same origin, candidate destination occurs along my route.
SELECT DISTINCT
    candidate.trip_id,
    candidate.owner_user_id,
    candidate_owner.full_name AS candidate_name,
    matched_location.city AS matched_destination,
    matched_stop.stop_order,
    candidate.departure_at
FROM trips AS my_trip
JOIN trip_stops AS matched_stop
  ON matched_stop.trip_id = my_trip.trip_id
 AND matched_stop.stop_type IN ('intermediate', 'destination')
JOIN trips AS candidate
  ON candidate.origin_location_id = my_trip.origin_location_id
 AND candidate.destination_location_id = matched_stop.location_id
JOIN users AS candidate_owner ON candidate_owner.user_id = candidate.owner_user_id
JOIN locations AS matched_location ON matched_location.location_id = matched_stop.location_id
WHERE my_trip.trip_id = @search_trip_id
  AND my_trip.trip_status = 'open'
  AND candidate.trip_status = 'open'
  AND candidate.owner_user_id <> my_trip.owner_user_id
  AND ABS(TIMESTAMPDIFF(MINUTE, my_trip.departure_at, candidate.departure_at)) <= @departure_window_minutes
  AND NOT EXISTS (
      SELECT 1
      FROM user_blocks AS b
      WHERE (b.blocker_user_id = my_trip.owner_user_id AND b.blocked_user_id = candidate.owner_user_id)
         OR (b.blocker_user_id = candidate.owner_user_id AND b.blocked_user_id = my_trip.owner_user_id)
  )
ORDER BY matched_stop.stop_order, candidate.departure_at;

-- Q02. Open trips through the public summary view.
SELECT * FROM v_open_trip_summary ORDER BY departure_at, trip_id;

-- Q03. Full ordered route for one trip (INNER JOIN across trips, stops and locations).
SELECT t.trip_id, ts.stop_order, ts.stop_type, l.city, ts.estimated_arrival
FROM trips AS t
JOIN trip_stops AS ts ON ts.trip_id = t.trip_id
JOIN locations AS l ON l.location_id = ts.location_id
WHERE t.trip_id = @search_trip_id
ORDER BY ts.stop_order;

-- Q04. Pending request inbox for the owner of trips.
SELECT cr.request_id, cr.trip_id, requester.full_name AS requester_name,
       cr.message, cr.created_at
FROM connection_requests AS cr
JOIN trips AS t ON t.trip_id = cr.trip_id
JOIN users AS requester ON requester.user_id = cr.requester_user_id
WHERE t.owner_user_id = @target_user_id
  AND cr.request_status = 'pending'
ORDER BY cr.created_at DESC;

-- Q05. Outgoing request history for one user.
SELECT cr.request_id, cr.trip_id, t.departure_at, cr.request_status,
       owner.full_name AS trip_owner, cr.created_at, cr.responded_at
FROM connection_requests AS cr
JOIN trips AS t ON t.trip_id = cr.trip_id
JOIN users AS owner ON owner.user_id = t.owner_user_id
WHERE cr.requester_user_id = @target_user_id
ORDER BY cr.created_at DESC;

-- Q06. Active profiles and optional preferences (LEFT JOIN).
SELECT u.user_id, u.full_name, p.travel_style, p.luggage_size, p.preferred_contact
FROM v_public_active_profiles AS u
LEFT JOIN travel_preferences AS p ON p.user_id = u.user_id
ORDER BY u.full_name;

-- Q07. Open trips from a selected origin within a departure window.
SELECT t.trip_id, owner.full_name AS owner_name, origin.city AS origin_city,
       destination.city AS destination_city, t.departure_at, t.seats_available
FROM trips AS t
JOIN users AS owner ON owner.user_id = t.owner_user_id
JOIN locations AS origin ON origin.location_id = t.origin_location_id
JOIN locations AS destination ON destination.location_id = t.destination_location_id
WHERE t.origin_location_id = @origin_location_id
  AND t.trip_status = 'open'
  AND t.departure_at >= @date_from
  AND t.departure_at < @date_to
ORDER BY t.departure_at;

-- Q08. Users who have never created a trip (NOT EXISTS).
SELECT u.user_id, u.full_name
FROM users AS u
WHERE u.account_status = 'active'
  AND NOT EXISTS (SELECT 1 FROM trips AS t WHERE t.owner_user_id = u.user_id)
ORDER BY u.full_name;

-- Q09. Trips that have received at least two connection requests (GROUP BY + HAVING).
SELECT t.trip_id, owner.full_name AS owner_name, COUNT(cr.request_id) AS request_count
FROM trips AS t
JOIN users AS owner ON owner.user_id = t.owner_user_id
JOIN connection_requests AS cr ON cr.trip_id = t.trip_id
GROUP BY t.trip_id, owner.full_name
HAVING COUNT(cr.request_id) >= 2
ORDER BY request_count DESC, t.trip_id;

-- Q10. Request totals by status (aggregate + GROUP BY).
SELECT request_status, COUNT(*) AS total_requests
FROM connection_requests
GROUP BY request_status
ORDER BY total_requests DESC, request_status;

-- Q11. Route size and estimated-arrival coverage per trip.
SELECT t.trip_id,
       COUNT(ts.trip_stop_id) AS stop_count,
       COUNT(ts.estimated_arrival) AS stops_with_estimated_arrival
FROM trips AS t
LEFT JOIN trip_stops AS ts ON ts.trip_id = t.trip_id
GROUP BY t.trip_id
ORDER BY stop_count DESC, t.trip_id;

-- Q12. Recent activity for one actor.
SELECT log_id, event_type, entity_type, entity_id, created_at
FROM activity_logs
WHERE actor_user_id = @target_user_id
ORDER BY created_at DESC
LIMIT 50;

-- Q13. Blocks involving one user, in either direction.
SELECT b.block_id, b.blocker_user_id, blocker.full_name AS blocker_name,
       b.blocked_user_id, blocked.full_name AS blocked_name, b.created_at
FROM user_blocks AS b
JOIN users AS blocker ON blocker.user_id = b.blocker_user_id
JOIN users AS blocked ON blocked.user_id = b.blocked_user_id
WHERE b.blocker_user_id = @target_user_id OR b.blocked_user_id = @target_user_id
ORDER BY b.created_at DESC;

-- Q14. Most common trip origins (GROUP BY + aggregate).
SELECT l.location_id, l.city, COUNT(t.trip_id) AS trip_count
FROM locations AS l
JOIN trips AS t ON t.origin_location_id = l.location_id
GROUP BY l.location_id, l.city
ORDER BY trip_count DESC, l.city;

-- Q15. Correlated subquery: count trips owned by each active user.
SELECT u.user_id, u.full_name,
       (SELECT COUNT(*) FROM trips AS t WHERE t.owner_user_id = u.user_id) AS trip_count
FROM users AS u
WHERE u.account_status = 'active'
ORDER BY trip_count DESC, u.full_name;

-- Q16. Trips owned by active users (IN subquery).
SELECT trip_id, owner_user_id, departure_at, trip_status
FROM trips
WHERE owner_user_id IN (SELECT user_id FROM users WHERE account_status = 'active')
ORDER BY departure_at;

-- Q17. Include users with zero trips (LEFT JOIN).
SELECT u.user_id, u.full_name, COUNT(t.trip_id) AS trip_count
FROM users AS u
LEFT JOIN trips AS t ON t.owner_user_id = u.user_id
GROUP BY u.user_id, u.full_name
ORDER BY trip_count DESC, u.full_name;
