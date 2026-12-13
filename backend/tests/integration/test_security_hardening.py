"""STRIDE negative, transport, boundary and static-serving regressions."""

import pytest

from app import create_app
from app.config import ProductionConfig
from app.security.deployment import register_deployment, validate_production
from flask import Flask
from limits.errors import StorageError
from conftest import post, sign_in


@pytest.mark.parametrize(
    "path",
    [
        "/api/admin/users",
        "/api/admin/users/unknown/update",
        "/api/admin/users/unknown/reset-password",
        "/api/admin/settings/roles",
        "/api/cases/unknown/archive",
        "/api/cases/unknown/delete",
    ],
)
def test_admin_mutations_reject_missing_csrf(client, path):
    sign_in(client, "admin")
    assert client.post(path, json={}).status_code == 400


def test_oversized_body_host_header_and_safe_unknown_routes(app, client):
    sign_in(client, "student")
    token = client.get("/api/auth/csrf").json["csrf_token"]
    response = client.post(
        "/api/cases",
        data=b"x" * (1024 * 1024 + 1),
        headers={"X-CSRFToken": token, "Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert (
        client.get("/api/health", headers={"Host": "attacker.invalid"}).status_code
        == 400
    )
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404 and response.is_json
    assert "Traceback" not in response.text and "SECRET_KEY" not in response.text


def test_maintenance_and_https_refuse_requests_without_redirect(app, client):
    app.config["MAINTENANCE_MODE"] = True
    assert client.get("/api/health").status_code == 503
    assert client.get("/api/health").headers["Retry-After"] == "60"
    app.config.update(MAINTENANCE_MODE=False, REQUIRE_HTTPS=True)
    assert client.get("/api/health").status_code == 400
    assert client.get("/api/health", base_url="https://localhost").status_code == 200
    assert client.post("/api/auth/login", json={}).status_code == 400


def test_same_origin_static_build_csp_and_path_safety(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text(
        '<html><script src="/assets/app.js"></script></html>', encoding="utf-8"
    )
    (tmp_path / "assets" / "app.js").write_text(
        "console.log('synthetic')", encoding="utf-8"
    )
    (tmp_path / "assets" / "private.db").write_text(
        "not downloadable", encoding="utf-8"
    )
    app = create_app(
        overrides={
            "SERVE_FRONTEND": True,
            "FRONTEND_DIST": str(tmp_path),
            "RATELIMIT_ENABLED": False,
        }
    )
    client = app.test_client()
    index = client.get("/")
    assert index.status_code == 200
    csp = index.headers["Content-Security-Policy"]
    assert (
        "script-src 'self'" in csp
        and "unsafe-inline" not in csp
        and "frame-ancestors 'none'" in csp
    )
    assert client.get("/assets/app.js").status_code == 200
    for path in (
        "/assets/private.db",
        "/assets/../../.env",
        "/instance/identity.db",
        "/api/unknown",
    ):
        assert client.get(path).status_code == 404
    assert "camera=()" in index.headers["Permissions-Policy"]


def test_untrusted_forwarded_headers_are_ignored(app, client):
    app.config["REQUIRE_HTTPS"] = True
    assert (
        client.get("/api/health", headers={"X-Forwarded-Proto": "https"}).status_code
        == 400
    )


def test_explicit_single_proxy_and_https_cookie_flags(app, client):
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    app.config.update(REQUIRE_HTTPS=True, SESSION_COOKIE_SECURE=True, PRODUCTION=True)
    headers = {"X-Forwarded-Proto": "https"}
    response = client.get("/api/auth/csrf", headers=headers)
    cookie = response.headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000"
    assert client.get("/api/health", headers=headers).status_code == 200


def test_rate_limit_store_failure_is_safe_and_does_not_allow_request(
    app, client, caplog
):
    @app.get("/test-storage-failure")
    def storage_failure():
        raise StorageError(RuntimeError("private-store-password-must-not-appear"))

    response = client.get("/test-storage-failure")
    assert response.status_code == 503
    assert "private-store-password" not in response.text
    assert "private-store-password" not in caplog.text


def test_production_rejects_debug_insecure_storage_and_missing_stores(tmp_path):
    app = Flask("production-validation", instance_path=str(tmp_path))
    app.config.from_object(ProductionConfig)
    app.config.update(DEBUG=True)
    with pytest.raises(RuntimeError, match="debug off"):
        validate_production(app)
    app.config.update(DEBUG=False, RATELIMIT_STORAGE_URI="memory://")
    with pytest.raises(RuntimeError, match="Redis"):
        validate_production(app)
    app.config["RATELIMIT_STORAGE_URI"] = "redis://remote.invalid:6379"
    with pytest.raises(RuntimeError, match="TLS"):
        validate_production(app)
    app.config["RATELIMIT_STORAGE_URI"] = "redis://127.0.0.1:6379"
    with pytest.raises(RuntimeError, match="store missing"):
        validate_production(app)


def test_script_and_sql_payloads_remain_data(client):
    sign_in(client, "student")
    payload = "<script>window.pwned=true</script> ' OR 1=1; --"
    response = post(client, "/api/cases", {"category": "Other", "description": payload})
    assert response.status_code == 201
    case = response.json["case"]
    assert client.get(f'/api/cases/{case["id"]}').json["case"]["description"] == payload
    assert client.get("/api/cases").json["items"][0]["id"] == case["id"]
