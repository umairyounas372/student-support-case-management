"""WSGI entry point used by Flask CLI and Waitress."""

from app import create_app

app = create_app()
