# Blameless postmortem: video generation outage
The incident is the **fictional** one in the assignment brief. Times are IST, on a Friday.

## Summary
A new frontend was deployed manually and called `http://localhost:8000/api`. Sign-ups kept working but
every Generate Video click failed, and credits were still deducted. The old version was restored at 14:10.

## Impact
- Video generation unavailable from about 10:05 to 14:10 (about 4 hours).
- 312 generations failed. Credits had not been refunded when service was restored.
- Customers found the problem before the team did, so trust was affected.

## Timeline
| Time | Event |
|---|---|
| 10:05 | New frontend deployed manually |
| 10:20 | Sign-ups continue, every generate click fails, credits still deducted |
| 12:40 | First complaint, by WhatsApp |
| 13:30 | Developer finds the frontend calling localhost |
| 14:10 | Old version restored manually |

## Root cause
A development API address was shipped to production. The process allowed it:
- configuration was part of the build and nothing checked it;
- deployment was manual, with no smoke test and no automatic rollback;
- credits were not tied to a successful job.

## An open question in the facts
If the browser called localhost, the generate request never reached our server, yet credits were deducted.
**Assumption:** deduction happened in a separate call (for example, straight to the database or a billing
endpoint) that did not use the broken address. This must be confirmed from that service's logs.

## Detection gap
2 h 20 min passed between the first failure (10:20) and the first complaint (12:40), and no alert fired.
Server error rates would not help, because the failing requests never arrived. Detection has to check
what the browser receives, or notice that generate requests have dropped to zero while users are active.

## Finding affected users and refunding
1. Freeze the evidence: copy credit records and application logs for 10:05-14:10.
2. List every deduction in that window that has no successful job.
3. Refund each one once, recording (incident id, deduction id) with a unique constraint so a rerun cannot
   refund twice.
4. Check that the total matches the 312 failures and explain any difference.
5. Tell affected users what happened and what was refunded.

Illustrative query, assuming a `credit_ledger` table (our demo does not have one):
```sql
SELECT l.user_id, count(*) AS refunds_due
FROM credit_ledger l
LEFT JOIN jobs j ON j.id = l.job_id AND j.status = 'succeeded'
WHERE l.amount < 0 AND j.id IS NULL
  AND l.created_at BETWEEN :start AND :end
GROUP BY l.user_id;
```

## Corrective actions
Owners are roles in a fictional team.
| # | Action | Owner | Priority | In this repo |
|---|---|---|---|---|
| 1 | Refund affected users and tell them | Support lead | P0 | plan above |
| 2 | Deduct credits only when a job succeeds | Backend lead | P0 | done |
| 3 | Use a relative API path and block localhost in CI | Frontend lead | P0 | done |
| 4 | Alert when the served config is wrong | DevOps | P0 | done |
| 5 | Deploy only through CI, with a smoke test after each release | DevOps | P1 | not done |
| 6 | Automatic rollback when the smoke test fails | DevOps | P1 | not done |
| 7 | Alert when generate requests drop to zero during active hours | DevOps | P2 | not done |
| 8 | Require review for releases; avoid unattended Friday deploys | Engineering manager | P2 | not done |

## What would have prevented or shortened it
- **Prevented:** the CI localhost check (3) stops this exact build, if releases go through CI (5).
- **Shortened:** the `FrontendPointsAtWrongAPI` alert fires about 1-2 minutes after a bad deploy.
  `tests/incident_drill.sh` recreates the failure and times it.
- **No money lost:** charging only on success (2) means a failed click costs nothing.

## Blameless note
The person who deployed followed the process that existed. The fixes change the process.
