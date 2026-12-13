"""Application factory: assemble configuration, extensions and feature modules."""

from pathlib import Path
import secrets

from flask import Flask

from .config import DevelopmentConfig
from .extensions import csrf, db, limiter, login_manager
from .modules.health.routes import health_bp


def create_app(config=DevelopmentConfig, overrides=None):
    app = Flask(__name__, instance_relative_config=True, static_folder=None)
    app.config.from_object(config)
    if overrides:
        app.config.update(overrides)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if app.config["PRODUCTION"]:
        if not app.config.get("SECRET_KEY") or len(app.config["SECRET_KEY"]) < 32:
            raise RuntimeError(
                "Production requires a private SECRET_KEY of at least 32 characters."
            )
        if app.config["RATELIMIT_STORAGE_URI"] == "memory://":
            raise RuntimeError(
                "Production requires shared persistent rate-limit storage."
            )
    elif not app.config.get("SECRET_KEY"):
        # Persist a development-only key locally instead of committing a shared default.
        key_file = Path(app.instance_path) / ".session-key"
        try:
            with key_file.open("x", encoding="utf-8") as handle:
                handle.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.config["SECRET_KEY"] = key_file.read_text(encoding="utf-8").strip()
    from .security.sessions import enforce_session
    from .security.http import register_http
    from .modules.auth.routes import auth_bp
    from .modules.users.routes import users_bp
    from .cli import register_commands
    from .security.encryption import configure_encryption
    from .modules.cases.routes import cases_bp
    from .modules.audit.routes import audit_bp
    from .modules.users.access_settings import access_bp
    from .security.access import enforce_capability
    from .security.deployment import validate_production, register_deployment

    validate_production(app)
    db.init_app(app)
    configure_encryption(app)
    login_manager.init_app(app)
    register_deployment(app)
    app.before_request(enforce_session)
    csrf.init_app(app)
    try:
        limiter.init_app(app)
        if app.config["PRODUCTION"] and not limiter.storage.check():
            raise RuntimeError("Rate-limit check failed.")
    except Exception:
        if app.config["PRODUCTION"]:
            raise RuntimeError(
                "Production rate-limit storage unavailable; check private service configuration."
            ) from None
        raise
    app.before_request(enforce_capability)
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/admin")
    app.register_blueprint(cases_bp, url_prefix="/api/cases")
    app.register_blueprint(audit_bp, url_prefix="/api/admin/audit")
    app.register_blueprint(access_bp, url_prefix="/api/admin/settings")
    register_http(app)
    register_commands(app)
    return app
