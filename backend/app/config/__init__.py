"""Development defaults; production configuration will be defined separately."""

import os


class DevelopmentConfig:
    SQLALCHEMY_DATABASE_URI = "sqlite:///support.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024
