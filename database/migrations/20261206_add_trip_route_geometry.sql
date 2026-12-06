-- Apply once to an existing Travel Companion database.
USE travel_companion;

CREATE TABLE IF NOT EXISTS trip_route_geometry (
 trip_id BIGINT UNSIGNED NOT NULL,
 provider VARCHAR(30) NOT NULL,
 profile VARCHAR(20) NOT NULL DEFAULT 'drive',
 geometry_json JSON NOT NULL,
 distance_m DECIMAL(12,2) NULL,
 duration_s DECIMAL(12,2) NULL,
 calculated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY (trip_id),
 CONSTRAINT fk_trip_route_geometry_trip FOREIGN KEY (trip_id)
   REFERENCES trips(trip_id) ON UPDATE CASCADE ON DELETE CASCADE,
 CONSTRAINT chk_trip_route_distance CHECK (distance_m IS NULL OR distance_m >= 0),
 CONSTRAINT chk_trip_route_duration CHECK (duration_s IS NULL OR duration_s >= 0)
) ENGINE=InnoDB;

GRANT SELECT, INSERT, UPDATE, DELETE
ON travel_companion.trip_route_geometry TO 'travel_app_role';
