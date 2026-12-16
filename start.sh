#!/usr/bin/env bash
# Travel Partner: one command to set up, start and open the app (Linux / macOS).
#   ./start.sh
exec bash "$(dirname "${BASH_SOURCE[0]}")/scripts/quickstart.sh" "$@"
