# Local development

## With Docker
1. Copy `.env.example` to `.env` and set a MySQL password.
2. `docker compose up --build`
3. `docker compose exec web python manage.py seed_demo` (prints the device key)
4. Dashboard: http://localhost:5173, API: http://localhost:8000/api/, health: http://localhost:8000/health/
5. Simulator: `cd simulator && pip install requests && python device_simulator.py --key <KEY>`

## Without Docker
Needs MySQL 8 and Redis. In `backend/`: create a venv, `pip install -r requirements.txt`, run `python manage.py migrate`, `seed_demo`, then in three terminals: `python manage.py runserver`, `celery -A config worker -l info --pool=solo` (solo is for Windows), `celery -A config beat -l info`. Frontend: `cd frontend && npm install && npm run dev`.

## Tests
`cd backend && python manage.py test operations`

## Demo scenarios
- Outage and replay: `--disconnect-after 15 --disconnect-for 90`
- Burst: `--interval 0 --count 200 --disconnect-after 0`
- Notification failure: set `NOTIFICATIONS_SIMULATE_FAILURE=1` for the worker
# Deployment notes

This project has only been run locally with Docker Compose; it is not deployed to a cloud.

How I would deploy it:
- Run web (Daphne), celery, celery-beat and frontend (built static files behind Nginx) as separate containers or services; use managed MySQL and managed Redis.
- Put a load balancer or reverse proxy with HTTPS in front; WebSocket traffic needs upgrade support.
- Scale: add Celery workers as the queue grows, add web replicas behind the proxy. Run exactly one Beat instance.
- Monitoring: scrape `/health/`, alert on queue length, worker failures and notification failures; ship logs to a central store.
- Secrets: environment variables or a secrets manager, never in the repo; rotate device API keys, set DEBUG=0 and real ALLOWED_HOSTS.
- Before production: add operator authentication and per-device key hashing.