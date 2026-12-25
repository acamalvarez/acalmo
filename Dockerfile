# --- Stage 1: Build React + Tailwind Frontend (with SSR prerendering) ---
FROM node:22-slim AS frontend-builder

WORKDIR /workspace/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

COPY backend/data /workspace/backend/data
COPY frontend/ ./
RUN npm run build


# --- Stage 2: Build FastAPI Python Environment ---
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS backend-builder

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev

COPY backend /app/backend


# --- Stage 3: Runtime Image ---
FROM python:3.13-slim-bookworm

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH="/app/backend"
ENV PATH="/app/.venv/bin:$PATH"

RUN groupadd --system --gid 999 nonroot \
 && useradd --system --gid 999 --uid 999 --shell /bin/bash --create-home nonroot

COPY --from=backend-builder --chown=nonroot:nonroot /app/.venv /app/.venv
COPY --from=backend-builder --chown=nonroot:nonroot /app/backend /app/backend
COPY --from=frontend-builder --chown=nonroot:nonroot /workspace/frontend/dist /app/frontend/dist

USER nonroot

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips=127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,169.254.0.0/16,fc00::/7,fe80::/10"]
