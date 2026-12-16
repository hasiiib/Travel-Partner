USE travel_companion;
DELIMITER $$

DROP PROCEDURE IF EXISTS verify_dbms_feature_objects$$
CREATE PROCEDURE verify_dbms_feature_objects()
BEGIN
    DECLARE v_count INT DEFAULT 0;

    SELECT COUNT(*) INTO v_count
    FROM information_schema.VIEWS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME IN (
          'v_public_active_profiles',
          'v_open_trip_summary',
          'v_connection_request_summary'
      );
    IF v_count <> 3 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Expected exactly three DBMS views';
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'v_public_active_profiles'
      AND COLUMN_NAME IN ('email', 'password_hash');
    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Public profile view exposes sensitive columns';
    END IF;

    SELECT COUNT(*) INTO v_count FROM v_open_trip_summary;
    IF v_count < 15 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Open trip view is missing seeded trips';
    END IF;

    SELECT COUNT(*) INTO v_count FROM v_connection_request_summary;
    IF v_count < 15 OR v_count <> (SELECT COUNT(*) FROM connection_requests) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Connection request view row count is unexpected';
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM v_connection_request_summary
    WHERE requester_user_id = trip_owner_user_id;
    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip owner appears as requester in request view';
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM mysql.tables_priv
    WHERE User = 'travel_readonly'
      AND Host = '%'
      AND Db = DATABASE()
      AND FIND_IN_SET('Select', Table_priv) > 0;
    IF v_count < 3 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Readonly role is missing view grants';
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM mysql.tables_priv
    WHERE User = 'travel_trip_manager'
      AND Host = '%'
      AND Db = DATABASE()
      AND Table_name = 'users'
      AND FIND_IN_SET('Select', Table_priv) > 0;
    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trip manager still has direct users-table SELECT';
    END IF;
    SELECT COUNT(*) INTO v_count
    FROM mysql.role_edges
    WHERE FROM_USER = 'travel_app_role'
      AND FROM_HOST = '%'
      AND TO_USER = 'travel_app'
      AND TO_HOST = '%';
    IF v_count <> 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Restricted travel_app role is not assigned';
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM mysql.db
    WHERE User = 'travel_app'
      AND Db = DATABASE()
      AND (
          Select_priv = 'Y' OR Insert_priv = 'Y' OR Update_priv = 'Y'
          OR Delete_priv = 'Y' OR Create_priv = 'Y' OR Drop_priv = 'Y'
          OR Grant_priv = 'Y' OR References_priv = 'Y' OR Index_priv = 'Y'
          OR Alter_priv = 'Y' OR Create_tmp_table_priv = 'Y'
          OR Lock_tables_priv = 'Y' OR Create_view_priv = 'Y'
          OR Show_view_priv = 'Y' OR Create_routine_priv = 'Y'
          OR Alter_routine_priv = 'Y' OR Execute_priv = 'Y'
          OR Event_priv = 'Y' OR Trigger_priv = 'Y'
      );
    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'travel_app retains direct database-wide privileges';
    END IF;
END$$

DELIMITER ;

CALL verify_dbms_feature_objects();
DROP PROCEDURE verify_dbms_feature_objects;
SELECT 'DBMS views and role grants verified.' AS test_result;
