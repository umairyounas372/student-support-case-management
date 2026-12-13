"""WSGI entry point used by Flask CLI and Waitress."""

from app import create_app
from app.config import DevelopmentConfig, ProductionConfig
import os

app = create_app(
    ProductionConfig if os.environ.get("APP_ENV") == "production" else DevelopmentConfig
)
