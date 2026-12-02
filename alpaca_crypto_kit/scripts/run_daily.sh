#!/usr/bin/env bash
# Daily paper-trading run. Schedule for 00:05 UTC, e.g. crontab line (server clock in UTC):
#   5 0 * * *  /path/to/alpaca_crypto_kit/scripts/run_daily.sh >> /path/to/alpaca_crypto_kit/state/cron.log 2>&1
# Keys come from the environment (or a .env file next to this script that you never commit).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f .env ]; then set -a; . ./.env; set +a; fi
python -m alpacacrypto.cli trade
