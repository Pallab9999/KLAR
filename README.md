<div align="center">

# 🔍 Klar

**Organizational Intelligence for European SMEs**

AI-powered process mining, bottleneck detection, and mirror reporting — GDPR & EU AI Act compliant by design.

[![CI](https://github.com/your-org/klar/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/klar/actions)
[![License: BUSL-1.1](https://img.shields.io/badge/License-BUSL--1.1-blue.svg)](LICENSE)

</div>

---

## What is Klar?

Klar ingests a company's operational data (Slack, Gmail, Jira, Google Drive) and conducts AI-driven voice interviews with employees. From these two signal streams it produces a continuously updated **Mirror Report** — a structured map of real workflows, bottlenecks, hidden dependencies, and estimated annual cost of friction.

### Key Features

| Feature | Description |
|---------|-------------|
| **Mirror Map** | Interactive React Flow canvas visualizing org processes |
| **Bottleneck Detection** | AI identifies friction points with cost estimates |
| **AI Interviews** | Claude-powered structured interviews (EU AI Act compliant) |
| **Mirror Reports** | Executive summaries with actionable recommendations |
| **GDPR Compliance** | PII pseudonymisation, data rights, audit logging |
| **Multi-source Ingestion** | Slack, Gmail, Jira, Google Drive via OAuth |

---

## Architecture

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Frontend   │    │   Backend    │    │  AI Pipeline  │
│  Next.js 16  │◄──►│   FastAPI    │◄──►│  Claude/GPT   │
│  React Flow  │    │  SQLAlchemy  │    │  pgvector RAG │
└──────────────┘    └──────┬───────┘    └──────────────┘
                           │
                    ┌──────┴───────┐
                    │  PostgreSQL  │    ┌──────────────┐
                    │  (pgvector)  │    │    Redis     │
                    └──────────────┘    │  Celery MQ   │
                                       └──────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 16, TypeScript, Tailwind CSS, React Flow |
| Backend | FastAPI, SQLAlchemy (async), Pydantic |
| AI | Anthropic Claude, OpenAI Embeddings, pgvector |
| Database | PostgreSQL 15 + pgvector |
| Queue | Celery + Redis |
| Auth | Stytch (magic link + SSO) |
| Infra | Docker Compose, Render |

---

## Quick Start

### Prerequisites

- Docker Desktop
- Node.js 20+
- Python 3.11+

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/klar.git
cd klar
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start Infrastructure

```bash
docker compose -f infra/docker-compose.yml up -d
```

### 3. Seed Database

```bash
cd backend
pip install -r requirements.txt
python -m app.cli.seed
```

### 4. Start Backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** → Dashboard

### 6. (Optional) Start Workers

```bash
celery -A app.workers.celery_app worker --loglevel=info
celery -A app.workers.celery_app beat --loglevel=info
```

---

## Frontend Pages

| Route | Description |
|-------|-------------|
| `/login` | Magic link + SSO authentication |
| `/dashboard` | KPIs, bottleneck cards, live signals |
| `/mirror-map` | Interactive process graph (React Flow) |
| `/interviews` | Interview list + scheduling |
| `/interviews/[id]` | Consent gate → AI session → completion |
| `/reports` | Mirror Report overview |
| `/reports/[id]` | Detailed analysis + cost breakdown |
| `/connect` | Integration OAuth management |
| `/compliance` | GDPR center + audit log |
| `/settings` | Organization, team, compliance config |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/api/v1/orgs/me` | Current organisation |
| `GET` | `/api/v1/orgs/me/stats` | Dashboard KPIs |
| `GET` | `/api/v1/reports/current` | Latest mirror report |
| `GET` | `/api/v1/reports/bottlenecks/` | Bottleneck list |
| `GET` | `/api/v1/reports/process-graph/` | Process nodes + edges |
| `GET` | `/api/v1/reports/signals/` | Signal feed |
| `GET` | `/api/v1/interviews/` | Interview list |
| `POST` | `/api/v1/interviews/` | Create interview |
| `GET` | `/api/v1/integrations/` | Integration list |
| `POST` | `/api/v1/compliance/export` | GDPR data export |
| `DELETE` | `/api/v1/compliance/erase` | Right to erasure |
| `WS` | `/ws/interview/{id}` | Real-time interview session |

---

## Compliance

### GDPR
- PII automatically pseudonymised at ingestion
- Data export (Art. 20) and erasure (Art. 17) endpoints
- Immutable audit trail for all consent and data actions
- 90-day data retention with automatic purge
- EU data residency (Frankfurt)

### EU AI Act (Annex III)
- Mandatory transparency notice before AI interviews
- No individual performance evaluation
- Decline hidden from employer
- Full Article 11 technical documentation at `docs/ai_act_technical_doc.md`
- Human oversight contact available

---

## Project Structure

```
klar/
├── backend/
│   ├── app/
│   │   ├── auth/          # Stytch middleware, RBAC
│   │   ├── cli/           # Database seeder
│   │   ├── config.py      # Pydantic settings
│   │   ├── db/            # SQLAlchemy models, session
│   │   ├── main.py        # FastAPI app factory
│   │   ├── modules/       # API routers (orgs, reports, etc.)
│   │   └── workers/       # Celery tasks
│   ├── alembic/           # Database migrations
│   └── tests/             # pytest test suite
├── ai_pipeline/
│   ├── embeddings.py      # OpenAI embeddings
│   ├── rag.py             # pgvector retrieval
│   ├── process_miner.py   # Claude process mining
│   ├── bottleneck_detector.py
│   ├── interview_agent.py # AI interview conductor
│   └── report_builder.py  # Mirror Report generation
├── frontend/
│   └── src/
│       ├── app/           # Next.js pages (App Router)
│       ├── components/    # Reusable UI components
│       └── lib/           # API client, utilities
├── infra/
│   ├── docker-compose.yml
│   ├── render.yaml        # Render deployment spec
│   └── supabase/schema.sql
├── docs/
│   └── ai_act_technical_doc.md
└── .github/workflows/ci.yml
```

---

## Testing

```bash
cd backend
pip install pytest pytest-asyncio pytest-cov
pytest tests/ -v
```

## Deployment

Deploy to Render (EU/Frankfurt):

```bash
# Uses infra/render.yaml
render deploy
```

Or via Docker:

```bash
docker compose -f infra/docker-compose.yml up --build
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `REDIS_URL` | ✅ | Redis connection string |
| `STYTCH_PROJECT_ID` | ✅ | Stytch auth project ID |
| `STYTCH_SECRET` | ✅ | Stytch secret key |
| `ANTHROPIC_API_KEY` | ✅ | Claude API key |
| `OPENAI_API_KEY` | ✅ | OpenAI API key (embeddings) |
| `ENCRYPTION_KEY` | ✅ | Fernet key for token encryption |
| `ELEVENLABS_API_KEY` | ⬜ | Voice synthesis (optional) |
| `ENVIRONMENT` | ⬜ | `development` / `production` |

---

## License

Business Source License 1.1 (BUSL-1.1)

---

<div align="center">
  <strong>Built with 🇪🇺 in Europe · GDPR & EU AI Act compliant by design</strong>
</div>
