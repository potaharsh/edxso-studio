"""Runs as the database owner: least-privilege logins, row level security, test users."""
import hashlib
import os

import psycopg
from psycopg import sql

SCHEMA = """
GRANT SELECT (id, name, credits, reserved), UPDATE (reserved) ON users TO studio_app;
GRANT SELECT, INSERT (id, user_id), UPDATE (status, error) ON jobs TO studio_app;
GRANT SELECT (id, credits, reserved), UPDATE (credits, reserved) ON users TO studio_worker;
GRANT SELECT, UPDATE (status, started_at, error) ON jobs TO studio_worker;

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs  ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS app_own ON users;
DROP POLICY IF EXISTS app_own ON jobs;
DROP POLICY IF EXISTS worker_all ON users;
DROP POLICY IF EXISTS worker_all ON jobs;
CREATE POLICY app_own ON users TO studio_app
  USING (id = nullif(current_setting('app.user_id', true), '')::int);
CREATE POLICY app_own ON jobs TO studio_app
  USING (user_id = nullif(current_setting('app.user_id', true), '')::int);
CREATE POLICY worker_all ON users TO studio_worker USING (true);
CREATE POLICY worker_all ON jobs TO studio_worker USING (true);

-- the only way the API can look up a key, without reading the key column
CREATE OR REPLACE FUNCTION find_user(key_hash text) RETURNS int
  LANGUAGE sql SECURITY DEFINER SET search_path = public
  AS 'SELECT id FROM users WHERE api_key = key_hash';
REVOKE ALL ON FUNCTION find_user(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION find_user(text) TO studio_app;
"""

with psycopg.connect(os.environ["DATABASE_URL"]) as c:
    for role, var in (("studio_app", "APP_DB_PASSWORD"), ("studio_worker", "WORKER_DB_PASSWORD")):
        if not c.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
            c.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
        c.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
            sql.Identifier(role), sql.Literal(os.environ[var])))
    c.execute(SCHEMA)
    for name in ("alice", "bob"):
        key_hash = hashlib.sha256(os.environ[f"{name.upper()}_KEY"].encode()).hexdigest()
        c.execute(
            "INSERT INTO users (name, api_key) VALUES (%s, %s) "
            "ON CONFLICT (name) DO UPDATE SET api_key = EXCLUDED.api_key",
            (name, key_hash),
        )
print("migration done")
