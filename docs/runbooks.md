# Runbooks
## Setup and deploy
    cp .env.example .env     # replace every change-me with: openssl rand -hex 16
    docker compose build api
    docker compose up -d
Web page :8000, Prometheus :9090, Grafana :3000 (user admin).

## Rollback
    git log --oneline
    git checkout <last-good-commit>
    docker compose build api && docker compose up -d --remove-orphans
Database changes are additive; rolling back does not remove roles or policies.

## Incident response
1. **Triage:** which alert? `docker compose ps`, then `docker compose logs <service>`. Decide severity.
2. **Contain:** stop the bad release or traffic: roll back, tighten limits, or `docker compose stop nginx`.
3. **Preserve evidence:** `docker compose logs --no-color > evidence/incident-$(date +%F-%H%M).log`.
4. **Remediate:** fix the cause. If a key leaked, change it in `.env` and run `docker compose up -d`.
5. **Recover:** redeploy, run `tests/security_test.sh`, watch the dashboard.
6. **Communicate:** tell users and the team what happened and what was refunded; write a postmortem.

Trace one job: `docker compose logs api worker | grep <job_id>`. The API log line also has the Nginx request_id.

## Credit reconciliation
Credits are held on create, deducted on success, released after the last retry fails.
The reconciler releases jobs running over 5 minutes or queued over 2 hours.
