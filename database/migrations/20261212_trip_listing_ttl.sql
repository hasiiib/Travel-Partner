USE travel_companion;
DELIMITER $$
DROP PROCEDURE IF EXISTS migrate_trip_listing_ttl$$
CREATE PROCEDURE migrate_trip_listing_ttl()
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='listing_active'
  ) THEN
    ALTER TABLE trips ADD COLUMN listing_active TINYINT(1) NOT NULL DEFAULT 1;
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema=DATABASE() AND table_name='trips' AND column_name='active_until'
  ) THEN
    ALTER TABLE trips ADD COLUMN active_until DATETIME NULL;
  END IF;
  UPDATE trips
  SET active_until=DATE_ADD(created_at, INTERVAL 1 HOUR),
      listing_active=CASE
        WHEN trip_status IN ('open','full')
         AND DATE_ADD(created_at, INTERVAL 1 HOUR)>CURRENT_TIMESTAMP THEN 1
        ELSE 0
      END
  WHERE active_until IS NULL;
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.statistics
    WHERE table_schema=DATABASE() AND table_name='trips' AND index_name='idx_trip_listing_expiry'
  ) THEN
    ALTER TABLE trips ADD INDEX idx_trip_listing_expiry (listing_active,active_until,trip_status);
  END IF;
END$$
CALL migrate_trip_listing_ttl()$$
DROP PROCEDURE migrate_trip_listing_ttl$$
DELIMITER ;
