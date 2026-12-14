# syntax=docker/dockerfile:1
# =============================================================================
# Smart College Timetable Generator - multi-stage container build
#
#   base     -> Python runtime + pinned app dependencies (shared layer cache)
#   test     -> base + pytest + full source incl. tests/  (used by Jenkins CI)
#   runtime  -> base + application code only, non-root, versioned (default)
#
#   docker build --target test -t timetable-generator:test .
#   docker build --build-arg APP_VERSION=1.0.7 -t timetable-generator:1.0.7 .
# =============================================================================

# ---------- Stage 1: base ----------------------------------------------------
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# ---------- Stage 2: test ----------------------------------------------------
FROM base AS test
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt
COPY . .
RUN mkdir -p /app/reports
# JUnit XML is written to /app/reports so Jenkins can publish the results.
CMD ["python", "-m", "pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/app/reports/junit.xml"]

# ---------- Stage 3: runtime (default target) ---------------------------------
FROM base AS runtime

ARG APP_VERSION=dev
ARG BUILD_DATE=unknown
ARG BUILD_REF=local

LABEL org.opencontainers.image.title="Smart College Timetable Generator" \
      org.opencontainers.image.description="CSP + Bayesian Belief Network college timetable generator (Streamlit)" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.revision="${BUILD_REF}" \
      org.opencontainers.image.licenses="MIT"

ENV APP_VERSION=${APP_VERSION} \
    BUILD_REF=${BUILD_REF}

RUN useradd --create-home --uid 10001 appuser

# Application code only - tests, CI files and docs stay out of the runtime image.
COPY --chown=appuser:appuser *.py ./
COPY --chown=appuser:appuser data ./data
COPY --chown=appuser:appuser .streamlit ./.streamlit

USER appuser
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4).status == 200 else 1)"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
