from unittest.mock import Mock

import pytest
from google.genai import errors

from gemini_provider import (
    GeminiProviderError,
    GeminiSQLProvider,
)


@pytest.fixture
def provider(monkeypatch):
    mock_client = Mock()

    monkeypatch.setattr(
        "gemini_provider.genai.Client",
        lambda **kwargs: mock_client,
    )

    instance = GeminiSQLProvider(
        api_key="test-key",
    )

    return instance, mock_client


def test_successful_sql_generation(provider):
    instance, client = provider

    client.models.generate_content.return_value.text = (
        '{"sql": "SELECT SUM(revenue) FROM data"}'
    )

    result = instance.generate_sql(
        "What is the total revenue?",
        {"revenue": "float64"},
    )

    assert result == "SELECT SUM(revenue) FROM data"


@pytest.mark.parametrize(
    "code, expected_message",
    [
        (503, "temporarily unavailable"),
        (429, "rate limit"),
        (401, "authentication"),
    ],
)
def test_api_error_handling(
    provider,
    code,
    expected_message,
):
    instance, client = provider

    client.models.generate_content.side_effect = errors.APIError(
        code,
        {
            "error": {
                "code": code,
                "message": "Simulated API failure",
            }
        },
    )

    with pytest.raises(
        GeminiProviderError,
        match=expected_message,
    ):
        instance.generate_sql(
            "Show revenue",
            {"revenue": "float64"},
        )


def test_invalid_json_response(provider):
    instance, client = provider

    client.models.generate_content.return_value.text = (
        "Invalid JSON"
    )

    with pytest.raises(
        GeminiProviderError,
        match="invalid JSON",
    ):
        instance.generate_sql(
            "Show revenue",
            {"revenue": "float64"},
        )


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(
        GeminiProviderError,
        match="not configured",
    ):
        GeminiSQLProvider()