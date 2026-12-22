from fastapi.testclient import TestClient

from web_app import app

client = TestClient(app)


def test_dashboard_page():
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "AI Data Analyst" in response.text


def test_mounted_health_endpoint():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_mounted_api_documentation():
    response = client.get("/api/docs")

    assert response.status_code == 200


def test_plotly_library():
    response = client.get("/plotly.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert len(response.content) > 1000