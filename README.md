# auth-service

Authentication service — users, login, roles, JWT (RS256) access tokens and refresh tokens.

A standalone Flask service built to be reused across my projects. First used by
[Evenza](https://github.com/ashwinramesh972/Evenza).

**Stack:** Flask · SQLAlchemy · PostgreSQL · Redis · Docker

## Run it on its own

```bash
cp .env.example .env
docker compose up --build
```

Service: http://localhost:5001/health · Postgres: localhost:5433

## Use it in a project

Clone this repo next to the project and build it from the project's compose file:

```yaml
auth:
  build: ../auth-service
  environment:
    DATABASE_URL: postgresql+psycopg://user:pass@postgres:5432/myproject_auth_db
  ports:
    - "5001:5000"
```

Each project runs its own copy with its own database — only the `.env` changes.

## Develop without Docker

```bash
python -m venv .venv && source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

## Credits

Designed and built by Ashwin P, pair-programming with [Claude](https://claude.ai) (Anthropic).
