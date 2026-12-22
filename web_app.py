from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from plotly.offline import get_plotlyjs

from api_v2 import app as analytics_api

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="AI Data Analyst Dashboard",
    version="2.0.0",
)

app.mount("/api", analytics_api)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(
        BASE_DIR / "dashboard.html",
        media_type="text/html",
    )


@app.get("/plotly.js", include_in_schema=False)
def plotly_library():
    return Response(
        content=get_plotlyjs(),
        media_type="application/javascript",
        headers={
            "Cache-Control": "public, max-age=86400"
        },
    )