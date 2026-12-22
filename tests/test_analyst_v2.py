import pytest

from analyst_v2 import AnalystV2
from sql_guard import SQLValidationError


@pytest.fixture
def dataset(tmp_path):
    path = tmp_path / "sales.csv"

    path.write_text(
        "region,revenue\n"
        "East,100\n"
        "West,200\n"
        "East,300\n",
        encoding="utf-8",
    )

    return path


@pytest.fixture
def analyst(dataset):
    def fake_sql_generator(question, schema):
        return "SELECT SUM(revenue) AS total FROM data"

    instance = AnalystV2(fake_sql_generator)
    instance.load_dataset(dataset)

    yield instance

    instance.close()


def test_dataset_profile(analyst):
    assert analyst.profile["rows"] == 3
    assert analyst.profile["columns"] == 2


def test_schema_generation(analyst):
    assert "region" in analyst.schema
    assert "revenue" in analyst.schema


def test_verified_answer(analyst):
    sql = analyst.plan("What is the total revenue?")
    result = analyst.execute(sql)

    assert result["data"][0]["total"] == 600
    assert result["answer"] == "total: 600.0" or (
        result["answer"] == "total: 600"
    )


def test_empty_question(analyst):
    with pytest.raises(ValueError, match="empty"):
        analyst.plan("")


def test_reject_unsafe_generated_sql(dataset):
    instance = AnalystV2(
        lambda question, schema: "DROP TABLE data"
    )

    try:
        instance.load_dataset(dataset)

        with pytest.raises(SQLValidationError):
            instance.plan("Delete the dataset")

    finally:
        instance.close()


def test_query_without_dataset():
    instance = AnalystV2(
        lambda question, schema: "SELECT * FROM data"
    )

    try:
        with pytest.raises(ValueError, match="Load a dataset"):
            instance.plan("Show data")

    finally:
        instance.close()