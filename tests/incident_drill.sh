#!/usr/bin/env bash
# Recreate their incident on our own app, time the alert, then restore.
cd "$(dirname "$0")/.."
restore() { echo 'window.API_BASE = "/api";' > web/config.js; echo "Frontend restored."; }
trap restore EXIT
echo "$(date +%T) deploying a broken frontend (localhost)"
echo 'window.API_BASE = "http://localhost:8000/api";' > web/config.js
start=$(date +%s)
while [ $(( $(date +%s) - start )) -lt 300 ]; do
  if curl -s localhost:9090/api/v1/alerts | jq -e '.data.alerts[] | select(.labels.alertname=="FrontendPointsAtWrongAPI" and .state=="firing")' >/dev/null; then
    echo "$(date +%T) ALERT FIRING after $(( $(date +%s) - start )) seconds"
    echo "Take your screenshot at http://localhost:9090/alerts, then press Enter."
    read -r _
    exit 0
  fi
  sleep 5
done
echo "Alert did not fire within 5 minutes."; exit 1
