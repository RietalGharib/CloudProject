# BioLab Portal in-app AI agent (bonus). Same pattern as the app image (decision D3):
# multi-stage build, slim base, non-root user, no secrets baked in.
FROM python:3.13-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

FROM python:3.13-slim
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd --gid 10003 agent && useradd --uid 10003 --gid agent --no-create-home --shell /usr/sbin/nologin agent
COPY --from=builder /opt/venv /opt/venv
WORKDIR /srv/agent
COPY agent.py server.py ./
USER agent
EXPOSE 8002
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8002/healthz', timeout=3).status == 200 else 1)"]
CMD ["python", "server.py"]
