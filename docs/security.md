# Security assessment
Only our own local app and synthetic users (alice, bob) were tested.
Method: `tests/security_test.sh`, run before and after the fixes (`evidence/before.txt`, `evidence/after.txt`).

## Attack surface
| Entry point | Who | Data reached | Control |
|---|---|---|---|
| `/`, `/config.js`, `/app.js` | anyone | public page and API path only | no secrets in files |
| `/health` | anyone | status only | rate limit |
| `POST /api/generate` | API key | own credits and jobs | auth, rate limit, credit check |
| `GET /api/jobs/{id}`, `/api/me` | API key | own rows only | auth, query filter, RLS |
| `/metrics` | internal network | operational numbers | 404 at Nginx |
| Grafana :3000 | admin password | dashboards | localhost only |
| Prometheus :9090 | no login | metrics | localhost only |
| Postgres, Redis | Compose network | all data | not published |

Roles: anonymous and user. There is no admin API, so there are no privileged functions to test.
No third-party integrations or file storage. Supabase is not used.
Public configuration: `window.API_BASE`. True secrets (`.env`): database passwords, API keys, Grafana password.

## Findings register
| ID | Severity | Asset | Finding and evidence | Business impact | Fix | Owner | Retest |
|---|---|---|---|---|---|---|---|
| F1 | Low | API | Schema public at /openapi.json (T1: 200) | Maps the API for attackers | Docs disabled | Harsh Saini | Fixed, T1: 404 |
| F2 | High | Database | API login could edit credits (T4: ALLOWED) | Free or stolen credits | Least-privilege roles | Harsh Saini | Fixed, T4: DENIED |
| F3 | High | Database | A query without a filter saw other users' jobs (T3 > 0) | Data leak from one code bug | Row level security | Harsh Saini | Fixed, T3: 0 |
| F4 | Medium | Secrets | API keys stored as plain text (T5: 1) | A database leak exposes accounts | SHA-256 hashes of random keys | Harsh Saini | Fixed, T5: 0 |
| F5 | Medium | API | No rate limit (T6: all 200) | Scraping, abuse of paid work | Nginx limits | Harsh Saini | Fixed, T6: 429s |
| F6 | Medium | Edge | No TLS, WAF or bot challenge | Interception and bots if exposed | TLS and Cloudflare | Harsh Saini | Open |
| F7 | Medium | Secrets | API keys never expire | A leaked key stays valid | Expiry and rotation | Harsh Saini | Open |
| F8 | Low | Redis | No password | Anyone inside the network can edit the queue | Redis auth | Harsh Saini | Open |

T2 (Bob reading Alice's job by ID) returned 404 both before and after: the API already checked ownership.

## Risk heatmap
| Impact / Likelihood | Low | Medium | High |
|---|---|---|---|
| High | | F2, F3 (fixed) | |
| Medium | F4 (fixed) | F6, F7 (open) | F5 (fixed) |
| Low | F8 (open) | F1 (fixed) | |

## Scraping test and limits
T6 sends 100 requests, 25 at a time, and counts the 429 responses. Nginx limits are per IP, so
many IPs or a slow scraper stay under them. RLS limits what any one key can extract to its own rows.

## Release gates (`.github/workflows/security.yml`)
| Check | Result |
|---|---|
| Secret found (Gitleaks) | blocks |
| localhost in the web page | blocks |
| Vulnerable Python dependency (pip-audit) | blocks |
| CRITICAL image vulnerability with a fix (Trivy) | blocks |
| HIGH image vulnerability | warning |

## Security alerts
`RepeatedAuthFailures` and `AbnormalRequestVolume` (`monitoring/alerts.yml`), tested with `tests/security_drill.sh`.
