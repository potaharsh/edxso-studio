"""Release credits held by jobs that were abandoned (for example, a worker crashed)."""
import os
import time

from common import connect, fail_job

RUNNING_LIMIT = int(os.getenv("RUNNING_LIMIT", 300))  # seconds
QUEUED_LIMIT = int(os.getenv("QUEUED_LIMIT", 7200))   # a long queue is normal

while True:
    try:
        with connect() as c:
            stuck = c.execute(
                "SELECT id FROM jobs WHERE "
                "(status='running' AND started_at < now() - make_interval(secs => %s)) OR "
                "(status='queued'  AND created_at < now() - make_interval(secs => %s))",
                (RUNNING_LIMIT, QUEUED_LIMIT),
            ).fetchall()
        for (job_id,) in stuck:
            fail_job(job_id, "abandoned, credit released")
            print(f"reconciled {job_id}", flush=True)
    except Exception as e:
        print(f"reconcile error: {e}", flush=True)
    time.sleep(60)
