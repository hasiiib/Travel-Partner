USE travel_companion;
DELIMITER $$

DROP PROCEDURE IF EXISTS verify_activity_composite_index$$
CREATE PROCEDURE verify_activity_composite_index()
BEGIN
    DECLARE v_count INT DEFAULT 0;
    SELECT COUNT(*) INTO v_count
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'activity_logs'
      AND INDEX_NAME = 'idx_activity_actor_created';
    IF v_count <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected two columns in idx_activity_actor_created';
    END IF;
END$$

DELIMITER ;
CALL verify_activity_composite_index();
DROP PROCEDURE verify_activity_composite_index;
SELECT 'Composite activity-log index verified.' AS test_result;
