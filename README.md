# auth-service

Authentication service — users, login, roles, JWT (RS256) access tokens and refresh tokens.

A standalone Flask service built to be reused across my projects. First used by
[Evenza](https://github.com/ashwinramesh972/Evenza).

**Stack:** Flask · SQLAlchemy · PostgreSQL · Redis · PyJWT (RS256) · Docker

## Features

- Register / login with email + password (scrypt hashing)
- **RS256 access tokens** (15 min). Only this service has the private key; other services verify
  tokens with the public key from `/.well-known/jwks.json` — no call back to this service
- **Refresh tokens** in an httpOnly cookie, **rotated on every use**. If an old refresh token is
  ever used again (stolen), the whole session family is revoked
- Logout (access token blocklisted in Redis until it expires), logout from all devices
- Roles configured per project through env vars (`ALLOWED_ROLES`, `SIGNUP_ROLES`)
- Admin: list/search users, change roles, ban/unban (ban kills all sessions)
- Ban appeals: a banned user (who can't log in) sends an appeal with their email + password; admins accept
  (unbans, emails them) or reject (7-day wait before the next appeal)
- Forgot / reset password with single-use, expiring links
- Same response shape everywhere: `{status, message, data, code}`

## API

| Method | Path | Auth | What |
|---|---|---|---|
| POST | `/register` | – | create account → access token + refresh cookie |
| POST | `/login` | – | access token + refresh cookie |
| POST | `/refresh` | cookie | new access token, rotates the cookie |
| POST | `/logout` | cookie (+ bearer) | revokes this session |
| POST | `/logout-all` | bearer | revokes every session of the user |
| POST | `/change-password` | bearer | logs out other sessions |
| POST | `/password/forgot` | – | emails a reset link (same answer for unknown emails) |
| POST | `/password/reset` | – | sets a new password with the link token |
| GET / PATCH | `/users/me` | bearer | own profile |
| GET | `/users?search=&page=&per_page=&banned=` | admin | list users |
| GET | `/users/<id>` | admin | one user |
| PUT | `/users/<id>/roles` | admin | replace roles |
| POST | `/users/<id>/ban` · `/unban` | admin | ban / unban |
| POST | `/appeals` | public (email + password) | banned user sends an appeal (one open at a time) |
| POST | `/appeals/status` | public (email + password) | ban reason + latest appeal |
| GET | `/appeals?status=open\|accepted\|rejected\|all` | admin | appeal inbox (+ open count) |
| POST | `/appeals/<id>/accept` · `/reject` | admin | decide (optional note); accept unbans |
| GET | `/.well-known/jwks.json` | – | public key for verifying tokens |
| GET | `/health` · `/health/ready` | – | liveness / database check |

Access token claims: `sub` (user id), `email`, `name`, `roles`, `joined_at` (account creation, unix time), `iss`, `aud`, `exp`, `jti`.

### Verifying tokens in another service

```python
import jwt
jwks = jwt.PyJWKClient("http://auth:5000/.well-known/jwks.json")  # caches the key

def verify(token):
    key = jwks.get_signing_key_from_jwt(token).key
    return jwt.decode(token, key, algorithms=["RS256"], audience="app", issuer="auth-service")
```

## Run it on its own

```bash
cp .env.example .env
docker compose up --build
```

Service: http://localhost:5001/health · Postgres: localhost:5433

On first start the container runs the migrations and creates a dev signing key in the `keys`
volume. Create an admin with:

```bash
docker compose exec auth flask --app wsgi create-admin
```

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
Set the project's roles there too, e.g. `ALLOWED_ROLES=joiner,creator,admin`,
`SIGNUP_ROLES=joiner,creator`, and its own `JWT_AUDIENCE`.

## Develop without Docker

```bash
python -m venv .venv && source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

## Credits

Designed and built by Ashwin P, pair-programming with [Claude](https://claude.ai) (Anthropic).
