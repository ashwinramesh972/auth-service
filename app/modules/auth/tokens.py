"""Access tokens: RS256 JWTs.

Only this service holds the private key. Every other service verifies tokens
with the public key, which it can fetch from /.well-known/jwks.json — so they
never need to call us on each request.
"""

import base64
import hashlib
import uuid
from datetime import timedelta
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import current_app

from app.extensions import get_redis
from app.shared.errors import ApiError
from app.shared.models import utcnow

ALGORITHM = "RS256"
BLOCKLIST_PREFIX = "auth:blocklist:"


def generate_private_key_pem():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


class TokenManager:
    def init_app(self, app):
        # loaded on first use, so commands like `flask generate-keys` work before a key exists
        self._config = app.config
        self._private_key = None

    def _load(self):
        if self._private_key is None:
            pem = self._config["JWT_PRIVATE_KEY"] or self._read_key_file(self._config)
            self._private_key = serialization.load_pem_private_key(pem.encode(), password=None)
            self._public_key = self._private_key.public_key()
            self._kid = self._key_id(self._public_key)

    @property
    def private_key(self):
        self._load()
        return self._private_key

    @property
    def public_key(self):
        self._load()
        return self._public_key

    @property
    def kid(self):
        self._load()
        return self._kid

    @staticmethod
    def _read_key_file(config):
        path = Path(config["JWT_PRIVATE_KEY_PATH"])
        if not path.exists():
            raise RuntimeError(
                f"No JWT private key. Set JWT_PRIVATE_KEY, or run "
                f"`flask generate-keys` to create {path}."
            )
        return path.read_text()

    @staticmethod
    def _key_id(public_key):
        der = public_key.public_bytes(
            serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        digest = hashlib.sha256(der).digest()
        return base64.urlsafe_b64encode(digest).decode().rstrip("=")[:16]

    def create_access_token(self, user):
        cfg = current_app.config
        now = utcnow()
        expires_in = cfg["ACCESS_TOKEN_MINUTES"] * 60
        claims = {
            "sub": str(user.id),
            "email": user.email,
            "name": user.full_name,
            "roles": list(user.roles or []),
            # when the account was created (unix time) — lets other services apply
            # "account age" rules without calling this service
            "joined_at": int(user.created_at.timestamp()) if user.created_at else None,
            "type": "access",
            "iss": cfg["JWT_ISSUER"],
            "aud": cfg["JWT_AUDIENCE"],
            "iat": now,
            "exp": now + timedelta(seconds=expires_in),
            "jti": uuid.uuid4().hex,
        }
        token = jwt.encode(claims, self.private_key, algorithm=ALGORITHM,
                           headers={"kid": self.kid})
        return token, expires_in

    def decode_access_token(self, token):
        cfg = current_app.config
        try:
            claims = jwt.decode(
                token,
                self.public_key,
                algorithms=[ALGORITHM],
                audience=cfg["JWT_AUDIENCE"],
                issuer=cfg["JWT_ISSUER"],
                options={"require": ["exp", "iat", "sub", "jti"]},
            )
        except jwt.ExpiredSignatureError as err:
            raise ApiError("Token has expired", 401) from err
        except jwt.InvalidTokenError as err:
            raise ApiError("Invalid token", 401) from err

        if claims.get("type") != "access":
            raise ApiError("Invalid token", 401)
        return claims

    def jwks(self):
        jwk = jwt.algorithms.RSAAlgorithm.to_jwk(self.public_key, as_dict=True)
        jwk.update({"kid": self.kid, "alg": ALGORITHM, "use": "sig"})
        return {"keys": [jwk]}


token_manager = TokenManager()


# --- access token blocklist (logout before expiry) ---

def revoke_access_token(claims):
    ttl = int(claims["exp"] - utcnow().timestamp())
    if ttl > 0:
        get_redis().setex(f"{BLOCKLIST_PREFIX}{claims['jti']}", ttl, "1")


def is_access_token_revoked(jti):
    return get_redis().exists(f"{BLOCKLIST_PREFIX}{jti}") == 1
