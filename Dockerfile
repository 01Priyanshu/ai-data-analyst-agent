FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --gid 10001 analyst \
    && useradd --uid 10001 \
        --gid 10001 \
        --create-home analyst

COPY requirements.txt requirements-linux.lock ./

RUN python -m pip install \
    --constraint requirements-linux.lock \
    --requirement requirements.txt \
    httpx \
    && python -m pip check

COPY --chown=analyst:analyst . .

RUN find /app -type f -name '*.py' -exec chmod 0644 {} +

USER analyst

FROM base AS test

USER root

RUN python -m pip install \
    --constraint requirements-linux.lock \
    --requirement requirements-dev.txt \
    && python -m pip check

USER analyst

CMD ["python", "-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"]

FROM base AS runtime

EXPOSE 8000

HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=20s \
    --retries=3 \
    CMD python -c "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8000/api/health', timeout=3).status == 200"

CMD ["python", "-m", "uvicorn", "web_app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--limit-concurrency", "16"]