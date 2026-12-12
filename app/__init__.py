import os

from flask import Flask

from app.config import config_by_name
from app.extensions import cors, db, init_redis, migrate
from app.shared.errors import register_error_handlers


def create_app(config_name=None, overrides=None):
    config_name = config_name or os.getenv("APP_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    if overrides:
        app.config.update(overrides)

    db.init_app(app)
    migrate.init_app(app, db)
    init_redis(app)
    if app.config["CORS_ORIGINS"]:
        cors.init_app(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    from app import models  # noqa: F401  (register models with SQLAlchemy)
    from app.modules.auth.tokens import token_manager

    token_manager.init_app(app)

    register_error_handlers(app)
    register_blueprints(app)
    register_cli(app)

    return app


def register_blueprints(app):
    from app.health import health_bp
    from app.modules.appeals.routes import appeals_bp
    from app.modules.auth.routes import auth_bp
    from app.modules.password_reset.routes import password_reset_bp
    from app.modules.users.routes import users_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(password_reset_bp, url_prefix="/password")
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(appeals_bp, url_prefix="/appeals")


def register_cli(app):
    from app.cli import create_admin, generate_keys

    app.cli.add_command(create_admin)
    app.cli.add_command(generate_keys)
