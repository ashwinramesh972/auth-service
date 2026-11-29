import os

from flask import Flask

from app.config import config_by_name
from app.extensions import db, migrate
from app.shared.errors import register_error_handlers


def create_app(config_name=None):
    config_name = config_name or os.getenv("APP_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)

    register_error_handlers(app)
    register_blueprints(app)

    return app


def register_blueprints(app):
    from app.health import health_bp

    app.register_blueprint(health_bp)
