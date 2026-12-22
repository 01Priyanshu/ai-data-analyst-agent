import pandas as pd

from data_quality import generate_quality_report


def test_clean_dataset():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "sales": [100, 200, 300],
        }
    )

    report = generate_quality_report(df)

    assert report["rows"] == 3
    assert report["missing_values"] == 0
    assert report["duplicate_rows"] == 0
    assert report["completeness_percentage"] == 100.0


def test_missing_values():
    df = pd.DataFrame(
        {
            "id": [1, 2],
            "sales": [100, None],
        }
    )

    report = generate_quality_report(df)

    assert report["missing_values"] == 1
    assert report["completeness_percentage"] == 75.0


def test_duplicate_detection():
    df = pd.DataFrame(
        {
            "id": [1, 1, 2],
            "sales": [100, 100, 200],
        }
    )

    report = generate_quality_report(df)

    assert report["duplicate_rows"] == 1


def test_constant_column():
    df = pd.DataFrame(
        {"status": ["Active", "Active", "Active"]}
    )

    report = generate_quality_report(df)

    assert report["column_details"][0]["is_constant"]