import pytest

from data_loader import DataLoader


@pytest.fixture
def loader(tmp_path):
    csv_file = tmp_path / "test_sales.csv"

    csv_file.write_text(
        "Region,Revenue,Profit\n"
        "East,100,20\n"
        "West,200,40\n"
        "East,300,60\n",
        encoding="utf-8",
    )

    data_loader = DataLoader()
    data_loader.load_csv(str(csv_file))

    yield data_loader

    if data_loader.db_conn is not None:
        data_loader.db_conn.close()


def test_dataset_loading(loader):
    assert loader.df is not None
    assert len(loader.df) == 3


def test_data_profiling(loader):
    profile = loader.get_profile()

    assert profile["rows"] == 3
    assert profile["columns"] == 3
    assert profile["missing_values"] == 0
    assert profile["duplicate_rows"] == 0


def test_sql_total_revenue(loader):
    result = loader.run_sql(
        "SELECT SUM(Revenue) AS total FROM data"
    )

    assert result["success"] is True
    assert result["data"][0]["total"] == 600


def test_sql_group_by(loader):
    result = loader.run_sql(
        """
        SELECT Region, SUM(Revenue) AS total
        FROM data
        GROUP BY Region
        ORDER BY Region
        """
    )

    assert result["success"] is True
    assert result["data"] == [
        {"Region": "East", "total": 400},
        {"Region": "West", "total": 200},
    ]


def test_invalid_sql(loader):
    result = loader.run_sql(
        "SELECT nonexistent_column FROM data"
    )

    assert "error" in result


def test_missing_file():
    loader = DataLoader()
    result = loader.load_csv("nonexistent.csv")

    assert "error" in result