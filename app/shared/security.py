import hashlib
import secrets

from werkzeug.security import check_password_hash, generate_password_hash

# Used when a login email doesn't exist, so the response takes about as long
# as a real password check (no way to probe which emails are registered).
_DUMMY_HASH = generate_password_hash("not-a-real-password")


def hash_password(password):
    return generate_password_hash(password)  # scrypt by default


def verify_password(password_hash, password):
    return check_password_hash(password_hash or _DUMMY_HASH, password)


def new_opaque_token():
    """Random token handed to the client. Only its hash is stored."""
    return secrets.token_urlsafe(48)


def hash_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()
