"""Development defaults; production configuration will be defined separately."""

import os
from datetime import timedelta


class DevelopmentConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///identity.db"
    SQLALCHEMY_BINDS = {"cases": "sqlite:///cases.db"}
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY")
    CASE_ENCRYPTION_KEY = os.environ.get("CASE_ENCRYPTION_KEY")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024
    SESSION_IDLE_SECONDS = 1800
    SESSION_ABSOLUTE_SECONDS = 28800
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_HEADERS_ENABLED = True
    PRODUCTION = False
    PROTOTYPE_DATASET = os.environ.get("PROTOTYPE_DATASET", "")


class ProductionConfig(DevelopmentConfig):
    PRODUCTION = True
    SESSION_COOKIE_SECURE = True
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
