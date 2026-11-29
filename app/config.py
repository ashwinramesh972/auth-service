import os


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes")


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class Config:
    SERVICE_NAME = "auth"
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://auth:auth@localhost:5433/auth_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CORS_ORIGINS = env_list("CORS_ORIGINS")

    # --- tokens ---
    JWT_ISSUER = os.getenv("JWT_ISSUER", "auth-service")
    JWT_AUDIENCE = os.getenv("JWT_AUDIENCE", "app")
    # PEM contents (production) or a file path (local dev)
    JWT_PRIVATE_KEY = os.getenv("JWT_PRIVATE_KEY")
    JWT_PRIVATE_KEY_PATH = os.getenv("JWT_PRIVATE_KEY_PATH", "keys/private.pem")
    ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))
    REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "14"))

    REFRESH_COOKIE_NAME = os.getenv("REFRESH_COOKIE_NAME", "refresh_token")
    REFRESH_COOKIE_SECURE = env_bool("REFRESH_COOKIE_SECURE", True)
    REFRESH_COOKIE_SAMESITE = os.getenv("REFRESH_COOKIE_SAMESITE", "Lax")
    REFRESH_COOKIE_PATH = os.getenv("REFRESH_COOKIE_PATH", "/")

    # --- roles: each project decides its own ---
    ALLOWED_ROLES = env_list("ALLOWED_ROLES", "user,admin")
    SIGNUP_ROLES = env_list("SIGNUP_ROLES", "user")  # roles a user may pick when registering
    DEFAULT_ROLE = os.getenv("DEFAULT_ROLE", "user")
    ADMIN_ROLE = os.getenv("ADMIN_ROLE", "admin")

    PASSWORD_MIN_LENGTH = int(os.getenv("PASSWORD_MIN_LENGTH", "8"))

    # --- password reset ---
    RESET_TOKEN_MINUTES = int(os.getenv("RESET_TOKEN_MINUTES", "30"))
    PASSWORD_RESET_URL = os.getenv(
        "PASSWORD_RESET_URL", "http://localhost:5173/reset-password?token={token}"
    )

    # --- mail (leave MAIL_SERVER empty in dev: emails are logged instead) ---
    MAIL_SERVER = os.getenv("MAIL_SERVER", "")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_USE_TLS = env_bool("MAIL_USE_TLS", True)
    MAIL_FROM = os.getenv("MAIL_FROM", "no-reply@example.com")


class DevelopmentConfig(Config):
    DEBUG = True
    REFRESH_COOKIE_SECURE = env_bool("REFRESH_COOKIE_SECURE", False)


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    REFRESH_COOKIE_SECURE = False
    ALLOWED_ROLES = ["user", "organizer", "admin"]
    SIGNUP_ROLES = ["user", "organizer"]
    DEFAULT_ROLE = "user"
    MAIL_SERVER = ""


class ProductionConfig(Config):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
