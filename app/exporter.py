import os
import re
import time
import urllib.request

from prometheus_client import Gauge, start_http_server
from redis import Redis
from rq import Queue, Worker

from common import connect

QUEUE_LENGTH = Gauge("queue_length", "jobs waiting")
WORKERS = Gauge("workers_alive", "workers registered in Redis")
JOBS = Gauge("jobs", "jobs by status", ["status"])
FRONTEND_OK = Gauge("frontend_api_ok", "1 if the web page points at the right API")

queue = Queue("generate", connection=Redis.from_url(os.environ["REDIS_URL"]))
WEB = os.getenv("WEB_URL", "http://nginx")


def check_frontend():
    """Read the config the browser would get. This is what catches their incident."""
    try:
        text = urllib.request.urlopen(WEB + "/config.js", timeout=5).read().decode()
        found = re.search(r'API_BASE\s*=\s*"([^"]*)"', text)
        return 1 if found and found.group(1) == "/api" else 0
    except Exception:
        return 0


start_http_server(9100)
while True:
    FRONTEND_OK.set(check_frontend())
    try:
        QUEUE_LENGTH.set(len(queue))
        WORKERS.set(Worker.count(queue=queue))
        with connect() as c:
            counts = dict(c.execute("SELECT status, count(*) FROM jobs GROUP BY status"))
        for status in ("queued", "running", "succeeded", "failed"):
            JOBS.labels(status).set(counts.get(status, 0))
    except Exception as e:
        print(f"exporter error: {e}", flush=True)
    time.sleep(10)
