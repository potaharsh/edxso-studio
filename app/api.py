import os
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from redis import Redis
from rq import Queue, Retry

from common import connect, fail_job

queue = Queue("generate", connection=Redis.from_url(os.environ["REDIS_URL"]))


@asynccontextmanager
async def lifespan(app):
    # create the two test users, with keys taken from .env
    with connect() as c:
        for name in ("alice", "bob"):
            c.execute(
                "INSERT INTO users (name, api_key) VALUES (%s, %s) "
                "ON CONFLICT (name) DO UPDATE SET api_key = EXCLUDED.api_key",
                (name, os.environ[f"{name.upper()}_KEY"]),
            )
    yield


app = FastAPI(lifespan=lifespan)


def current_user(x_api_key: str = Header(default="")):
    with connect() as c:
        row = c.execute("SELECT id FROM users WHERE api_key=%s", (x_api_key,)).fetchone()
    if not row:
        raise HTTPException(401, "invalid API key")
    return row[0]


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/me")
def me(user_id: int = Depends(current_user)):
    with connect() as c:
        credits, reserved = c.execute(
            "SELECT credits, reserved FROM users WHERE id=%s", (user_id,)
        ).fetchone()
    return {"credits": credits, "reserved": reserved}


@app.post("/api/generate", status_code=202)
def generate(user_id: int = Depends(current_user)):
    job_id = str(uuid.uuid4())
    with connect() as c:  # one transaction: hold a credit AND record the job
        held = c.execute(
            "UPDATE users SET reserved = reserved + 1 "
            "WHERE id=%s AND credits - reserved >= 1 RETURNING id",
            (user_id,),
        ).fetchone()
        if not held:
            raise HTTPException(402, "not enough credits")
        c.execute("INSERT INTO jobs (id, user_id) VALUES (%s, %s)", (job_id, user_id))
    try:
        queue.enqueue(
            "worker.generate_video",
            job_id,
            job_id=job_id,
            job_timeout=180,
            retry=Retry(max=3, interval=[10, 30, 60]),
        )
    except Exception:
        fail_job(job_id, "could not enqueue")
        raise HTTPException(503, "queue unavailable, you were not charged")
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: uuid.UUID, user_id: int = Depends(current_user)):
    with connect() as c:  # user_id in the query: you only see your own jobs
        row = c.execute(
            "SELECT status, error FROM jobs WHERE id=%s AND user_id=%s", (job_id, user_id)
        ).fetchone()
    if not row:
        raise HTTPException(404, "job not found")
    return {"job_id": str(job_id), "status": row[0], "error": row[1]}
