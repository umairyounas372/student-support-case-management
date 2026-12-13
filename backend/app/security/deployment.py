"""Production startup validation and safe same-origin static frontend serving."""

from pathlib import Path
from urllib.parse import urlsplit

from flask import abort, current_app, jsonify, request, send_from_directory
from sqlalchemy.engine import make_url
from werkzeug.middleware.proxy_fix import ProxyFix


def database_paths(app):
    values = [
        app.config["SQLALCHEMY_DATABASE_URI"],
        app.config["SQLALCHEMY_BINDS"]["cases"],
    ]
    result = []
    for value in values:
        url = make_url(value)
        if (
            url.get_backend_name() != "sqlite"
            or not url.database
            or url.database == ":memory:"
        ):
            raise RuntimeError("This deployment expects two persistent SQLite stores.")
        path = Path(url.database)
        result.append(path if path.is_absolute() else Path(app.instance_path) / path)
    return result


def validate_production(app):
    if not app.config["PRODUCTION"]:
        return
    if (
        app.debug
        or not app.config.get("SESSION_COOKIE_SECURE")
        or not app.config.get("REQUIRE_HTTPS")
    ):
        raise RuntimeError(
            "Production requires debug off, HTTPS and secure session cookies."
        )
    if not app.config.get("TRUSTED_HOSTS") or any(
        host in {"*", "."} for host in app.config["TRUSTED_HOSTS"]
    ):
        raise RuntimeError("Production requires explicit trusted hosts.")
    uri = urlsplit(app.config["RATELIMIT_STORAGE_URI"])
    if uri.scheme not in {"redis", "rediss"} or not uri.hostname:
        raise RuntimeError("Production requires a shared Redis rate-limit service.")
    if uri.scheme == "redis" and uri.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Remote Redis connections require TLS (rediss).")
    for path in database_paths(app):
        if not path.is_file():
            raise RuntimeError(
                "Production store missing; provision or restore explicitly before startup."
            )


def register_deployment(app):
    # Enabling this is safe only with a loopback-only WSGI listener and one proxy.
    if app.config.get("TRUST_PROXY_HEADERS"):
        app.wsgi_app = ProxyFix(
            app.wsgi_app, x_for=1, x_proto=1, x_host=0, x_port=0, x_prefix=0
        )

    @app.before_request
    def transport_and_maintenance():
        if app.config.get("MAINTENANCE_MODE"):
            response = jsonify(error="Service temporarily unavailable for maintenance.")
            response.headers["Retry-After"] = "60"
            return response, 503
        if app.config.get("REQUIRE_HTTPS") and not request.is_secure:
            # Refuse unsafe requests rather than redirecting a credential-bearing POST.
            return jsonify(error="HTTPS is required."), 400
        return None

    if not app.config.get("SERVE_FRONTEND"):
        return
    root = Path(
        app.config.get("FRONTEND_DIST")
        or Path(app.root_path).parents[1] / "frontend" / "dist"
    ).resolve()
    if not (root / "index.html").is_file():
        raise RuntimeError(
            "Build the frontend before enabling same-origin frontend serving."
        )

    @app.get("/")
    def frontend_index():
        return send_from_directory(root, "index.html")

    @app.get("/assets/<path:filename>")
    def frontend_asset(filename):
        if Path(filename).suffix.lower() not in {
            ".js",
            ".css",
            ".png",
            ".svg",
            ".webp",
            ".jpg",
            ".woff",
            ".woff2",
        }:
            abort(404)
        return send_from_directory(root / "assets", filename)
