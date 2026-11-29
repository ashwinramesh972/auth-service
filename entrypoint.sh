#!/bin/sh
set -e

# Local dev: create a signing key on first start (kept in the keys volume).
# Production sets JWT_PRIVATE_KEY instead, so nothing is generated.
if [ -z "$JWT_PRIVATE_KEY" ]; then
  flask --app wsgi generate-keys --if-missing --path "${JWT_PRIVATE_KEY_PATH:-keys/private.pem}"
fi

flask --app wsgi db upgrade

exec gunicorn -b 0.0.0.0:5000 -w "${GUNICORN_WORKERS:-2}" --access-logfile - wsgi:app
