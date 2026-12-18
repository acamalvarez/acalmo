# Gemini CLI Project Instructions: acalmo

This document provides project-specific mandates for AI coding assistants working on **acalmo**.

## Project Overview
**Acalmo** is a personal portfolio and AI Digital Twin monorepo built with **FastAPI** (backend) and **React + Vite + TypeScript + Tailwind CSS** (frontend), deployed as a single Google Cloud Run container with zero database overhead.

## Tech Stack & Environment
- **Backend:** FastAPI, Python 3.13+, Pydantic v2, `pydantic-settings`, `httpx`, `slowapi`, `google-genai` (Vertex AI), `pyyaml`
- **Package Manager (Python):** `uv` (always prefix Python commands with `uv run`, e.g., `uv run pytest`, `uv run mypy backend`)
- **Frontend:** React 19, TypeScript (strict), Vite, Tailwind CSS v4, `lucide-react`, `react-markdown`, Vitest
- **Content Storage:** Version-controlled YAML files in `backend/data/` (no database)
- **Email Delivery:** Resend HTTP API (`POST /api/v1/contact`) + structured JSON Cloud Logging backup
- **Deployment:** 3-stage `Dockerfile` + `cloudbuild.yaml` → single Google Cloud Run service

## Project Structure & Conventions
- `backend/app/schemas/` — Pydantic v2 request/response models
- `backend/app/services/` — Business logic (YAML content loader, Resend email, reCAPTCHA v3, Vertex AI Digital Twin)
- `backend/app/routers/` — FastAPI routers (`/api/v1/portfolio`, `/api/v1/contact`, `/api/v1/twin/chat`, SEO/health)
- `backend/app/core/` — Structured logging and `X-Forwarded-For`-aware rate limiting
- `backend/data/` — YAML portfolio content validated at startup
- `backend/tests/` — `pytest` unit & API integration tests
- `frontend/src/` — React TypeScript components, hooks, types, and Vitest tests

## Code Style & Quality Gates
- **Strict Type Hints:** All Python functions must pass `uv run mypy backend` (`strict = true`). All frontend code must pass `npm run typecheck`.
- **Formatting & Linting:** `uv run ruff check backend` and `uv run ruff format --check backend`.
- **Testing Mandate:** Every logic change, bug fix, or new feature must include corresponding `pytest` or Vitest tests.
- **Security:** Never commit `.env` or expose secrets. Never render untrusted strings with `dangerouslySetInnerHTML` / `innerHTML`.

## Common Commands
- **Backend tests:** `uv run pytest`
- **Backend dev server:** `uv run uvicorn app.main:app --app-dir backend --reload --port 8000`
- **Frontend tests:** `npm test --prefix frontend`
- **Frontend typecheck & build:** `npm run build --prefix frontend`
