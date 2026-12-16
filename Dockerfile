# syntax=docker/dockerfile:1
# =============================================================================
# BioLab Portal: application image (Bundle 4, task 4.1)
#
# Build:  docker build -t biolab-portal-app .
# Normally built and run through compose.yaml (service "app").
#
# Two image/runtime quality improvements (brief R6, measured in decision D3):
#   1. Multi-stage build on a slim base: dependencies are installed in a
#      throw-away "builder" stage; only the finished virtualenv and the app
#      code reach the final image (no pip cache, no build tooling).
#   2. Non-root execution: gunicorn runs as the unprivileged "biolab" user,
#      so a compromised app process cannot modify the image or run as root.
# Plus dependency-layer caching: requirements.txt is copied and installed
# BEFORE the source code, so editing app code doesn't reinstall packages.
# =============================================================================

ARG PYTHON_IMAGE=python:3.13-slim

# ---------------------------------------------------------------- stage 1: build
FROM ${PYTHON_IMAGE} AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

# Install the pinned dependencies into an isolated virtualenv we can copy whole.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install -r requirements.txt

# -------------------------------------------------------------- stage 2: runtime
FROM ${PYTHON_IMAGE} AS runtime

LABEL org.opencontainers.image.title="biolab-portal-app" \
      org.opencontainers.image.description="BioLab Portal web app (Flask + gunicorn)"

ENV PATH="/opt/venv/bin:$PATH" \
    # Log straight to stdout/stderr so `docker compose logs app` shows everything.
    PYTHONUNBUFFERED=1 \
    # Don't write .pyc files into the (read-only for this user) app directory.
    PYTHONDONTWRITEBYTECODE=1

# Unprivileged user with a fixed UID, no login shell and no home directory contents.
RUN groupadd --system --gid 10001 biolab \
 && useradd --system --uid 10001 --gid biolab --no-create-home --shell /usr/sbin/nologin biolab

COPY --from=builder /opt/venv /opt/venv

WORKDIR /srv/biolab
# Only what the app needs at runtime (see .dockerignore for what stays out).
# Files stay owned by root, so the biolab user can read but not change them.
COPY wsgi.py ./
COPY app ./app

USER biolab

EXPOSE 8000

# Docker-level health check (compose.yaml repeats it so it is visible there).
# slim has no curl, so use the Python standard library.
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"]

# Contract (docs/integration/contracts.md §3). No --preload: each worker must
# create its own database pool after the fork. --no-control-socket: gunicorn 27's
# admin socket is unused here and would need a writable home directory, which
# the read-only container filesystem (compose.yaml) deliberately doesn't give it.
# --timeout 90: the bonus AI assistant page waits for a multi-step agent run
# (the agent itself gives up after 75 s); every other page answers in milliseconds.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "90", "--access-logfile", "-", "--no-control-socket", "wsgi:app"]
