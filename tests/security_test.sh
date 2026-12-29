#!/usr/bin/env bash
# Safe tests against our own local app only.
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
URL=http://localhost:8000
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
dbtry() {  # run SQL with the same database login the API uses, acting as Bob (user 2)
  docker compose exec -T api python -c '
import os, sys, psycopg
try:
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        c.execute("SELECT set_config(%s, %s, false)", ("app.user_id", "2"))
        cur = c.execute(sys.argv[1])
        print(cur.fetchone()[0] if cur.description else "ALLOWED")
except psycopg.errors.InsufficientPrivilege:
    print("DENIED")
' "$1"
}

echo "Security test run: $(date)"
JOB=$(curl -s -X POST -H "X-API-Key: $ALICE_KEY" $URL/api/generate | jq -r .job_id)
echo "Alice created job $JOB"
echo "T1 public API schema /openapi.json (want 404): $(code $URL/openapi.json)"
echo "T2 Bob reads Alice's job via API (want 404):   $(code -H "X-API-Key: $BOB_KEY" $URL/api/jobs/$JOB)"
echo "T3 other users' jobs visible to a query with no filter (want 0): $(dbtry 'SELECT count(*) FROM jobs WHERE user_id <> 2')"
echo "T4 API database login can edit credits (want DENIED): $(dbtry 'UPDATE users SET credits = credits WHERE id = 2')"
PLAIN=$(docker compose exec -T db psql -U studio -d studio -tAc "SELECT count(*) FROM users WHERE api_key = '$ALICE_KEY'")
echo "T5 API keys stored as plain text (want 0): $PLAIN"
sleep 3
echo "T6 burst of 100 requests, status codes (want some 429):"
seq 100 | xargs -P 25 -I{} curl -s -o /dev/null -w '%{http_code}\n' -H "X-API-Key: $ALICE_KEY" $URL/api/me | sort | uniq -c
