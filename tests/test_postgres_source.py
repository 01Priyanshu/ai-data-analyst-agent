from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from postgres_source import PostgresSource


@pytest.fixture
def postgres_connection(monkeypatch):
    monkeypatch.setenv("ANALYST_PG_HOST", "127.0.0.1")
    monkeypatch.setenv("ANALYST_PG_PORT", "5433")
    monkeypatch.setenv("ANALYST_PG_DATABASE", "analyst_demo")
    monkeypatch.setenv("ANALYST_PG_USER", "analyst_reader")
    monkeypatch.setenv(
        "ANALYST_POSTGRES_PASSWORD",
        "mock-test-password",
    )

    connection = MagicMock()
    cursor = MagicMock()

    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor

    cursor.description = [
        SimpleNamespace(name="Region"),
        SimpleNamespace(name="Revenue"),
    ]

    cursor.fetchall.return_value = [
        ("North", 1000.0),
        ("South", 2000.0),
    ]

    with patch(
        "postgres_source.psycopg.connect",
        return_value=connection,
    ) as connect:
        yield connection, cursor, connect


def test_load_postgres_table(postgres_connection):
    _, _, connect = postgres_connection

    source = PostgresSource()
    df = source.load_table("public", "sales")

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (2, 2)
    assert list(df.columns) == ["Region", "Revenue"]
    assert df["Revenue"].sum() == 3000.0

    connect.assert_called_once()


def test_connection_is_read_only(postgres_connection):
    connection, _, _ = postgres_connection

    source = PostgresSource()
    source.load_table("public", "sales")

    assert connection.read_only is True


def test_empty_postgres_table(postgres_connection):
    _, cursor, _ = postgres_connection
    cursor.fetchall.return_value = []

    source = PostgresSource()
    df = source.load_table("public", "sales")

    assert df.empty
    assert list(df.columns) == ["Region", "Revenue"]


def test_reject_oversized_table(postgres_connection):
    _, cursor, _ = postgres_connection

    cursor.fetchall.return_value = [
        ("North", 100.0),
        ("South", 200.0),
        ("East", 300.0),
    ]

    source = PostgresSource()

    with pytest.raises(ValueError):
        source.load_table(
            "public",
            "sales",
            max_rows=2,
        )


def test_invalid_row_limit(postgres_connection):
    _, _, connect = postgres_connection

    source = PostgresSource()

    with pytest.raises(ValueError):
        source.load_table(
            "public",
            "sales",
            max_rows=0,
        )

    connect.assert_not_called()