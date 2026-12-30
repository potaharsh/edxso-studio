# Load test report
Script: `tests/load.js`, run by `tests/load_test.sh` (k6).

## Method
50 virtual users each create one job at the same moment, then 50 users read their balance for 30 s.
Jobs are counted 180 s after k6 ends. Each job sleeps 30-90 s, as the brief asks.
Rate limits were raised for this test only, because all users share one IP address.

## Environment
One laptop, WSL2, Docker Compose. CPUs: 12. RAM: 7.6Gi.
Docker version 29.10.2, build 57d3ebd. k6 v2.4.0 (commit/dd9395906d, go1.26.11, linux/amd64).

## Results
| Measure | Before (1 worker) | After (10 workers) |
|---|---|---|
| Jobs accepted (of 50) | 50 | 50 |
| Failed requests | 0 | 0 |
| Create response p95 (ms) | 471 | 543 |
| Read response p95 (ms) | 377 | 333 |
| Successful reads in 30 s | 4802 | 5254 |
| Jobs completed in the window | 2 | 30 |
| Jobs still waiting | 47 | 10 |
| Jobs in progress | 1 | 10 |

## What broke first, and the change
The limit was job processing: one worker handles one 30-90 s job at a time (about one a minute),
so a backlog builds even while the API keeps answering. The change was to run 10 workers
(`docker compose up -d --scale worker=10`). Compare "completed" and "waiting" above.

## Limits of this test
Single machine, short window, one run of each, synthetic users. It does not show production capacity.
