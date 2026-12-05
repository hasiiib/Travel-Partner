USE travel_companion;
SELECT 'BEFORE: actor/date composite index' AS evidence_stage;
EXPLAIN FORMAT=JSON
SELECT log_id, event_type, entity_type, entity_id, created_at
FROM activity_logs
WHERE actor_user_id = 1
ORDER BY created_at DESC
LIMIT 50;
