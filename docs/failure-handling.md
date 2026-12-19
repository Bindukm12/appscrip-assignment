# Failure handling

| Problem | What happens |
|---|---|
| Duplicate event | Unique constraint on (device, event_id); API answers 200 "duplicate" so the device can drop it |
| Out-of-order / replayed event | Original timestamp is kept; `last_seen` only moves forward via a conditional update |
| Device disconnects | Silence rule raises an incident; Beat marks the device offline after 60s |
| Device reconnects | Simulator replays its buffer file oldest first, then returns to live sending |
| Simulator crashes | Buffer is a JSON file written before sending, so replay continues on the next run |
| Worker crash mid-task | Late ack and reject-on-worker-lost: the task goes back to the queue |
| Task retried | Rule evaluation log has a unique (event, rule) row written in the same transaction as the incident, so a retry has no extra effect |
| Redis down at ingest | Event is already saved; Beat re-queues unprocessed events later |
| Notification delivery fails | Stays pending, attempts counted, retried by Beat, marked failed after 5 attempts |
| Event burst | API only stores and queues; workers drain the queue |
| WebSocket drops | Dashboard reconnects every 2s and reloads state from REST |

## Guarantees
At-least-once task delivery plus idempotent processing. We do **not** claim exactly-once processing.

## Known limitations
- Operator API and WebSocket have no user login (out of scope for this assignment).
- Silence incidents are resolved manually by the operator.
- Docker setup runs the Vite dev server and a single instance of each service.