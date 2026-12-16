-- Account recovery codes, opt-in phone sharing, women-only trips and
-- co-traveller ratings. Repeatable: every step checks before it changes.
USE travel_companion;

DROP PROCEDURE IF EXISTS tc_add_column_if_missing;
DELIMITER $$
CREATE PROCEDURE tc_add_column_if_missing(IN p_table VARCHAR(64), IN p_column VARCHAR(64), IN p_definition TEXT)
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
         WHERE table_schema = 'travel_companion' AND table_name = p_table AND column_name = p_column
    ) THEN
        SET @ddl := CONCAT('ALTER TABLE ', p_table, ' ADD COLUMN ', p_column, ' ', p_definition);
        PREPARE add_column FROM @ddl;
        EXECUTE add_column;
        DEALLOCATE PREPARE add_column;
    END IF;
END$$
DELIMITER ;

-- One-time recovery code (stored only as a scrypt hash) replaces e-mail resets.
CALL tc_add_column_if_missing('users', 'recovery_code_hash', 'VARCHAR(255) NULL');
CALL tc_add_column_if_missing('users', 'recovery_code_created_at', 'DATETIME NULL');
-- Co-travellers on the same trip may see this user's phone only when enabled.
CALL tc_add_column_if_missing('user_profiles', 'share_phone', 'TINYINT(1) NOT NULL DEFAULT 0');
-- Trips a woman can restrict to women travellers.
CALL tc_add_column_if_missing('trips', 'women_only', 'TINYINT(1) NOT NULL DEFAULT 0');

DROP PROCEDURE tc_add_column_if_missing;

CREATE TABLE IF NOT EXISTS trip_ratings (
    trip_id BIGINT UNSIGNED NOT NULL,
    rater_user_id BIGINT UNSIGNED NOT NULL,
    rated_user_id BIGINT UNSIGNED NOT NULL,
    stars TINYINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (trip_id, rater_user_id, rated_user_id),
    INDEX idx_trip_ratings_rated (rated_user_id),
    -- Self-rating is rejected by the app: MySQL forbids CHECKs on cascading FK columns.
    CONSTRAINT chk_trip_ratings_stars CHECK (stars BETWEEN 1 AND 5),
    CONSTRAINT fk_trip_ratings_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_trip_ratings_rater FOREIGN KEY (rater_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_trip_ratings_rated FOREIGN KEY (rated_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_ratings TO 'travel_app_role';
