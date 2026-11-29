# auth-service

Authentication service — a standalone Flask service reused across projects (first user: Evenza).

## Must stay project-agnostic
Nothing project-specific goes here (no events, badges, etc). Anything a project needs on top
belongs in that project's core service. Configuration comes only from env vars.

## Commands
```bash
docker compose up --build              # service on :5001, postgres on :5433
pytest -q                              # tests
ruff check .                           # lint
flask --app wsgi db migrate -m "..."   # new migration (then review it)
```

## Rules
- Layers: routes → controller → service → repository → model, inside `app/modules/<feature>/`.
  Controllers never query the DB; services never touch `request`.
- Raise `ApiError` from services; the global handler builds the response. No try/except in controllers.
- Validate request bodies with marshmallow schemas.
- Every endpoint returns `{status, message, data, code}` and gets at least one pytest test.
- No secrets in code. New env vars go in `.env.example`.

## Git
- One branch per step: `feat/NN-short-name`, PR into `main`.
- Commit messages: short, lowercase, plain ("add refresh token rotation").
