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
            WHEN 'same_trip_endpoints' THEN
                INSERT INTO trips (owner_user_id, origin_location_id, destination_location_id, departure_at, seats_available, trip_status)
                VALUES (1, 1, 1, '2027-02-01 08:00:00', 1, 'open');
            WHEN 'same_trip_endpoints_update' THEN
                UPDATE trips SET destination_location_id = origin_location_id WHERE trip_id = 1;
            WHEN 'trip_endpoint_change_after_stops' THEN
                UPDATE trips SET destination_location_id = 2 WHERE trip_id = 1;
            WHEN 'open_trip_no_seats' THEN
                INSERT INTO trips (owner_user_id, origin_location_id, destination_location_id, departure_at, seats_available, trip_status)
                VALUES (1, 1, 2, '2027-02-01 08:00:00', 0, 'open');
            WHEN 'self_block' THEN
                INSERT INTO user_blocks (blocker_user_id, blocked_user_id, reason)
                VALUES (1, 1, 'negative integrity test');
            WHEN 'self_block_update' THEN
                UPDATE user_blocks SET blocked_user_id = 1 WHERE block_id = 1;
            WHEN 'requester_is_trip_owner' THEN
                INSERT INTO connection_requests (trip_id, requester_user_id, message)
                VALUES (1, 1, 'negative integrity test');
            WHEN 'duplicate_request_same_trip' THEN
                INSERT INTO connection_requests (trip_id, requester_user_id, message)
                VALUES (1, 2, 'duplicate negative integrity test');
            WHEN 'wrong_origin_stop' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 2, 99, 'origin');
            WHEN 'wrong_destination_stop' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 4, 99, 'destination');
            WHEN 'requester_update_to_trip_owner' THEN
                UPDATE connection_requests SET requester_user_id = 1 WHERE request_id = 1;
            WHEN 'wrong_update_stop' THEN
                UPDATE trip_stops SET stop_type = 'destination' WHERE trip_stop_id = 2;
            WHEN 'delete_origin_stop' THEN
                DELETE FROM trip_stops WHERE trip_stop_id = 1;
            WHEN 'retype_origin_stop' THEN
                UPDATE trip_stops SET stop_type = 'intermediate', location_id = 11, stop_order = 2
                 WHERE trip_stop_id = 1;
            WHEN 'intermediate_after_destination' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 11, 5, 'intermediate');
            WHEN 'destination_before_intermediate' THEN
                INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
                VALUES (1, 3, 2, 'destination');
            WHEN 'move_intermediate_after_destination' THEN
                UPDATE trip_stops SET stop_order = 5 WHERE trip_stop_id = 2;
            ELSE
                SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Unknown integrity test case';
        END CASE;
    END;

    IF v_state IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Integrity test failed: invalid data was accepted';
    END IF;
END$$

DELIMITER ;

CALL assert_integrity_rejection('same_trip_endpoints');
CALL assert_integrity_rejection('same_trip_endpoints_update');
CALL assert_integrity_rejection('trip_endpoint_change_after_stops');
CALL assert_integrity_rejection('open_trip_no_seats');
CALL assert_integrity_rejection('self_block');
CALL assert_integrity_rejection('self_block_update');
CALL assert_integrity_rejection('requester_is_trip_owner');
CALL assert_integrity_rejection('duplicate_request_same_trip');
CALL assert_integrity_rejection('wrong_origin_stop');
CALL assert_integrity_rejection('wrong_destination_stop');
CALL assert_integrity_rejection('requester_update_to_trip_owner');
CALL assert_integrity_rejection('wrong_update_stop');
CALL assert_integrity_rejection('delete_origin_stop');
CALL assert_integrity_rejection('retype_origin_stop');
CALL assert_integrity_rejection('intermediate_after_destination');
CALL assert_integrity_rejection('destination_before_intermediate');
CALL assert_integrity_rejection('move_intermediate_after_destination');

DROP PROCEDURE assert_integrity_rejection;
SELECT 'All 17 negative integrity tests were rejected as expected.' AS test_result;
