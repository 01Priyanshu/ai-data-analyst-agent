import json

import pandas as pd
import pytest

from statistical_analysis import generate_statistical_report


def test_descriptive_statistics():
    df = pd.DataFrame(
        {"revenue": [100, 200, 300, 400, 500]}
    )

    report = generate_statistical_report(df)
    stats = report["descriptive_statistics"]["revenue"]

    assert stats["mean"] == 300
    assert stats["median"] == 300
    assert stats["min"] == 100
    assert stats["max"] == 500


def test_missing_and_nonfinite_values():
    df = pd.DataFrame(
        {"sales": [100, 200, None, float("inf")]}
    )

    report = generate_statistical_report(df)
    stats = report["descriptive_statistics"]["sales"]

    assert stats["count"] == 2
    assert stats["missing_or_nonfinite"] == 2
    assert stats["mean"] == 150


def test_positive_correlation():
    df = pd.DataFrame(
        {
            "units": [1, 2, 3, 4, 5],
            "revenue": [10, 20, 30, 40, 50],
        }
    )

    report = generate_statistical_report(df)

    assert report["correlation_matrix"]["units"][
        "revenue"
    ] == pytest.approx(1.0)


def test_negative_correlation():
    df = pd.DataFrame(
        {
            "price": [1, 2, 3, 4, 5],
            "demand": [50, 40, 30, 20, 10],
        }
    )

    report = generate_statistical_report(df)
    pair = report["strong_correlations"][0]

    assert pair["correlation"] == pytest.approx(-1.0)
    assert pair["direction"] == "negative"


def test_iqr_anomaly_detection():
    df = pd.DataFrame(
        {"sales": [1, 2, 3, 4, 100]}
    )

    report = generate_statistical_report(df)
    result = report["anomalies"]["sales"]

    assert result["outlier_count"] == 1
    assert result["outlier_percentage"] == 20.0
    assert result["row_positions"] == [4]


def test_constant_column_correlation():
    df = pd.DataFrame(
        {
            "constant": [5, 5, 5, 5],
            "revenue": [100, 200, 300, 400],
        }
    )

    report = generate_statistical_report(df)

    assert report["correlation_matrix"]["constant"][
        "revenue"
    ] is None


def test_non_numeric_dataset():
    df = pd.DataFrame(
        {"region": ["East", "West", "North"]}
    )

    report = generate_statistical_report(df)

    assert report["numeric_columns"] == 0
    assert report["descriptive_statistics"] == {}
    assert report["anomalies"] == {}


def test_json_serialization():
    df = pd.DataFrame(
        {"revenue": [None, float("nan"), float("inf")]}
    )

    report = generate_statistical_report(df)

    serialized = json.dumps(
        report,
        allow_nan=False,
    )

    assert isinstance(serialized, str)