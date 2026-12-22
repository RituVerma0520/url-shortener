FROM python:3.13.18-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

FROM python:3.13.18-slim-bookworm
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY shared/ shared/
COPY services/ services/
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
CMD ["python", "-m", "services.gateway"]
