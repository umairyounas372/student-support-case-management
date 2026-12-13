"""Disposable loopback-only browser-test server; never opens development records."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from cryptography.fernet import Fernet
from waitress import create_server

from app import create_app
from app.extensions import db
from app.models import User


def main():
    with tempfile.TemporaryDirectory(prefix="student-support-e2e-") as temporary:
        directory = Path(temporary)
        app = create_app(
            overrides={
                "SECRET_KEY": "isolated-browser-test-signing-secret-only",
                "CASE_ENCRYPTION_KEY": Fernet.generate_key(),
                "CASE_ENCRYPTION_KEYS": None,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(directory / 'identity.db').as_posix()}",
                "SQLALCHEMY_BINDS": {
                    "cases": f"sqlite:///{(directory / 'cases.db').as_posix()}"
                },
                "RATELIMIT_ENABLED": False,
                "SERVE_FRONTEND": True,
                "FRONTEND_DIST": str(
                    Path(__file__).resolve().parents[2] / "frontend" / "dist"
                ),
                "PRODUCTION": False,
                "REQUIRE_HTTPS": False,
                "TRUST_PROXY_HEADERS": False,
                "MAINTENANCE_MODE": False,
                "SESSION_COOKIE_SECURE": False,
                "PROTOTYPE_DATASET": "synthetic",
                "TRUSTED_HOSTS": ["127.0.0.1", "localhost"],
            }
        )
        with app.app_context():
            db.create_all()
            for login, role, name, number in (
                ("student", "student", "Synthetic Student", "E2E001"),
                ("other.student", "student", "Other Student", "E2E002"),
                ("staff", "staff", "Synthetic Adviser", None),
                ("admin", "admin", "Synthetic Administrator", None),
            ):
                user = User(
                    login=login,
                    role=role,
                    full_name=name,
                    student_number=number,
                    course="Computing" if number else None,
                )
                user.set_password("synthetic browser test passphrase")
                db.session.add(user)
            db.session.commit()
        server = create_server(app, host="127.0.0.1", port=0, threads=4)
        print(json.dumps({"e2e_port": server.effective_port}), flush=True)
        try:
            server.run()
        finally:
            server.close()
            with app.app_context():
                db.session.remove()
                for engine in db.engines.values():
                    engine.dispose()


if __name__ == "__main__":
    main()
