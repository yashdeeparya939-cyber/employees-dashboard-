# Workforce Management Platform

AI-powered workforce management platform (Next.js + FastAPI + SQLite).

## Requirements

- Docker (recommended)
- Node.js 22+ and Python 3.12+ for local development

## Environment

Copy `.env.example` values into `.env` (or set env vars). Do not commit secrets.

- `OPENROUTER_API_KEY` - OpenRouter API key (backend only)

## Run with Docker

```bash
# macOS/Linux
./scripts/start.sh
./scripts/stop.sh

# Windows PowerShell
./scripts/start.ps1
./scripts/stop.ps1
```

App: `http://localhost:8000` (frontend at `/`, API at `/api/health`).

## Local development

Backend:

```bash
cd backend
python -m pip install -e .[dev]
python -m pytest
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run build
npm run dev
```

## Tests

```bash
cd backend && python -m pytest
cd frontend && npm run test && npm run build
cd frontend && npx playwright install chromium && npm run test:e2e
```

Playwright E2E starts its own backend on port 8010 using `backend/e2e.db`.
