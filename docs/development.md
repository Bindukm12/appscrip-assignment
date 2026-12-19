# Local development

## With Docker
1. Copy `.env.example` to `.env` and set a MySQL password.
2. `docker compose up --build`
3. `docker compose exec web python manage.py seed_demo` (creates DEVICE-001 and three example rules, prints the device key)
4. Dashboard: http://localhost:5173, API: http://localhost:8000/api/, health: http://localhost:8000/health/
5. Simulator: `pip install requests` then `python simulator/device_simulator.py --key <KEY>`

## Without Docker
Needs MySQL 8 and Redis. In `backend/`: create a venv, `pip install -r requirements.txt`, then `python manage.py migrate` and `python manage.py seed_demo`. Run in separate terminals:
- `python manage.py runserver`
- `celery -A config worker -l info --pool=solo` (solo is for Windows)
- `celery -A config beat -l info`

Frontend: `cd frontend && npm install && npm run dev`.

## Tests
`docker compose exec web python manage.py test operations`

## Demo scenarios
- Outage and replay: `--disconnect-after 15 --disconnect-for 90`
- Burst: `--interval 0 --count 200 --disconnect-after 0`
- Notification failure: set `NOTIFICATIONS_SIMULATE_FAILURE=1` for the worker