import http from "k6/http";
import { Counter, Trend } from "k6/metrics";

const created = new Counter("jobs_created"), failed = new Counter("requests_failed");
const reads = new Counter("reads_ok");
const createMs = new Trend("create_ms", true), readMs = new Trend("read_ms", true);
const URL = "http://localhost:8000";

export const options = {
  summaryTrendStats: ["avg", "p(95)", "max"],
  scenarios: {
    create: { executor: "per-vu-iterations", vus: 50, iterations: 1, exec: "create" },
    read: { executor: "constant-vus", vus: 50, duration: "30s", startTime: "5s", exec: "read" },
  },
};
const headers = () => ({ headers: { "X-API-Key": `${__ENV.SALT}-${((__VU - 1) % 50) + 1}` } });

export function create() {
  const r = http.post(`${URL}/api/generate`, null, headers());
  createMs.add(r.timings.duration);
  r.status === 202 ? created.add(1) : failed.add(1);
}
export function read() {
  const r = http.get(`${URL}/api/me`, headers());
  readMs.add(r.timings.duration);
  r.status === 200 ? reads.add(1) : failed.add(1);
}
export function handleSummary(data) {
  return { [__ENV.OUT]: JSON.stringify(data.metrics, null, 1), stdout: "k6 finished\n" };
}
