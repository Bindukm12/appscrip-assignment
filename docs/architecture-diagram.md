# Architecture

```mermaid
flowchart LR
  SIM[Device Simulator] -->|HTTP POST /api/ingest/| API[Django REST API]
  API -->|save event, unique device + event_id| DB[(MySQL)]
  API -->|enqueue process_event| REDIS[(Redis)]
  REDIS --> WORKER[Celery Worker]
  BEAT[Celery Beat every 30s] -->|periodic_checks| REDIS
  WORKER -->|rules, incidents, notifications, evaluation log| DB
  WORKER -->|broadcast| REDIS
  API -->|broadcast| REDIS
  REDIS -->|Channels layer| WS[Django Channels WebSocket]
  WS -->|live updates| UI[React Dashboard]
  UI -->|REST: lists, acknowledge, resolve| API
```

## Event flow
1. Device POSTs an event with its API key.
2. API validates it, rejects bad input, stores it in MySQL (duplicates are blocked by a unique constraint).
3. API moves `last_seen` forward only, queues a Celery task, returns HTTP 202.
4. Worker evaluates enabled rules, writes a RuleEvaluationLog row for each, creates or updates an incident and saves a pending notification in one transaction.
5. Notification delivery runs as its own task and retries on failure.
6. Changes are broadcast over WebSocket; the dashboard also reloads from REST after any reconnect.
