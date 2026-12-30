#!/usr/bin/env bash
# 50 users create jobs at once. Run 1: one worker. Run 2: ten workers.
set -euo pipefail
cd "$(dirname "$0")/.."
WINDOW=${WINDOW:-180}
SALT="load$(openssl rand -hex 8)"
# every user comes from one IP here, so rate limits are raised for this test only
export GENERAL_RATE=2000r/s GENERAL_BURST=500 GENERATE_RATE=200r/s GENERATE_BURST=200
sql() { docker compose exec -T db psql -U studio -d studio -tAqc "$1"; }
clear_load() {
  docker compose up -d --scale worker=0 >/dev/null 2>&1
  docker compose exec -T redis redis-cli del rq:queue:generate >/dev/null
  sql "DELETE FROM jobs WHERE user_id IN (SELECT id FROM users WHERE name LIKE 'load%')"
  sql "UPDATE users SET reserved = 0 WHERE name LIKE 'load%'"
}
finish() {
  clear_load || true
  sql "UPDATE users SET api_key = 'disabled-' || id WHERE name LIKE 'load%'" || true
  unset GENERAL_RATE GENERAL_BURST GENERATE_RATE GENERATE_BURST
  docker compose up -d --scale worker=1 >/dev/null 2>&1
  echo "Normal rate limits and one worker restored."
}
trap finish EXIT

sql "INSERT INTO users (name, api_key)
     SELECT 'load' || i, encode(sha256(convert_to('$SALT-' || i, 'UTF8')), 'hex') FROM generate_series(1,50) i
     ON CONFLICT (name) DO UPDATE SET api_key = EXCLUDED.api_key, credits = 100"

run() {  # $1 = label, $2 = workers
  clear_load
  docker compose up -d --scale worker="$2" >/dev/null 2>&1
  sleep 10
  echo "== $1: $2 worker(s), watching the queue for ${WINDOW}s"
  k6 run -q --no-usage-report -e SALT="$SALT" -e OUT="evidence/load_$1.json" tests/load.js
  sleep "$WINDOW"
  sql "SELECT status, count(*) FROM jobs WHERE user_id IN (SELECT id FROM users WHERE name LIKE 'load%') GROUP BY status ORDER BY status" \
    | tee "evidence/load_$1_jobs.txt"
}
run before 1
run after 10
echo "$WINDOW" > evidence/load_window.txt
python3 tests/load_report.py
