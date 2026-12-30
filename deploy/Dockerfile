FROM python:3.12-slim AS base
RUN pip install --no-cache-dir uv==0.12.17
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY apps apps
COPY content content
# Read by the tool workers, which copy it into each sandbox.
COPY practice-apps/drive practice-apps/drive
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app/apps/core:/app/apps/web:/app/apps/runner

FROM base AS web
USER 65534:65534
CMD ["uvicorn", "--factory", "skillkraft_web.app:create_app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-server-header"]

FROM base AS runner
COPY --from=docker:29-cli /usr/local/bin/docker /usr/local/bin/docker
CMD ["python", "-m", "skillkraft_runner.worker"]
