from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import api_v2
from gemini_provider import GeminiProviderError


@pytest.fixture
def client(monkeypatch):
    provider = SimpleNamespace(
        generate_sql=lambda question, schema:
        "SELECT SUM(Revenue) AS total FROM data"
    )

    monkeypatch.setattr(
        api_v2,
        "GeminiSQLProvider",
        lambda: provider,
    )

    with TestClient(api_v2.app) as test_client:
        yield test_client


def create_plan(client):
    response = client.post(
        "/analysis/plan",
        data={"question": "What is the total revenue?"},
    )

    assert response.status_code == 200

    return response.json()


def test_sample_plan(client):
    result = create_plan(client)

    assert result["status"] == "pending_approval"
    assert result["attempts"] == 1
    assert result["plan_token"]


def test_sample_execution(client):
    plan = create_plan(client)

    response = client.post(
        "/analysis/execute",
        data={
            "sql": plan["sql_query"],
            "plan_token": plan["plan_token"],
            "approved": "true",
        },
    )

    assert response.status_code == 200

    assert response.json()["data"][0][
        "total"
    ] == pytest.approx(802745.62)


def test_uploaded_dataset_analysis(client):
    content = b"Region,Revenue\nEast,100\nWest,200\n"

    response = client.post(
        "/analysis/plan",
        data={"question": "Total revenue"},
        files={"file": ("sales.csv", content)},
    )

    assert response.status_code == 200

    plan = response.json()

    response = client.post(
        "/analysis/execute",
        data={
            "sql": plan["sql_query"],
            "plan_token": plan["plan_token"],
            "approved": "true",
        },
        files={"file": ("sales.csv", content)},
    )

    assert response.status_code == 200
    assert response.json()["data"][0]["total"] == 300


def test_execution_requires_approval(client):
    plan = create_plan(client)

    response = client.post(
        "/analysis/execute",
        data={
            "sql": plan["sql_query"],
            "plan_token": plan["plan_token"],
            "approved": "false",
        },
    )

    assert response.status_code == 400


def test_reject_modified_query(client):
    plan = create_plan(client)

    response = client.post(
        "/analysis/execute",
        data={
            "sql": "SELECT COUNT(*) FROM data",
            "plan_token": plan["plan_token"],
            "approved": "true",
        },
    )

    assert response.status_code == 400


def test_reject_changed_dataset(client):
    plan = create_plan(client)

    response = client.post(
        "/analysis/execute",
        data={
            "sql": plan["sql_query"],
            "plan_token": plan["plan_token"],
            "approved": "true",
        },
        files={
            "file": (
                "different.csv",
                b"Revenue\n100\n200\n",
            )
        },
    )

    assert response.status_code == 400


def test_gemini_unavailable(client, monkeypatch):
    def unavailable(question, schema):
        raise GeminiProviderError(
            "Gemini is temporarily unavailable."
        )

    monkeypatch.setattr(
        api_v2,
        "GeminiSQLProvider",
        lambda: SimpleNamespace(generate_sql=unavailable),
    )

    response = client.post(
        "/analysis/plan",
        data={"question": "Show revenue"},
    )

    assert response.status_code == 503


def test_reject_unsafe_plan(client, monkeypatch):
    provider = SimpleNamespace(
        generate_sql=lambda question, schema:
        "DROP TABLE data"
    )

    monkeypatch.setattr(
        api_v2,
        "GeminiSQLProvider",
        lambda: provider,
    )

    response = client.post(
        "/analysis/plan",
        data={"question": "Test invalid query"},
    )

    assert response.status_code == 422