# edxso-studio
Demo video-generation service (generation is simulated). All users and data are fictional.

## Setup / deploy
    cp .env.example .env    # then replace every change-me with: openssl rand -hex 16
    docker compose build api
    docker compose up -d

## Rollback
    git log --oneline
    git checkout <last-good-commit>
    docker compose build api && docker compose up -d --remove-orphans

## Security test
    bash tests/security_test.sh

## Known limitations
- No TLS or external WAF: the app listens on localhost only.
- Rate limits are per IP; many IPs can get around them.
- API keys have no expiry or rotation.
- Redis has no password; it is reachable only inside the Compose network.
