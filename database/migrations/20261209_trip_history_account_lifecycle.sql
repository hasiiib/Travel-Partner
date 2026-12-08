USE travel_companion;
CREATE TABLE IF NOT EXISTS trip_participants (
 trip_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 participant_role ENUM('owner','passenger') NOT NULL,
 joined_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 confirmed_at DATETIME NULL,
 participant_status ENUM('active','withdrawn') NOT NULL DEFAULT 'active',
 withdrawn_at DATETIME NULL,
 PRIMARY KEY (trip_id,user_id),
 CONSTRAINT fk_trip_participants_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_trip_participants_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 INDEX idx_trip_participants_user (user_id,trip_id),
 INDEX idx_trip_participants_confirmation (trip_id,confirmed_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS user_trip_history (
 user_id BIGINT UNSIGNED NOT NULL,
 trip_id BIGINT UNSIGNED NOT NULL,
 saved_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (user_id,trip_id),
 CONSTRAINT fk_user_trip_history_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_user_trip_history_trip FOREIGN KEY (trip_id) REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 INDEX idx_user_trip_history_trip (trip_id)
) ENGINE=InnoDB;
INSERT IGNORE INTO trip_participants (trip_id,user_id,participant_role) SELECT trip_id,owner_user_id,'owner' FROM trips;
INSERT IGNORE INTO user_trip_history (user_id,trip_id) SELECT owner_user_id,trip_id FROM trips;
INSERT IGNORE INTO trip_participants (trip_id,user_id,participant_role) SELECT trip_id,requester_user_id,'passenger' FROM connection_requests WHERE request_status='accepted';
INSERT IGNORE INTO user_trip_history (user_id,trip_id) SELECT requester_user_id,trip_id FROM connection_requests WHERE request_status='accepted';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.trip_participants TO 'travel_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.user_trip_history TO 'travel_app_role';
