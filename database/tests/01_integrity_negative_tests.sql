USE travel_companion;
DELIMITER $$

DROP PROCEDURE IF EXISTS assert_integrity_rejection$$
CREATE PROCEDURE assert_integrity_rejection(IN p_test_case VARCHAR(50))
BEGIN
    DECLARE v_state CHAR(5) DEFAULT NULL;

    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
        BEGIN
            GET DIAGNOSTICS CONDITION 1 v_state = RETURNED_SQLSTATE;
        END;

        CASE p_test_case
            WHEN 'self_block' THEN
                INSERT INTO user_blocks (blocker_user_id, blocked_user_id, reason)
                VALUES (1, 1, 'negative integrity test');
            WHEN 'wrong_request_recipient' THEN
                INSERT INTO connection_requests (trip_id, requester_user_id, recipient_user_id, message)
                VALUES (1, 2, 3, 'negative integrity test');
            WHEN 'self_request' THEN
                INSERT INTO connection_requests (trip_id, requester_user_id, recipient_user_id, message)
                VALUES (1, 1, 1, 'negative integrity test');
            WHEN 'wrong_origin_stop' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 2, 99, 'origin');
            WHEN 'wrong_destination_stop' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 4, 99, 'destination');
            WHEN 'wrong_update_recipient' THEN
                UPDATE connection_requests
                   SET recipient_user_id = 3
                 WHERE request_id = 1;
            WHEN 'wrong_update_stop' THEN
                UPDATE trip_stops
                   SET stop_type = 'destination'
                 WHERE trip_stop_id = 2;
            ELSE
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Unknown integrity test case';
        END CASE;
    END;

    IF v_state IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Integrity test failed: invalid data was accepted';
    END IF;
END$$

DELIMITER ;

CALL assert_integrity_rejection('self_block');
CALL assert_integrity_rejection('wrong_request_recipient');
CALL assert_integrity_rejection('self_request');
CALL assert_integrity_rejection('wrong_origin_stop');
CALL assert_integrity_rejection('wrong_destination_stop');
CALL assert_integrity_rejection('wrong_update_recipient');
CALL assert_integrity_rejection('wrong_update_stop');

DROP PROCEDURE assert_integrity_rejection;
SELECT 'All 7 negative integrity tests were rejected as expected.' AS test_result;
