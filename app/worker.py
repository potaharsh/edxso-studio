import json
import os
import random
import time

from rq import get_current_job

from common import connect, fail_job


def log(event, **fields):
    print(json.dumps({"event": event, **fields}), flush=True)


def generate_video(job_id):
    with connect() as c:
        row = c.execute(
            "UPDATE jobs SET status='running', started_at=now() "
            "WHERE id=%s AND status IN ('queued','running') RETURNING id",
            (job_id,),
        ).fetchone()
    if not row:
        return  # already finished, so do nothing

    log("job_started", job_id=job_id)
    try:
        time.sleep(random.uniform(float(os.getenv("SLEEP_MIN", 30)),
                                  float(os.getenv("SLEEP_MAX", 90))))
        if random.random() < float(os.getenv("FAIL_RATE", 0)):
            raise RuntimeError("simulated generation failure")
        charge(job_id)
        log("job_succeeded", job_id=job_id)
    except Exception as e:
        log("job_attempt_failed", job_id=job_id, error=str(e))
        if not get_current_job().retries_left:  # that was the last attempt
            fail_job(job_id, str(e))
        raise  # lets RQ retry


def charge(job_id):
    """Deduct the credit only on success. Running this twice charges once."""
    with connect() as c:
        row = c.execute(
            "UPDATE jobs SET status='succeeded' "
            "WHERE id=%s AND status='running' RETURNING user_id",
            (job_id,),
        ).fetchone()
        if row:
            c.execute(
                "UPDATE users SET credits = credits - 1, reserved = reserved - 1 WHERE id=%s",
                row,
            )
