import os
import psycopg


def connect(user_id=None):
    # "with connect() as c:" commits on success and rolls back on error
    c = psycopg.connect(os.environ["DATABASE_URL"])
    if user_id is not None:  # row level security reads this value
        c.execute("SELECT set_config('app.user_id', %s, false)", (str(user_id),))
    return c


def fail_job(job_id, reason, user_id=None):
    """Mark a job failed and give the reserved credit back, only once."""
    with connect(user_id) as c:
        row = c.execute(
            "UPDATE jobs SET status='failed', error=%s "
            "WHERE id=%s AND status IN ('queued','running') RETURNING user_id",
            (reason, job_id),
        ).fetchone()
        if row:
            c.execute("UPDATE users SET reserved = reserved - 1 WHERE id=%s", row)
