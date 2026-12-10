"""Check the public endpoint contract and CSRF enforcement at the API boundary."""

from app import create_app


def test_health_is_public_and_contains_no_configuration():
    client = create_app().test_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_mutation_without_csrf_token_is_rejected():
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-only-secret")

    @app.post("/api/test-mutation")
    def mutation():
        return {"changed": True}

    assert app.test_client().post("/api/test-mutation").status_code == 400
