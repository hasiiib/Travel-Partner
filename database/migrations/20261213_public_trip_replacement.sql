USE travel_companion;

-- Keep the route a passenger used to qualify for the shared trip.
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_replacement_source_route$$
CREATE PROCEDURE migrate_trip_replacement_source_route()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trip_participants' AND column_name='source_trip_id'
  ) THEN
    ALTER TABLE trip_participants ADD COLUMN source_trip_id BIGINT UNSIGNED NULL;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.table_constraints
    WHERE constraint_schema=DATABASE() AND table_name='trip_participants'
      AND constraint_name='fk_trip_participant_source_trip'
  ) THEN
    ALTER TABLE trip_participants
      ADD CONSTRAINT fk_trip_participant_source_trip
      FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id)
      ON UPDATE CASCADE ON DELETE SET NULL;
  END IF;
END$$
CALL migrate_trip_replacement_source_route()$$
DROP PROCEDURE migrate_trip_replacement_source_route$$
DELIMITER ;

CREATE TABLE IF NOT EXISTS trip_replacement_offers (
  offer_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  trip_id BIGINT UNSIGNED NOT NULL,
  passenger_user_id BIGINT UNSIGNED NOT NULL,
  source_trip_id BIGINT UNSIGNED NULL,
  response_status ENUM('pending','opt_in','opt_out','selected','not_selected','incompatible') NOT NULL DEFAULT 'pending',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  responded_at DATETIME NULL,
  PRIMARY KEY (offer_id),
  CONSTRAINT uq_trip_replacement_passenger UNIQUE (trip_id,passenger_user_id),
  CONSTRAINT fk_replacement_offer_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_replacement_offer_user FOREIGN KEY (passenger_user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_replacement_offer_source FOREIGN KEY (source_trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_replacement_offer_pending (trip_id,response_status),
  INDEX idx_replacement_offer_user (passenger_user_id,response_status,created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_notifications (
  notification_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  trip_id BIGINT UNSIGNED NULL,
  notification_type VARCHAR(40) NOT NULL,
  title VARCHAR(120) NOT NULL,
  message VARCHAR(500) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  read_at DATETIME NULL,
  PRIMARY KEY (notification_id),
  CONSTRAINT fk_user_notifications_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_user_notifications_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_user_notifications_inbox (user_id,read_at,created_at)
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_replacement_offers TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_notifications TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE ON travel_companion.trip_participants TO 'travel_app_role';
