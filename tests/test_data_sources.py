import pandas as pd
import pytest

from data_sources import load_tabular_data


@pytest.fixture
def sample_df():
    return pd.DataFrame(
        {
            "region": ["East", "West", "North"],
            "revenue": [100, 200, 300],
        }
    )


@pytest.mark.parametrize(
    "extension",
    [".csv", ".xlsx", ".parquet"],
)
def test_supported_formats(tmp_path, sample_df, extension):
    path = tmp_path / f"sales{extension}"

    if extension == ".csv":
        sample_df.to_csv(path, index=False)

    elif extension == ".xlsx":
        sample_df.to_excel(path, index=False)

    else:
        sample_df.to_parquet(path, index=False)

    result = load_tabular_data(path)

    pd.testing.assert_frame_equal(result, sample_df)


def test_unsupported_format(tmp_path):
    path = tmp_path / "invalid.txt"
    path.write_text("Invalid dataset")

    with pytest.raises(ValueError, match="Unsupported"):
        load_tabular_data(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_tabular_data(tmp_path / "missing.csv")


def test_empty_dataset(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("region,revenue\n")

    with pytest.raises(ValueError, match="no records"):
        load_tabular_data(path)