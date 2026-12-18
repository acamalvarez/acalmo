# Acalmo

Personal portfolio and AI Digital Twin built with **FastAPI**, **React + TypeScript + Tailwind CSS**, and **Vertex AI (Google GenAI)** — deployed as a single Google Cloud Run container with zero database overhead.

## Architecture

- **Backend (`backend/`)**: FastAPI (Python 3.13+, `uv`) serving:
  - `GET /api/v1/portfolio` — typed portfolio content loaded & validated from `backend/data/*.yaml` at startup.
  - `POST /api/v1/contact` — database-free contact endpoint protected by honeypot, reCAPTCHA v3, and proxy-aware `slowapi` rate limiting, delivering via Resend with structured Cloud Logging audit backup.
  - `POST /api/v1/twin/chat` — streaming Vertex AI / Gemini Digital Twin grounded with live portfolio YAML data.
  - `GET /health`, `/robots.txt`, `/sitemap.xml`, and compiled SPA assets from `frontend/dist/`.
- **Frontend (`frontend/`)**: React 19 + Vite + TypeScript + Tailwind CSS v4 with dark/light mode, inline form validation, and an XSS-safe Markdown streaming chat widget.

## Editing Portfolio Content

All portfolio data lives in version-controlled YAML files under `backend/data/`:
- `backend/data/profile.yaml`
- `backend/data/projects.yaml`
- `backend/data/skills.yaml`
- `backend/data/qualifications.yaml`
- `backend/data/publications.yaml`

Static images and resume PDF live under `frontend/public/img/` and `frontend/public/pdf/`.

## Local Development

### Prerequisites
- Python 3.13+ & [uv](https://docs.astral.sh/uv/)
- Node.js 22+ & npm

### 1. Configure Environment
```bash
cp .env.example .env
```

### 2. Run Backend (Port 8000)
```bash
uv sync
uv run uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 3. Run Frontend (Port 5173)
```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` (Vite proxies `/api` requests to FastAPI on port `8000`).

## Testing & Quality Checks

### Backend
```bash
uv run pytest
uv run ruff check backend
uv run ruff format --check backend
uv run mypy backend
```

### Frontend
```bash
cd frontend
npm run typecheck
npm test
npm run build
```

## Deployment (Google Cloud Run)

`cloudbuild.yaml` builds a 3-stage Docker image (Node Vite build → `uv` Python deps → slim non-root runtime) and deploys a single Cloud Run service.

Required GCP prerequisites before cutover:
1. Ensure Secret Manager contains `resend-api-key`, `recaptcha-public-key`, `recaptcha-private-key`, and `twin-instructions-secret`.
2. Ensure service account `acalmo-web-sa@<PROJECT_ID>.iam.gserviceaccount.com` has **Secret Manager Secret Accessor** (`roles/secretmanager.secretAccessor`) and **Vertex AI User** (`roles/aiplatform.user`).
