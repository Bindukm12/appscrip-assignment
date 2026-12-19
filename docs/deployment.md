# Deployment notes

This project has only been run locally with Docker Compose; it is not deployed to a cloud.

How I would deploy it:
- Run web (Daphne), celery, celery-beat and frontend (built static files behind Nginx) as separate containers or services; use managed MySQL and managed Redis.
- Put a load balancer or reverse proxy with HTTPS in front; WebSocket traffic needs upgrade support.
- Scale: add Celery workers as the queue grows, add web replicas behind the proxy. Run exactly one Beat instance.
- Monitoring: scrape `/health/`, alert on queue length, worker failures and notification failures; ship logs to a central store.
- Secrets: environment variables or a secrets manager, never in the repo; rotate device API keys, set DEBUG=0 and real ALLOWED_HOSTS.
- Before production: add operator authentication and per-device key hashing.