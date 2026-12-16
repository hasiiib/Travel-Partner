"""Background expiry worker for one-hour active trip listings."""
import os
import time

import mysql.connector

from app.clock import SERVICE_UTC_OFFSET


def expire_once():
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "travel_companion"),
        user=os.getenv("DB_USER", "travel_app"),
        password=os.getenv("DB_PASSWORD", ""),
        connection_timeout=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
        autocommit=False,
        time_zone=SERVICE_UTC_OFFSET,
    )
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE trips
                SET listing_active=0
                WHERE listing_active=1
                  AND active_until<=CURRENT_TIMESTAMP
                  AND trip_status IN ('open','full')
                """
            )
            expired = cursor.rowcount
            connection.commit()
            return expired
        finally:
            cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main():
    interval = max(5, int(os.getenv("TRIP_EXPIRY_POLL_SECONDS", "30")))
    while True:
        try:
            count = expire_once()
            if count:
                print(f"Expired {count} trip listing(s).", flush=True)
        except Exception as exc:  # Keep the worker alive through transient DB outages.
            print(f"Trip expiry worker retrying after {type(exc).__name__}.", flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()
