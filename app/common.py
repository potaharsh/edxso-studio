import os
import psycopg


def connect():
    # "with connect() as c:" commits on success and rolls back on error
    return psycopg.connect(os.environ["DATABASE_URL"])


def fail_job(job_id, reason):
    """Mark a job failed and give the reserved credit back, only once."""
    with connect() as c:
        row = c.execute(
            "UPDATE jobs SET status='failed', error=%s "
            "WHERE id=%s AND status IN ('queued','running') RETURNING user_id",
            (reason, job_id),
        ).fetchone()
        if row:
            c.execute("UPDATE users SET reserved = reserved - 1 WHERE id=%s", row)
