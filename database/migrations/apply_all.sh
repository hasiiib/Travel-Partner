#!/bin/sh
# Applies the safe, repeatable upgrades to an existing database, in order.
# Runs inside the db container (start.sh / start.bat call it automatically):
#   docker compose exec -T db sh /migrations/apply_all.sh
set -eu
cd /migrations
for file in \
  20261208_dhaka_rides_and_profiles.sql \
  20261209_trip_history_account_lifecycle.sql \
  20261210_saved_locations.sql \
  20261211_trip_delete_privilege.sql \
  20261212_trip_listing_ttl.sql \
  20261213_public_trip_replacement.sql \
  20261214_atomic_trip_route_replacement.sql \
  20261215_unique_login_phone.sql \
  20261216_recovery_codes_and_trust.sql
do
  printf '  %s\n' "$file"
  MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot travel_partner < "$file"
done
