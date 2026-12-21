from pathlib import Path

import pandas as pd


SUPPORTED_FORMATS = {".csv", ".xlsx", ".parquet"}


def load_tabular_data(file_path: str | Path) -> pd.DataFrame:
    """Load a supported tabular data file."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path.name}")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    if extension == ".csv":
        df = pd.read_csv(path)

    elif extension == ".xlsx":
        df = pd.read_excel(path, engine="openpyxl")

    else:
        df = pd.read_parquet(path)

    if df.empty:
        raise ValueError("Dataset contains no records.")

    return df