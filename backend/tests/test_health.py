def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_accessible(client):
    response = client.get("/docs")
    assert response.status_code == 200


def test_stub_analyze_exists(client):
    response = client.post("/api/v1/analyze")
    assert response.status_code == 200


def test_stub_patients_exists(client):
    response = client.get("/api/v1/patients")
    assert response.status_code == 200
