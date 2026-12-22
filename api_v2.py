from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from fastapi import FastAPI, HTTPException, UploadFile

from data_quality import generate_quality_report
from data_sources import SUPPORTED_FORMATS, load_tabular_data
from statistical_analysis import generate_statistical_report

BASE_DIR = Path(__file__).resolve().parent

SAMPLE_DATASET = (
    BASE_DIR / "sample_data" / "sales_data.csv"
)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 100


app = FastAPI(
    title="AI Data Analyst Agent V2",
    description="Evidence-grounded analytics platform",
    version="2.0.0",
)


def inspect_dataset(file_path: Path) -> dict:
    """Generate dataset profiling and statistical analysis."""

    df = load_tabular_data(file_path)

    if len(df) > MAX_ROWS:
        raise ValueError(
            f"Dataset exceeds the {MAX_ROWS} row limit."
        )

    if len(df.columns) > MAX_COLUMNS:
        raise ValueError(
            f"Dataset exceeds the {MAX_COLUMNS} column limit."
        )

    return {
        "profile": generate_quality_report(df),
        "statistics": generate_statistical_report(df),
    }


@app.get("/")
def root():
    return {
        "name": "AI Data Analyst Agent",
        "version": "2.0.0",
        "documentation": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "version": "2.0.0",
    }


@app.get("/sample/inspect")
def inspect_sample():
    """Inspect the bundled demonstration dataset."""

    return inspect_dataset(SAMPLE_DATASET)


@app.post("/datasets/inspect")
def inspect_uploaded_dataset(file: UploadFile):
    """Inspect an uploaded dataset without retaining it."""

    filename = file.filename or ""

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported dataset format.",
        )

    content = file.file.read(MAX_UPLOAD_BYTES + 1)

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Dataset exceeds the 10 MB upload limit.",
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / f"dataset{extension}"

            path.write_bytes(content)

            return inspect_dataset(path)

    except (ValueError, OSError, BadZipFile) as error:
        raise HTTPException(
            status_code=400,
            detail="Unable to process the supplied dataset.",
        ) from error