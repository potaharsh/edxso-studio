# Architecture
## System
```mermaid
flowchart LR
  U[User browser] --> CF[Cloudflare WAF<br/>PLANNED, not deployed]
  CF -.-> N[Nginx<br/>rate limits, headers]
  N --> W[Static web page]
  N --> A[API: FastAPI]
  A --> R[(Redis queue)]
  A --> D[(Postgres)]
  R --> K[Worker]
  K --> D
  C[Reconciler] --> D
  E[Exporter] --> R
  E --> D
  E --> N
  P[Prometheus] --> A
  P --> E
  G[Grafana] --> P
```
## Trust boundaries
```mermaid
flowchart TB
  subgraph Untrusted
    U[Any user or bot]
  end
  subgraph Edge
    N[Nginx: rate limit, /metrics hidden]
  end
  subgraph Application
    A[API: API key check, role studio_app]
    K[Worker and reconciler: role studio_worker]
    R[(Redis: internal only)]
  end
  subgraph Data
    D[(Postgres: row level security, hashed keys)]
  end
  U -->|HTTP| N --> A
  A --> R --> K
  A -->|own rows only| D
  K -->|job and credit updates| D
```
The app is bound to 127.0.0.1 and has no TLS. Cloudflare is the planned outer layer: it could absorb
large floods, challenge bots and apply managed WAF rules, which Nginx here cannot. It could not stop
a logged-in user who stays under the limits, or a flaw in our own authorization.
