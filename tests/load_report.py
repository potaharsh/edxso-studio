import json
import os
import subprocess

def load(label):
    m = json.load(open(f"evidence/load_{label}.json"))
    jobs = dict(l.split("|") for l in open(f"evidence/load_{label}_jobs.txt").read().split())
    v = lambda name, key: m.get(name, {}).get("values", {}).get(key, 0)
    return [
        ("Jobs accepted (of 50)", v("jobs_created", "count")),
        ("Failed requests", v("requests_failed", "count")),
        ("Create response p95 (ms)", round(v("create_ms", "p(95)"))),
        ("Read response p95 (ms)", round(v("read_ms", "p(95)"))),
        ("Successful reads in 30 s", v("reads_ok", "count")),
        ("Jobs completed in the window", int(jobs.get("succeeded", 0))),
        ("Jobs still waiting", int(jobs.get("queued", 0))),
        ("Jobs in progress", int(jobs.get("running", 0))),
    ]

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()

window = open("evidence/load_window.txt").read().strip()
before, after = load("before"), load("after")
rows = "\n".join(f"| {name} | {b} | {a} |" for (name, b), (_, a) in zip(before, after))
open("docs/load-test.md", "w").write(f"""# Load test report
Script: `tests/load.js`, run by `tests/load_test.sh` (k6).

## Method
50 virtual users each create one job at the same moment, then 50 users read their balance for 30 s.
Jobs are counted {window} s after k6 ends. Each job sleeps 30-90 s, as the brief asks.
Rate limits were raised for this test only, because all users share one IP address.

## Environment
One laptop, WSL2, Docker Compose. CPUs: {os.cpu_count()}. {sh("free -h | awk '/Mem:/{print \"RAM: \"$2}'")}.
{sh("docker --version")}. {sh("k6 version | head -1")}.

## Results
| Measure | Before (1 worker) | After (10 workers) |
|---|---|---|
{rows}

## What broke first, and the change
The limit was job processing: one worker handles one 30-90 s job at a time (about one a minute),
so a backlog builds even while the API keeps answering. The change was to run 10 workers
(`docker compose up -d --scale worker=10`). Compare "completed" and "waiting" above.

## Limits of this test
Single machine, short window, one run of each, synthetic users. It does not show production capacity.
""")
print(open("docs/load-test.md").read())
