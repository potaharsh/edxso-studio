#!/usr/bin/env bash
# About 2 minutes of wrong-key requests against our own app, to fire the security alerts.
echo "Sending bad-key requests. Watch http://localhost:9090/alerts (about 2 minutes)."
end=$(( $(date +%s) + 120 ))
while [ "$(date +%s)" -lt "$end" ]; do
  curl -s -o /dev/null -H "X-API-Key: wrong-key" http://localhost:8000/api/me
  sleep 0.12
done
curl -s localhost:9090/api/v1/alerts | jq -r '.data.alerts[] | .labels.alertname + ": " + .state'
