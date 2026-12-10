"""Application factory: assemble configuration, extensions and feature modules."""

from flask import Flask

from .config import DevelopmentConfig
from .extensions import csrf, db
from .modules.health.routes import health_bp


def create_app(config=DevelopmentConfig):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config)
    db.init_app(app)
    csrf.init_app(app)
    app.register_blueprint(health_bp, url_prefix="/api")
    return app
