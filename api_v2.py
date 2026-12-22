import hashlib
import hmac
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated
from zipfile import BadZipFile

import duckdb
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from analyst_graph import plan_with_graph
from analyst_v2 import AnalystV2
from data_quality import generate_quality_report
from data_sources import SUPPORTED_FORMATS, load_tabular_data
from gemini_provider import GeminiProviderError, GeminiSQLProvider
from sql_guard import SQLValidationError
from statistical_analysis import generate_statistical_report

BASE_DIR = Path(__file__).resolve().parent

SAMPLE_DATASET = (
    BASE_DIR / "sample_data" / "sales_data.csv"
)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 100

PLAN_SECRET = secrets.token_bytes(32)


app = FastAPI(
    title="AI Data Analyst Agent V2",
    description="Evidence-grounded analytics platform",
    version="2.0.0",
)


def create_plan_token(sql: str, fingerprint: str) -> str:
    """Bind a query proposal to its dataset."""

    payload = f"{fingerprint}\n{sql}".encode()

    return hmac.new(
        PLAN_SECRET,
        payload,
        hashlib.sha256,
    ).hexdigest()


def load_checked_dataset(file_path: Path):
    """Load a dataset and enforce application limits."""

    df = load_tabular_data(file_path)

    if len(df) > MAX_ROWS:
        raise ValueError(
            f"Dataset exceeds the {MAX_ROWS} row limit."
        )

    if len(df.columns) > MAX_COLUMNS:
        raise ValueError(
            f"Dataset exceeds the {MAX_COLUMNS} column limit."
        )

    return df


def inspect_dataset(file_path: Path) -> dict:
    """Generate dataset profiling and statistical analysis."""

    df = load_checked_dataset(file_path)

    return {
        "profile": generate_quality_report(df),
        "statistics": generate_statistical_report(df),
    }


def read_uploaded_file(file: UploadFile):
    """Validate uploaded file size and extension."""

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

    return content, extension


def get_analysis_dataset(file: UploadFile | None):
    """Load an uploaded or sample dataset for analysis."""

    try:
        if file is None:
            content = SAMPLE_DATASET.read_bytes()
            extension = SAMPLE_DATASET.suffix

        else:
            content, extension = read_uploaded_file(file)

        fingerprint = hashlib.sha256(
            content + b"\n" + extension.encode("utf-8")
        ).hexdigest()

        with TemporaryDirectory() as directory:
            path = Path(directory) / f"dataset{extension}"

            path.write_bytes(content)

            df = load_checked_dataset(path)

        return df, fingerprint

    except (ValueError, OSError, BadZipFile) as error:
        raise HTTPException(
            status_code=400,
            detail="Unable to process the supplied dataset.",
        ) from error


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

    df, _ = get_analysis_dataset(file)

    return {
        "profile": generate_quality_report(df),
        "statistics": generate_statistical_report(df),
    }


@app.post("/analysis/plan")
def plan_analysis(
    question: Annotated[
        str, Form(min_length=1, max_length=2000)
    ],
    file: Annotated[UploadFile | None, File()] = None,
):
    """Generate SQL without executing the proposed query."""

    df, fingerprint = get_analysis_dataset(file)

    analyst = None

    try:
        provider = GeminiSQLProvider()

        analyst = AnalystV2(
            sql_generator=provider.generate_sql
        )

        analyst.load_dataframe(df)

        result = plan_with_graph(
            analyst,
            question,
            max_attempts=3,
        )

        if result["status"] != "approved_for_review":
            raise HTTPException(
                status_code=422,
                detail="Unable to generate a valid SQL query.",
            )

        sql = result["validated_sql"]

        return {
            "status": "pending_approval",
            "question": question,
            "sql_query": sql,
            "attempts": result["attempts"],
            "dataset_fingerprint": fingerprint,
            "plan_token": create_plan_token(
                sql,
                fingerprint,
            ),
        }

    except GeminiProviderError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    finally:
        if analyst is not None:
            analyst.close()


@app.post("/analysis/execute")
def execute_analysis(
    sql: Annotated[
        str, Form(min_length=1, max_length=8000)
    ],
    plan_token: Annotated[
        str, Form(min_length=64, max_length=64)
    ],
    approved: Annotated[bool, Form()],
    file: Annotated[UploadFile | None, File()] = None,
):
    """Execute an explicitly approved query proposal."""

    if not approved:
        raise HTTPException(
            status_code=400,
            detail="Explicit query approval is required.",
        )

    df, fingerprint = get_analysis_dataset(file)

    expected_token = create_plan_token(
        sql,
        fingerprint,
    )

    if not hmac.compare_digest(
        plan_token,
        expected_token,
    ):
        raise HTTPException(
            status_code=400,
            detail="The query or dataset does not match the plan.",
        )

    analyst = AnalystV2(
        sql_generator=lambda question, schema: ""
    )

    try:
        analyst.load_dataframe(df)

        return analyst.execute(sql)

    except (SQLValidationError, duckdb.Error) as error:
        raise HTTPException(
            status_code=422,
            detail="Unable to execute the proposed query.",
        ) from error

    finally:
        analyst.close()