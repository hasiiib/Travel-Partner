USE travel_companion;
CREATE TABLE IF NOT EXISTS saved_locations (
 saved_location_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 location_id BIGINT UNSIGNED NOT NULL,
 category ENUM('home','university','office','custom') NOT NULL,
 custom_name VARCHAR(60) NULL,
 preset_key VARCHAR(16) GENERATED ALWAYS AS (CASE WHEN category='custom' THEN NULL ELSE category END) STORED,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (saved_location_id),
 CONSTRAINT fk_saved_locations_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT fk_saved_locations_location FOREIGN KEY (location_id) REFERENCES locations(location_id) ON UPDATE CASCADE ON DELETE RESTRICT,
 UNIQUE KEY uq_saved_locations_preset (user_id,preset_key),
 UNIQUE KEY uq_saved_locations_custom_name (user_id,custom_name),
 INDEX idx_saved_locations_user (user_id,category),
 INDEX idx_saved_locations_location (location_id)
) ENGINE=InnoDB;
GRANT SELECT, INSERT, UPDATE, DELETE ON travel_companion.saved_locations TO 'travel_app_role';
