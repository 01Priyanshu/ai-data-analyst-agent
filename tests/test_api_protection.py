from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from api_middleware import APIProtectionMiddleware
from api_v2 import app
from gemini_provider import GeminiProviderError


def create_test_app():
    test_app = FastAPI()

    test_app.add_middleware(
        APIProtectionMiddleware,
        max_body_bytes=100,
        max_concurrent=1,
    )

    @test_app.post("/upload")
    async def upload(request: Request):
        body = await request.body()

        return {"received": len(body)}

    return test_app


def test_request_id_header():
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert len(response.headers["X-Request-ID"]) == 32


def test_security_headers():
    client = TestClient(app)

    response = client.get("/health")

    assert (
        response.headers["X-Content-Type-Options"]
        == "nosniff"
    )

    assert (
        response.headers["Cache-Control"]
        == "no-store"
    )


def test_valid_request_body():
    client = TestClient(create_test_app())

    response = client.post(
        "/upload",
        content=b"hello world",
    )

    assert response.status_code == 200
    assert response.json()["received"] == 11


def test_oversized_request_body():
    client = TestClient(create_test_app())

    response = client.post(
        "/upload",
        content=b"x" * 101,
    )

    assert response.status_code == 413


def test_streamed_oversized_request():
    client = TestClient(create_test_app())

    chunks = iter([
        b"x" * 60,
        b"y" * 60,
    ])

    response = client.post(
        "/upload",
        content=chunks,
    )

    assert response.status_code == 413


def test_whitespace_question_rejected():
    client = TestClient(app)

    response = client.post(
        "/analysis/plan",
        data={"question": "   "},
    )

    assert response.status_code == 422


def test_structured_provider_error():
    error = GeminiProviderError(
        "Rate limit reached.",
        status_code=429,
        category="rate_limit",
    )

    assert error.status_code == 429
    assert error.category == "rate_limit"
    assert str(error) == "Rate limit reached."


def test_default_provider_error():
    error = GeminiProviderError(
        "Provider unavailable."
    )

    assert error.status_code == 503
    assert error.category == "provider_error"