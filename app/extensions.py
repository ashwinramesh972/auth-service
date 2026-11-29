import redis
from flask import current_app
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
cors = CORS()


def init_redis(app):
    # from_url doesn't connect yet, so this is safe at startup
    app.extensions["redis"] = redis.from_url(app.config["REDIS_URL"], decode_responses=True)


def get_redis():
    return current_app.extensions["redis"]
