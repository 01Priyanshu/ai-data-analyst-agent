import numpy as np
import pandas as pd


def generate_sales_data(rows: int, seed: int = 42):
    """Generate reproducible synthetic sales transactions."""

    if rows < 1:
        raise ValueError("Rows must be greater than zero.")

    rng = np.random.default_rng(seed)

    regions = [
        "North",
        "South",
        "East",
        "West",
    ]

    products = [
        "Laptop",
        "Monitor",
        "Keyboard",
        "Mouse",
        "Headphones",
        "Tablet",
    ]

    segments = [
        "Consumer",
        "Corporate",
        "Small Business",
    ]

    units = rng.integers(
        1,
        101,
        size=rows,
    )

    unit_price = rng.uniform(
        20,
        1500,
        size=rows,
    ).round(2)

    revenue = (
        units * unit_price
    ).round(2)

    cost_ratio = rng.uniform(
        0.4,
        0.8,
        size=rows,
    )

    cost = (
        revenue * cost_ratio
    ).round(2)

    profit = (
        revenue - cost
    ).round(2)

    dates = (
        pd.Timestamp("2024-01-01")
        + pd.to_timedelta(
            rng.integers(0, 730, size=rows),
            unit="D",
        )
    )

    return pd.DataFrame({
        "Transaction_ID": np.arange(
            1,
            rows + 1,
        ),
        "Date": dates,
        "Region": rng.choice(
            regions,
            size=rows,
        ),
        "Product": rng.choice(
            products,
            size=rows,
        ),
        "Customer_Segment": rng.choice(
            segments,
            size=rows,
        ),
        "Units_Sold": units,
        "Unit_Price": unit_price,
        "Revenue": revenue,
        "Cost": cost,
        "Profit": profit,
    })