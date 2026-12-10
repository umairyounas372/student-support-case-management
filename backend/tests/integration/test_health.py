"""Check the public endpoint contract and CSRF enforcement at the API boundary."""



def test_health_is_public_and_contains_no_configuration(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_mutation_without_csrf_token_is_rejected(app):

    @app.post("/api/test-mutation")
    def mutation():
        return {"changed": True}

    assert app.test_client().post("/api/test-mutation").status_code == 400
