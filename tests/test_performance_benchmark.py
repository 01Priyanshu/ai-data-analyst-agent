import numpy as np
import pandas as pd
import pytest

from performance_benchmark import (
    WORKLOAD,
    benchmark_dataset,
)
from synthetic_data import generate_sales_data


def test_generated_dataset_shape():
    df = generate_sales_data(1000)

    assert df.shape == (1000, 10)


def test_reproducible_dataset():
    first = generate_sales_data(
        100,
        seed=42,
    )

    second = generate_sales_data(
        100,
        seed=42,
    )

    pd.testing.assert_frame_equal(
        first,
        second,
    )


def test_unique_transaction_ids():
    df = generate_sales_data(1000)

    assert df["Transaction_ID"].is_unique


def test_revenue_calculation():
    df = generate_sales_data(1000)

    expected = (
        df["Units_Sold"] * df["Unit_Price"]
    ).round(2)

    assert np.allclose(
        df["Revenue"],
        expected,
    )


def test_profit_calculation():
    df = generate_sales_data(1000)

    expected = (
        df["Revenue"] - df["Cost"]
    ).round(2)

    assert np.allclose(
        df["Profit"],
        expected,
    )


def test_no_missing_values():
    df = generate_sales_data(1000)

    assert not df.isna().any().any()


def test_invalid_dataset_size():
    with pytest.raises(ValueError):
        generate_sales_data(0)


def test_invalid_repeat_count():
    with pytest.raises(ValueError):
        benchmark_dataset(
            100,
            repeats=0,
        )


def test_benchmark_execution():
    result = benchmark_dataset(
        1000,
        repeats=2,
    )

    assert result["rows"] == 1000
    assert result["columns"] == 10
    assert result["ingestion_seconds"] >= 0
    assert result["ingestion_rows_per_second"] > 0
    assert len(result["queries"]) == len(WORKLOAD)

    for metrics in result["queries"].values():
        assert metrics["median_ms"] >= 0
        assert metrics["repeats"] == 2