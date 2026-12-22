import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api_v2


@pytest.fixture
def client():
    with TestClient(api_v2.app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_sample_inspection(client):
    response = client.get("/sample/inspect")

    assert response.status_code == 200

    result = response.json()

    assert result["profile"]["rows"] == 98
    assert result["statistics"]["numeric_columns"] == 5


@pytest.mark.parametrize(
    "extension",
    [".csv", ".xlsx", ".parquet"],
)
def test_supported_upload_formats(
    client,
    tmp_path,
    extension,
):
    df = pd.DataFrame(
        {
            "region": ["East", "West"],
            "revenue": [100, 200],
        }
    )

    path = tmp_path / f"sales{extension}"

    if extension == ".csv":
        df.to_csv(path, index=False)

    elif extension == ".xlsx":
        df.to_excel(path, index=False)

    else:
        df.to_parquet(path, index=False)

    response = client.post(
        "/datasets/inspect",
        files={
            "file": (
                path.name,
                path.read_bytes(),
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["profile"]["rows"] == 2
    assert result["statistics"]["numeric_columns"] == 1


def test_unsupported_file(client):
    response = client.post(
        "/datasets/inspect",
        files={
            "file": ("bad.txt", b"invalid data")
        },
    )

    assert response.status_code == 400


def test_empty_file(client):
    response = client.post(
        "/datasets/inspect",
        files={"file": ("empty.csv", b"")},
    )

    assert response.status_code == 400


def test_upload_size_limit(client, monkeypatch):
    monkeypatch.setattr(
        api_v2,
        "MAX_UPLOAD_BYTES",
        10,
    )

    response = client.post(
        "/datasets/inspect",
        files={
            "file": (
                "large.csv",
                b"region,revenue\nEast,100",
            )
        },
    )

    assert response.status_code == 413


def test_malformed_csv(client):
    response = client.post(
        "/datasets/inspect",
        files={
            "file": (
                "bad.csv",
                b'region,revenue\n"invalid',
            )
        },
    )

    assert response.status_code == 400