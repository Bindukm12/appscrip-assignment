# Architecture and design decisions

## Components
| Component | Role |
|---|---|
| Django + DRF | Ingest API, operator APIs, health check |
| MySQL 8 | Devices, events, rules, incidents, notifications, rule evaluation log |
| Redis | Celery broker and Channels layer |
| Celery worker | Rule evaluation, notification delivery |
| Celery Beat | Every 30s: mark silent devices offline, silence rules, notification retries, re-queue unprocessed events |
| Django Channels | WebSocket pushes to the dashboard |
| React + Vite | Operations dashboard |
| Python simulator | Event generation, outage, offline buffer, replay |

## Decisions, alternatives, trade-offs
- **Django over Flask:** ORM, migrations, admin and DRF are built in, so less glue code. Trade-off: heavier than Flask.
- **MySQL for storage:** relational data with constraints; the unique (device, event_id) constraint does deduplication safely under concurrency. Alternative: a time-series DB, which is better at very high volume but weaker for incident workflow.
- **Redis + Celery:** the API returns fast and rule evaluation scales by adding workers. Alternatives: RabbitMQ or Kafka (stronger guarantees and throughput, more to operate).
- **WebSockets for the dashboard:** instant pushes. Alternative: polling, which is simpler but wasteful and slower. The dashboard still reloads over REST after a reconnect, so a missed message never leaves it stale.
- **Simulator over HTTP:** simple, debuggable and matches how real devices commonly report. Alternative: MQTT, better for constrained devices and flaky links.
- **Incident dedup:** a unique `open_key` (rule + device) while an incident is open, plus `select_for_update`. Resolving clears the key so a new incident can open.
- **Outbox for notifications:** the notification row is saved in the same transaction as the incident, delivery happens afterwards and can be retried.
