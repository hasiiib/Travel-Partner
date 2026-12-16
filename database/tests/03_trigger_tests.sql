USE travel_companion;
DELIMITER $$

DROP PROCEDURE IF EXISTS verify_connection_request_audit$$
CREATE PROCEDURE verify_connection_request_audit()
BEGIN
    DECLARE v_request_id BIGINT UNSIGNED;
    DECLARE v_count INT DEFAULT 0;

    INSERT INTO connection_requests (trip_id, requester_user_id, message)
    VALUES (1, 3, 'positive audit trigger test');

    SELECT request_id INTO v_request_id
    FROM connection_requests
    WHERE trip_id = 1 AND requester_user_id = 3;

    SELECT COUNT(*) INTO v_count
    FROM activity_logs
    WHERE entity_type = 'connection_request'
      AND entity_id = v_request_id
      AND event_type = 'connection_request_created';
    IF v_count <> 1 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'AFTER INSERT audit trigger did not create exactly one log';
    END IF;

    UPDATE connection_requests
       SET request_status = 'accepted',
           responded_at = CURRENT_TIMESTAMP
     WHERE request_id = v_request_id;

    SELECT COUNT(*) INTO v_count
    FROM activity_logs
    WHERE entity_type = 'connection_request'
      AND entity_id = v_request_id
      AND event_type IN ('connection_request_created', 'connection_request_status_changed');
    IF v_count <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'AFTER UPDATE audit trigger did not create the status-change log';
    END IF;

    DELETE FROM connection_requests WHERE request_id = v_request_id;
END$$

DELIMITER ;

CALL verify_connection_request_audit();
DROP PROCEDURE verify_connection_request_audit;
SELECT 'Connection request AFTER triggers verified.' AS test_result;
