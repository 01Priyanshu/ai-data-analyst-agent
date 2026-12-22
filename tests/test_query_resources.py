from unittest.mock import patch

import duckdb
import pandas as pd
import pytest

from query_engine import QueryEngine


@pytest.fixture
def engine():
    query_engine = QueryEngine()

    query_engine.load_dataframe(
        pd.DataFrame({
            "Region": ["North", "South"],
            "Revenue": [100.0, 200.0],
        })
    )

    yield query_engine

    query_engine.close()


def test_external_access_disabled(engine):
    result = engine.query(
        """
        SELECT current_setting(
            'enable_external_access'
        ) AS enabled
        """
    )

    assert not bool(result.iloc[0]["enabled"])


def test_thread_limit(engine):
    result = engine.query(
        """
        SELECT current_setting(
            'threads'
        ) AS thread_count
        """
    )

    assert result.iloc[0]["thread_count"] == 4


def test_configuration_locked(engine):
    with pytest.raises(duckdb.Error):
        engine.query("SET threads = 8")


def test_extension_autoload_disabled(engine):
    result = engine.query(
        """
        SELECT current_setting(
            'autoload_known_extensions'
        ) AS enabled
        """
    )

    assert not bool(result.iloc[0]["enabled"])


def test_extension_autoinstall_disabled(engine):
    result = engine.query(
        """
        SELECT current_setting(
            'autoinstall_known_extensions'
        ) AS enabled
        """
    )

    assert not bool(result.iloc[0]["enabled"])


def test_database_blocks_external_file(
    engine,
    tmp_path,
):
    file_path = tmp_path / "test.csv"

    file_path.write_text(
        "value\n100\n",
        encoding="utf-8",
    )

    safe_path = file_path.as_posix().replace(
        "'",
        "''",
    )

    with pytest.raises(duckdb.Error):
        engine.query(
            f"SELECT * FROM read_csv_auto('{safe_path}')"
        )


def test_read_only_query_still_works(engine):
    result = engine.query_read_only(
        """
        SELECT SUM(Revenue) AS total
        FROM data
        """
    )

    assert result.iloc[0]["total"] == 300.0


def test_query_timer_lifecycle(engine):
    with patch("query_engine.Timer") as timer:
        result = engine.query_read_only(
            "SELECT COUNT(*) FROM data"
        )

        assert result.iloc[0, 0] == 2

        instance = timer.return_value

        instance.start.assert_called_once()
        instance.cancel.assert_called_once()
        instance.join.assert_called_once()


def test_invalid_threads():
    with pytest.raises(ValueError):
        QueryEngine(threads=0)


def test_invalid_timeout():
    with pytest.raises(ValueError):
        QueryEngine(query_timeout_seconds=0)


def test_infinite_timeout():
    with pytest.raises(ValueError):
        QueryEngine(
            query_timeout_seconds=float("inf")
        )