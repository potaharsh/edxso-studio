# edxso-studio
Demo video-generation service for the EDXSO assignment. Generation is simulated. All users and data are fictional.

## Documents
- [Architecture and trust boundaries](docs/architecture.md)
- [Security assessment and findings](docs/security.md)
- [Load test report](docs/load-test.md)
- [Incident postmortem](docs/postmortem.md)
- [Runbooks: setup, rollback, incident response](docs/runbooks.md)
- Evidence: `evidence/`

## Quick start
    cp .env.example .env     # replace every change-me with: openssl rand -hex 16
    docker compose build api && docker compose up -d

## Known limitations
- Cloudflare is planned, not deployed (no domain). No TLS; the app listens on localhost only.
- Rate limits are per IP. API keys do not expire. Redis has no password.
- No automated deployment or rollback; no admin role.
- Dependency and image versions are not all pinned.
- The load test ran on one laptop.

## Use of AI
I used Claude (Anthropic) to propose the design and to generate the application code, configuration,
CI workflow, test scripts and drafts of these documents. I ran the setup, tests and drills on my own
machine and collected the evidence.
