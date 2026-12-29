const out = document.getElementById("out");
document.getElementById("go").onclick = async () => {
  const headers = { "X-API-Key": document.getElementById("key").value };
  try {
    const res = await fetch(API_BASE + "/generate", { method: "POST", headers });
    const job = await res.json();
    if (!res.ok) { out.textContent = job.detail || "request failed"; return; }
    const timer = setInterval(async () => {
      const s = await (await fetch(API_BASE + "/jobs/" + job.job_id, { headers })).json();
      out.textContent = job.job_id + ": " + s.status;
      if (s.status === "succeeded" || s.status === "failed") clearInterval(timer);
    }, 3000);
  } catch (e) { out.textContent = "could not reach the API"; }
};
