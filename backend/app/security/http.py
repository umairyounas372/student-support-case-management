"""Consistent safe API errors and response headers."""

from flask import current_app, jsonify
from flask_wtf.csrf import CSRFError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException
from limits.errors import StorageError

from ..extensions import db
from ..modules.auth.validation import InputError
from .encryption import ProtectedDataError


def register_http(app):
    @app.errorhandler(StorageError)
    def rate_limit_storage_error(error):
        current_app.logger.error("Rate-limit storage unavailable; request refused.")
        return jsonify(error="Service unavailable. Please try again later."), 503

    @app.errorhandler(InputError)
    def invalid_input(error):
        db.session.rollback()
        return jsonify(error=str(error)), 400

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return (
            jsonify(error="Security token expired or invalid. Refresh and try again."),
            400,
        )

    @app.errorhandler(ProtectedDataError)
    def protected_data_error(error):
        current_app.logger.error(
            "Protected record cannot be read; operator review required."
        )
        return (
            jsonify(error="This record is unavailable. Contact your administrator."),
            503,
        )

    @app.errorhandler(HTTPException)
    def http_error(error):
        db.session.rollback()
        response = error.get_response()
        response.data = current_app.json.dumps(
            {"error": error.description if error.code == 409 else error.name}
        )
        response.content_type = "application/json"
        return response

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        # Do not log SQL parameters, credentials or request bodies.
        current_app.logger.error("Database operation failed (%s)", type(error).__name__)
        return jsonify(error="Service unavailable. Please try again later."), 503

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify(error="An unexpected error occurred."), 500

    @app.after_request
    def security_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
            "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
            "base-uri 'none'; form-action 'self'; object-src 'none'"
            if response.mimetype == "text/html"
            else "default-src 'none'; frame-ancestors 'none'"
        )
        if app.config["PRODUCTION"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response
