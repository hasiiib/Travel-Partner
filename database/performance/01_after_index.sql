USE travel_companion;
ANALYZE TABLE activity_logs;
SELECT 'AFTER: optimizer-selected plan' AS evidence_stage;
EXPLAIN FORMAT=JSON
SELECT log_id, event_type, entity_type, entity_id, created_at
FROM activity_logs
WHERE actor_user_id = 1
ORDER BY created_at DESC
LIMIT 50;
SELECT 'AFTER: index-available access path' AS evidence_stage;
EXPLAIN FORMAT=JSON
SELECT log_id, event_type, entity_type, entity_id, created_at
FROM activity_logs FORCE INDEX (idx_activity_actor_created)
WHERE actor_user_id = 1
ORDER BY created_at DESC
LIMIT 50;
EXPLAIN ANALYZE
SELECT log_id, event_type, entity_type, entity_id, created_at
FROM activity_logs FORCE INDEX (idx_activity_actor_created)
WHERE actor_user_id = 1
ORDER BY created_at DESC
LIMIT 50;
SHOW INDEX FROM activity_logs WHERE Key_name = 'idx_activity_actor_created';
