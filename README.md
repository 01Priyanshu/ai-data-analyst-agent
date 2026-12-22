# AI Data Analyst Agent V2

**An evidence-grounded AI analytics platform for transforming
structured business data into verified analytical insights.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![CI](https://github.com/01Priyanshu/ai-data-analyst-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/01Priyanshu/ai-data-analyst-agent/actions)

---

## Overview

AI Data Analyst Agent V2 is an end-to-end analytical application
combining natural-language SQL generation, deterministic data
processing, statistical analysis, and an interactive dashboard.

Unlike conventional LLM-based data assistants, the platform
generates SQL for review and executes validated queries against
the underlying dataset rather than asking an LLM to invent
numerical answers.

The project demonstrates applied AI engineering, database
systems, data quality management, performance benchmarking,
API development, and containerized software delivery.

## Performance Highlights

| Metric | Verified Result |
|---|---:|
| Automated tests | 146 passing |
| Largest benchmarked dataset | 1,000,000 synthetic records |
| Hardened ingestion throughput | 485,240 rows/sec |
| Million-row ingestion time | 2.061 seconds |
| Median analytical query latency | Below 13 ms |
| Query engine test coverage | 93% |
| PostgreSQL connector test coverage | 96% |
| Evaluation engine test coverage | 92% |

Results are from local synthetic-data benchmarks and automated
tests on Windows and Linux Docker environments.

## Dashboard

![AI Data Analyst Dashboard](docs/dashboard.png)

## Key Features

### Data Ingestion and Quality

- CSV, Excel, and Parquet ingestion.
- Read-only PostgreSQL connectivity through a CLI integration.
- Missing-value and duplicate-record detection.
- Dataset completeness metrics.
- Column-level profiling and schema inspection.

### AI-Powered Analytics

- Natural-language-to-SQL generation using Gemini.
- LangGraph-based query planning and bounded correction.
- SQL validation using SQLGlot.
- Explicit human approval before interactive query execution.
- Verified query evidence derived from actual DuckDB results.
- Structured handling of provider errors and rate limits.

### Statistical Analysis

- Descriptive statistics.
- Pearson correlation analysis.
- Interactive correlation heatmaps.
- Interquartile range-based outlier detection.
- Exportable JSON analytical reports.

### Database and API Engineering

- In-memory DuckDB analytical processing.
- FastAPI REST endpoints.
- Signed query proposals bound to dataset fingerprints.
- Database resource configuration and query interruption.
- Upload size and dataset shape validation.
- Request concurrency limits and request identifiers.
- Interactive OpenAPI documentation.

### Software Engineering and DevOps

- Pytest automated testing.
- Ruff code quality checks.
- Linux dependency version constraints.
- Multi-stage Docker builds.
- Non-root container execution.
- Docker Compose configuration.
- GitHub Actions continuous integration.
- Runtime health checks.

## System Architecture

```mermaid
flowchart TD
    U["User"] --> UI["Interactive Analytics Dashboard"]
    UI --> API["FastAPI Backend"]

    API --> ING["Dataset Ingestion"]
    ING --> DF["Pandas DataFrame"]

    DF --> DQ["Data Quality Engine"]
    DF --> ST["Statistical Analysis"]
    DF --> DB["DuckDB Analytics Engine"]

    DQ --> UI
    ST --> UI

    UI --> Q["Natural Language Question"]

    Q --> LG["LangGraph Planner"]
    DF --> SC["Dataset Schema"]
    SC --> LG

    LG --> G["Gemini SQL Provider"]
    G --> VAL["SQLGlot Validation"]

    VAL -->|Rejected| LG
    VAL -->|Validated| P["Signed Query Proposal"]

    P --> A["Human Approval"]
    A --> E["Verified SQL Execution"]
    DB --> E

    E --> R["Query Evidence and Results"]
    R --> UI

    PG["PostgreSQL"] --> CLI["Read-only CLI Connector"]
    CLI --> DF
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python, SQL, JavaScript |
| AI orchestration | Gemini, LangGraph |
| SQL validation | SQLGlot |
| Analytical processing | DuckDB, Pandas, NumPy |
| Database integration | PostgreSQL, Psycopg |
| Backend | FastAPI, Uvicorn |
| Visualization | Plotly |
| Data formats | CSV, Excel, Parquet |
| Testing | Pytest, pytest-cov |
| Code quality | Ruff |
| Containerization | Docker, Docker Compose |
| Continuous integration | GitHub Actions |

## Quick Start

### Option 1: Docker Compose

Clone the repository:

```bash
git clone https://github.com/01Priyanshu/ai-data-analyst-agent.git
cd ai-data-analyst-agent
```

Configure `GEMINI_API_KEY` in your environment if AI query
generation is required.

The data inspection and statistical analysis workflows do not
require an AI API key.

Start the application:

```bash
docker compose up -d --build
```

Open:

- Dashboard: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/api/docs
- Health endpoint: http://127.0.0.1:8000/api/health

Stop the application:

```bash
docker compose down
```

### Option 2: Local Python Development

Python 3.12 is recommended.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Start the application:

```bash
python -m uvicorn web_app:app --host 127.0.0.1 --port 8000
```

## Example Business Questions

- What is the total revenue?
- Which region generates the highest revenue?
- What are the top three products by profitability?
- How many units were sold across all products?
- What is the average revenue per sales record?
- How does revenue vary across customer segments?

The generated SQL is presented for approval before execution.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Application health |
| GET | `/api/sample/inspect` | Inspect demonstration dataset |
| POST | `/api/datasets/inspect` | Inspect uploaded dataset |
| POST | `/api/analysis/plan` | Generate validated SQL proposal |
| POST | `/api/analysis/execute` | Execute approved SQL proposal |

Interactive Swagger documentation is available at `/api/docs`.

## Scalability Benchmark

The platform was evaluated using reproducible synthetic
sales datasets with 10 columns.

| Records | Ingestion Time | Throughput |
|---:|---:|---:|
| 10,000 | 0.0221 s | 452,952 rows/s |
| 100,000 | 0.1482 s | 674,824 rows/s |
| 500,000 | 0.8473 s | 590,108 rows/s |
| 1,000,000 | 2.0281 s | 493,080 rows/s |

### Million-Row Query Performance

| Analytical Workload | Original Median | Hardened Median |
|---|---:|---:|
| Record count | 1.523 ms | 1.958 ms |
| Total revenue | 1.998 ms | 2.941 ms |
| Regional revenue | 8.432 ms | 11.201 ms |
| Filtered aggregation | 4.952 ms | 6.753 ms |
| Product ranking | 10.470 ms | 12.673 ms |

### Benchmark Methodology

- Reproducible synthetic sales data using seed 42.
- Five measured executions per query.
- Warm-up execution excluded from measurements.
- Median query latency recorded.
- Hardware: 12 logical CPU cores and approximately 23.35 GiB RAM.
- Windows 11, Python 3.12.10.
- Hardened engine configured with four DuckDB threads.

These benchmarks measure local analytical execution and
DataFrame ingestion, not concurrent web traffic or
million-row file uploads through the dashboard.

Run the benchmark:

```bash
python performance_benchmark.py --sizes 10000 100000 500000 1000000 --repeats 5
```

## AI Query Evaluation

The execution-based evaluation framework includes 20 business
questions across six analytical categories.

Generated SQL results are compared with results from
hand-authored reference queries.

| Evaluation Metric | Result |
|---|---:|
| Reference queries validated | 20/20 |
| Live Gemini queries attempted | 20 |
| Correct completed queries | 11 |
| Incorrect completed queries | 0 |
| Provider quota failures | 9 |
| Overall live execution accuracy | 55% |
| Accuracy among completed queries | 100% |

All nine failed live requests were attributed to Gemini
rate-limit or quota restrictions.

This is a preliminary evaluation on one sample dataset,
not a claim of general-purpose 100% AI accuracy.

Run the offline reference benchmark:

```bash
python run_benchmark.py --mode reference
```

Run the live benchmark:

```bash
python run_benchmark.py --mode live --limit 20 --approve-benchmark
```

Live evaluation requires a valid Gemini API key and
sufficient API quota.

## Testing and Continuous Integration

Run automated tests locally:

```bash
python -m pytest tests/ -q
```

Run tests inside Docker:

```bash
docker build --target test -t ai-data-analyst-agent:test .
docker run --rm ai-data-analyst-agent:test
```

The GitHub Actions pipeline checks:

1. Linux testing image build.
2. Dependency consistency.
3. Ruff linting for V2 modules.
4. Automated regression tests.
5. Runtime image build.
6. API health smoke test.

## Security and Current Limitations

The application implements layered SQL restrictions,
dataset-bound query signatures, request size limits,
resource settings, and restricted database functionality.

It is currently intended for local use and controlled
demonstrations.

- Dashboard uploads are limited to 10 MB, 50,000 rows,
  and 100 columns.
- PostgreSQL connectivity is currently a CLI feature.
- Gemini availability and quota can affect live AI requests.
- Query interruption is best-effort.
- Database memory settings do not cap all Python memory.
- Authentication, per-user quotas, comprehensive upload
  isolation, and token expiration would be required for
  unrestricted multi-user public deployment.

## Author

**Priyanshu Patra**

MS Data Science, Analytics & Engineering  
Arizona State University

- [GitHub](https://github.com/01Priyanshu)
- [LinkedIn](https://www.linkedin.com/in/priyanshu-patra-01gg/)
- [Portfolio](https://01priyanshu.github.io/Priyanshu-Patra/)

---

Built as a graduate-level applied AI and data engineering
portfolio project, emphasizing verified analytics,
reproducibility, software reliability, and measurable performance.