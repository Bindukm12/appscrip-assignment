# Real-Time Operations Platform
**Live demo:** [Open the dashboard](https://legendary-guide-9779v5rgpgg6cp5jv-5173.app.github.dev)
[The demo database is fresh. Run the simulator (see Quick start) to generate live events.]
> The demo runs on a GitHub Codespace, so it's only available while the Codespace is running. If the link doesn't open, run the project locally with the steps in [Quick start](#quick-start).
Devices send events to a Django REST API. Events are stored in MySQL, processed by Celery workers that evaluate operator-defined rules, and turned into incidents and notifications. A React dashboard shows devices, events and incidents live over WebSockets. A Python simulator demonstrates event generation, disconnection, offline buffering, reconnection and replay.

Stack: Python, Django, Django REST Framework, MySQL 8, Celery, Redis, Django Channels, React + Vite, Docker Compose.

## Quick start
1. Copy `.env.example` to `.env` and set a MySQL password.
2. `docker compose up --build`
3. `docker compose exec web python manage.py seed_demo`
4. Open http://localhost:5173 (dashboard) and http://localhost:8000/health/
5. `pip install requests`, then `python simulator/device_simulator.py --key demo-device-key-001 --disconnect-after 15 --disconnect-for 90`

## Tests
`docker compose exec web python manage.py test operations`

## Documentation
- [Architecture and trade-offs](docs/architecture.md)
- [Architecture diagram and event flow](docs/architecture-diagram.md)
- [Failure handling and guarantees](docs/failure-handling.md)
- [Local development](docs/development.md)
- [Deployment notes](docs/deployment.md)

The project has only been run locally; see the deployment notes for how it would be deployed.
