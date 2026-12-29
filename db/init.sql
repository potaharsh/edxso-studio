CREATE TABLE users (
  id       SERIAL PRIMARY KEY,
  name     TEXT UNIQUE NOT NULL,
  api_key  TEXT UNIQUE NOT NULL,
  credits  INT NOT NULL DEFAULT 100 CHECK (credits >= 0),
  reserved INT NOT NULL DEFAULT 0 CHECK (reserved >= 0 AND reserved <= credits)
);
CREATE TABLE jobs (
  id         UUID PRIMARY KEY,
  user_id    INT NOT NULL REFERENCES users(id),
  status     TEXT NOT NULL DEFAULT 'queued'
             CHECK (status IN ('queued','running','succeeded','failed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  started_at TIMESTAMPTZ,
  error      TEXT
);
