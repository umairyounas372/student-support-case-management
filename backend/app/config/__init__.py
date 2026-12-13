"""Local demonstration defaults and explicitly hardened production configuration."""

import os
from datetime import timedelta


class DevelopmentConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///identity.db"
    SQLALCHEMY_BINDS = {"cases": "sqlite:///cases.db"}
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY")
    CASE_ENCRYPTION_KEY = os.environ.get("CASE_ENCRYPTION_KEY")
    CASE_ENCRYPTION_KEYS = os.environ.get("CASE_ENCRYPTION_KEYS")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024
    MAX_FORM_MEMORY_SIZE = 64 * 1024
    MAX_FORM_PARTS = 20
    TRUSTED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
    FRONTEND_DIST = os.environ.get("FRONTEND_DIST")
    SERVE_FRONTEND = False
    REQUIRE_HTTPS = False
    TRUST_PROXY_HEADERS = False
    MAINTENANCE_MODE = False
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
    RATELIMIT_STORAGE_OPTIONS = {
        "socket_connect_timeout": 2,
        "socket_timeout": 2,
        "wrap_exceptions": True,
    }
    RATELIMIT_SWALLOW_ERRORS = False
    RATELIMIT_IN_MEMORY_FALLBACK_ENABLED = False
    TRUSTED_HOSTS = [
        item.strip()
        for item in os.environ.get("APP_TRUSTED_HOSTS", "localhost,127.0.0.1").split(
            ","
        )
        if item.strip()
    ]
    SERVE_FRONTEND = True
    REQUIRE_HTTPS = True
    # Only enable when Waitress listens on loopback behind the documented single proxy.
    TRUST_PROXY_HEADERS = os.environ.get("TRUST_PROXY_HEADERS") == "1"
