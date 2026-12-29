import hashlib
import json
import os
import time
import uuid

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from redis import Redis
from rq import Queue, Retry

from common import connect, fail_job

queue = Queue("generate", connection=Redis.from_url(os.environ["REDIS_URL"]))

# no public docs or schema: do not hand out a map of the API
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


REQUESTS = Counter("http_requests_total", "requests", ["path", "status"])
LATENCY = Histogram("http_request_seconds", "response time", ["path"])
AUTH_FAILURES = Counter("auth_failures_total", "rejected API keys")


@app.middleware("http")
async def measure(request: Request, call_next):
    start = time.time()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = route.path if route else "other"
        if path != "/metrics":
            REQUESTS.labels(path, str(status)).inc()
            LATENCY.labels(path).observe(time.time() - start)


@app.get("/metrics")
def metrics():  # Prometheus reads this inside the network; Nginx does not expose it
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def log(event, **fields):
    print(json.dumps({"event": event, **fields}), flush=True)


def current_user(request: Request, x_api_key: str = Header(default="")):
    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    with connect() as c:
        user_id = c.execute("SELECT find_user(%s)", (key_hash,)).fetchone()[0]
    if user_id is None:
        AUTH_FAILURES.inc()
        log("auth_failed", path=request.url.path,
            request_id=request.headers.get("x-request-id"))
        raise HTTPException(401, "invalid API key")
    return user_id


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/me")
def me(user_id: int = Depends(current_user)):
    with connect(user_id) as c:
        credits, reserved = c.execute(
            "SELECT credits, reserved FROM users WHERE id=%s", (user_id,)
        ).fetchone()
    return {"credits": credits, "reserved": reserved}


@app.post("/api/generate", status_code=202)
def generate(request: Request, user_id: int = Depends(current_user)):
    job_id = str(uuid.uuid4())
    with connect(user_id) as c:  # one transaction: hold a credit AND record the job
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
        fail_job(job_id, "could not enqueue", user_id)
        raise HTTPException(503, "queue unavailable, you were not charged")
    log("job_created", job_id=job_id, user_id=user_id,
        request_id=request.headers.get("x-request-id"))
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: uuid.UUID, user_id: int = Depends(current_user)):
    with connect(user_id) as c:  # checked twice: in this query and by the database
        row = c.execute(
            "SELECT status, error FROM jobs WHERE id=%s AND user_id=%s", (job_id, user_id)
        ).fetchone()
    if not row:
        raise HTTPException(404, "job not found")
    return {"job_id": str(job_id), "status": row[0], "error": row[1]}
