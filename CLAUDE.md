# KLAR — Build Prompt (CLAUDE.md)
> Organizational intelligence platform for European SMEs.
> Drop this file in your project root. Claude Code will follow it end-to-end.

---

## 0. What you are building

Klar ingests a company's operational data (emails, Slack, Jira, Google Drive, meetings) and
conducts AI-driven voice interviews with employees. From these two signal streams it produces
a continuously updated **Mirror Report** — a structured map of real workflows, bottlenecks,
hidden dependencies, and estimated annual cost of friction. The product is EU-native: GDPR
and EU AI Act (Annex III) compliant by design, not bolt-on.

The deliverable is a full-stack SaaS application:
- Backend API (FastAPI)
- Async job system (Celery + Redis)
- AI pipeline (LLM + embeddings + RAG + process mining)
- Voice interview agent (WebRTC + TTS/STT)
- React/TypeScript frontend (dashboard, interview runner, mirror map)
- Postgres database via Supabase
- Auth via Stytch (magic link + SSO)
- Infrastructure: Docker Compose for local, Render (API) + Vercel (frontend) for prod

---

## 1. Repository layout

```
klar/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app factory
│   │   ├── config.py                # Settings via pydantic-settings
│   │   ├── db/
│   │   │   ├── session.py           # SQLAlchemy async engine
│   │   │   └── migrations/          # Alembic
│   │   ├── auth/
│   │   │   ├── stytch_client.py
│   │   │   └── middleware.py        # JWT validation middleware
│   │   ├── modules/
│   │   │   ├── organisations/       # Tenant management
│   │   │   ├── integrations/        # Connector adapters (Slack, Gmail, Jira, GDrive)
│   │   │   ├── ingestion/           # ETL pipeline workers
│   │   │   ├── interviews/          # Interview session management
│   │   │   ├── ai_engine/           # LLM, embeddings, RAG, process mining
│   │   │   ├── reports/             # Mirror Report generation & storage
│   │   │   └── compliance/          # GDPR consent, audit log, data deletion
│   │   └── workers/
│   │       ├── celery_app.py
│   │       └── tasks/               # Async tasks per module
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                     # Next.js App Router
│   │   ├── components/
│   │   │   ├── ui/                  # shadcn/ui base components
│   │   │   ├── dashboard/           # Home, bottleneck list, live signals feed
│   │   │   ├── mirror-map/          # Process flow canvas (React Flow)
│   │   │   ├── interviews/          # Interview scheduler + voice runner
│   │   │   └── reports/             # Mirror Report viewer
│   │   ├── lib/
│   │   │   ├── api.ts               # Typed API client (openapi-fetch)
│   │   │   ├── auth.ts              # Stytch React SDK wrapper
│   │   │   └── websocket.ts         # Live signals WS client
│   │   └── types/                   # Shared TypeScript types
│   ├── public/
│   ├── Dockerfile
│   └── package.json
├── infra/
│   ├── docker-compose.yml           # Local: api + worker + redis + postgres
│   ├── render.yaml                  # Render deployment spec
│   └── supabase/
│       └── schema.sql               # Initial schema (also run as migration)
├── ai_pipeline/                     # Standalone Python package, imported by backend
│   ├── embeddings.py
│   ├── rag.py
│   ├── process_miner.py
│   ├── bottleneck_detector.py
│   ├── interview_agent.py
│   └── report_builder.py
└── CLAUDE.md                        # ← this file
```

---

## 2. Tech stack — do not deviate without a comment

| Layer | Choice | Reason |
|---|---|---|
| API | FastAPI 0.111+ | Async-first, OpenAPI auto-docs, team familiarity |
| ORM | SQLAlchemy 2.0 async + Alembic | Type-safe, migration support |
| DB | Supabase (Postgres 15) | Row-level security, realtime, EU region (Frankfurt) |
| Auth | Stytch | Magic link + SSO, GDPR-ready data residency |
| Queue | Celery 5 + Redis 7 | Long-running ingestion and AI jobs |
| LLM | Anthropic Claude API (claude-sonnet-4-20250514) | Structured output, long context for reports |
| Embeddings | `text-embedding-3-small` via OpenAI (or NVIDIA NIM if available) | 1536-dim, cost-efficient |
| Vector store | pgvector extension on Supabase | Single DB, no extra infra |
| Voice STT | OpenAI Whisper API | Best accuracy, multilingual (Italian + English) |
| Voice TTS | ElevenLabs API (or OpenAI TTS) | Natural prosody for interview agent |
| Frontend | Next.js 14 App Router + TypeScript | SSR, route-level auth, RSC |
| UI | shadcn/ui + Tailwind CSS | Accessible, composable |
| Flow canvas | React Flow | Org process map nodes/edges |
| Realtime | Supabase Realtime (Postgres changes) | Live signal feed on dashboard |
| Infra | Render (API + workers) + Vercel (frontend) | EU region support |

---

## 3. Database schema — build this first

Run in Supabase SQL editor or as Alembic migration `0001_initial.py`.

```sql
-- Enable extensions
create extension if not exists "uuid-ossp";
create extension if not exists "vector";
create extension if not exists "pgcrypto";

-- ── Organisations (tenants) ─────────────────────────────────────────────────
create table organisations (
  id            uuid primary key default uuid_generate_v4(),
  name          text not null,
  slug          text unique not null,
  plan          text not null default 'diagnostic', -- diagnostic | clarity | scale
  employee_count int,
  gdpr_dpa_signed_at timestamptz,
  ai_act_consent_recorded_at timestamptz,
  data_region   text not null default 'eu-west',
  created_at    timestamptz default now(),
  updated_at    timestamptz default now()
);

-- ── Users ───────────────────────────────────────────────────────────────────
create table users (
  id            uuid primary key default uuid_generate_v4(),
  stytch_user_id text unique not null,
  org_id        uuid references organisations(id) on delete cascade,
  email         text not null,
  role          text not null default 'member', -- owner | admin | analyst | interviewee
  full_name     text,
  gdpr_consent_at timestamptz,
  interview_consent_at timestamptz,       -- EU AI Act Annex III explicit consent
  created_at    timestamptz default now()
);

-- ── Integrations (connected data sources) ──────────────────────────────────
create table integrations (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  provider      text not null,  -- slack | gmail | jira | gdrive | teams | erp_generic
  status        text not null default 'pending', -- pending | active | error | revoked
  oauth_token   bytea,          -- encrypted at rest (pgcrypto)
  scopes        text[],
  last_synced_at timestamptz,
  metadata      jsonb,
  created_at    timestamptz default now()
);

-- ── Raw signals (ingested events before processing) ────────────────────────
create table signals (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  source        text not null,  -- slack | gmail | jira | gdrive | interview
  signal_type   text not null,  -- message | document | ticket | meeting | interview_turn
  external_id   text,           -- original id in source system
  actor_email   text,           -- pseudonymised after processing
  content_hash  text,           -- sha256 of original content
  content_text  text,           -- PII-stripped text
  metadata      jsonb,
  occurred_at   timestamptz,
  ingested_at   timestamptz default now(),
  embedding     vector(1536),   -- filled async by embedding worker
  is_pii_stripped boolean default false
);

create index signals_org_idx on signals(org_id, occurred_at desc);
create index signals_embedding_idx on signals using ivfflat (embedding vector_cosine_ops);

-- ── Interviews ──────────────────────────────────────────────────────────────
create table interview_sessions (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  interviewee_id uuid references users(id),
  status        text not null default 'scheduled', -- scheduled | in_progress | completed | declined
  scheduled_at  timestamptz,
  started_at    timestamptz,
  completed_at  timestamptz,
  duration_sec  int,
  focus_areas   text[],         -- pre-loaded from org bottleneck hypotheses
  transcript    jsonb,          -- [{role, text, timestamp}]
  ai_summary    text,
  process_mentions jsonb,       -- extracted process nodes
  blocker_mentions jsonb,       -- extracted blocker signals
  consent_version text,         -- version of consent text shown
  recording_deleted_at timestamptz  -- GDPR deletion record
);

-- ── Process nodes (the Mirror Map graph) ────────────────────────────────────
create table process_nodes (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  name          text not null,
  department    text,
  node_type     text not null default 'process', -- process | handoff | decision | system
  description   text,
  owner_role    text,
  avg_delay_days numeric,
  annual_cost_eur numeric,
  confidence    numeric,        -- 0–1 from signal density
  x_pos         numeric,        -- canvas position
  y_pos         numeric,
  created_at    timestamptz default now(),
  updated_at    timestamptz default now()
);

-- ── Process edges (handoffs between nodes) ──────────────────────────────────
create table process_edges (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  source_id     uuid references process_nodes(id) on delete cascade,
  target_id     uuid references process_nodes(id) on delete cascade,
  label         text,
  avg_delay_days numeric,
  friction_score numeric,       -- 0–1 composite
  evidence_count int default 0
);

-- ── Bottlenecks ──────────────────────────────────────────────────────────────
create table bottlenecks (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  node_id       uuid references process_nodes(id),
  edge_id       uuid references process_edges(id),
  severity      text not null,  -- critical | high | medium | low
  title         text not null,
  description   text,
  department    text,
  owner_role    text,
  avg_delay_days numeric,
  annual_cost_eur numeric,
  action_confidence numeric,    -- 0–1
  suggested_actions jsonb,
  evidence_signal_ids uuid[],
  status        text default 'open', -- open | in_progress | resolved
  created_at    timestamptz default now(),
  updated_at    timestamptz default now()
);

-- ── Mirror Reports (point-in-time snapshots) ─────────────────────────────────
create table mirror_reports (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id) on delete cascade,
  version       int not null,
  generated_at  timestamptz default now(),
  total_bottlenecks int,
  total_annual_cost_eur numeric,
  avg_confidence numeric,
  interviews_completed int,
  signals_processed int,
  report_json   jsonb,          -- full structured report
  executive_summary text,
  is_current    boolean default true
);

-- Only one current report per org
create unique index mirror_reports_current_idx on mirror_reports(org_id) where is_current = true;

-- ── GDPR audit log ──────────────────────────────────────────────────────────
create table gdpr_audit_log (
  id            uuid primary key default uuid_generate_v4(),
  org_id        uuid references organisations(id),
  user_id       uuid references users(id),
  action        text not null,  -- consent_given | data_export | data_deletion | interview_declined
  details       jsonb,
  performed_at  timestamptz default now(),
  performed_by  uuid           -- admin user or system
);

-- ── Row-level security (Supabase) ────────────────────────────────────────────
alter table organisations    enable row level security;
alter table users            enable row level security;
alter table integrations     enable row level security;
alter table signals          enable row level security;
alter table interview_sessions enable row level security;
alter table process_nodes    enable row level security;
alter table process_edges    enable row level security;
alter table bottlenecks      enable row level security;
alter table mirror_reports   enable row level security;
alter table gdpr_audit_log   enable row level security;

-- Policy pattern (repeat for each table, replacing 'signals' with table name):
-- Users can only see rows belonging to their org
create policy "org_isolation" on signals
  using (org_id = (select org_id from users where stytch_user_id = auth.uid()));
```

---

## 4. Backend — build in this order

### 4.1 FastAPI app factory (`backend/app/main.py`)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.auth.middleware import StytchAuthMiddleware
from app.modules.organisations.router import router as orgs_router
from app.modules.integrations.router import router as integrations_router
from app.modules.interviews.router import router as interviews_router
from app.modules.reports.router import router as reports_router
from app.modules.compliance.router import router as compliance_router
from app.config import settings

def create_app() -> FastAPI:
    app = FastAPI(
        title="Klar API",
        version="0.1.0",
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    )
    app.add_middleware(CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS, allow_credentials=True,
        allow_methods=["*"], allow_headers=["*"])
    app.add_middleware(StytchAuthMiddleware, exclude_paths=["/health", "/webhooks"])
    app.include_router(orgs_router,        prefix="/api/v1/orgs")
    app.include_router(integrations_router, prefix="/api/v1/integrations")
    app.include_router(interviews_router,   prefix="/api/v1/interviews")
    app.include_router(reports_router,      prefix="/api/v1/reports")
    app.include_router(compliance_router,   prefix="/api/v1/compliance")
    return app

app = create_app()
```

### 4.2 Config (`backend/app/config.py`)

Use `pydantic-settings` reading from `.env`:

```
ENVIRONMENT=development
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://localhost:6379/0
STYTCH_PROJECT_ID=...
STYTCH_SECRET=...
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
ELEVENLABS_API_KEY=...
SUPABASE_URL=...
SUPABASE_SERVICE_KEY=...
CORS_ORIGINS=["http://localhost:3000"]
ENCRYPTION_KEY=...   # Fernet key for oauth token encryption
```

### 4.3 Auth middleware

- Validate Stytch session token from `Authorization: Bearer <token>` header
- Resolve `stytch_user_id` → `users` row → inject `CurrentUser` dependency
- Attach `org_id` to every request context
- Reject requests without `interview_consent_at` on interview endpoints (EU AI Act)

### 4.4 Module: Integrations

Build OAuth connectors for each provider. Each connector must implement:

```python
class BaseConnector(ABC):
    provider: str

    async def get_auth_url(self, org_id: str) -> str: ...
    async def exchange_code(self, org_id: str, code: str) -> OAuthToken: ...
    async def sync(self, org_id: str, since: datetime) -> list[RawSignal]: ...
    async def revoke(self, org_id: str) -> None: ...
```

Implement connectors for:
- **Slack**: Messages + threads from all public channels (+ DM with explicit consent)
- **Gmail**: Subject + body text, participants, timestamps (strip attachments unless PDF)
- **Jira**: Issues, comments, transitions, assignee history
- **Google Drive**: Document titles, last-modified, comment threads, sharing graph
- **Teams** (future stub): same interface, not implemented in v1

Store `oauth_token` encrypted with Fernet (`cryptography` library) using `ENCRYPTION_KEY`.

### 4.5 Module: Ingestion pipeline

Celery periodic task per org per connector. Steps:

1. `fetch_raw_signals(org_id, provider, since)` — call connector `.sync()`
2. `strip_pii(signals)` — replace emails/names with pseudonyms using a stable per-org mapping stored in `org_pseudonym_map` table; mark `is_pii_stripped=True`
3. `compute_embeddings(signals)` — batch to OpenAI `text-embedding-3-small`; store in `signals.embedding`
4. `store_signals(signals)` — upsert to `signals` table (dedup on `external_id`)
5. `trigger_analysis(org_id)` — enqueue `run_analysis` task if enough new signals

```python
# workers/tasks/ingestion.py
@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def sync_integration(self, org_id: str, provider: str):
    ...
```

### 4.6 Module: Interview agent

The most novel module. Architecture:

```
Browser (WebRTC) ──── audio stream ──→  STT (Whisper API)  ──→  Transcript buffer
                                                                        │
                                          Interview Agent (LLM) ←───────┘
                                                  │
                                   generates next question / follow-up
                                                  │
                                         TTS (ElevenLabs) ──→ audio stream ──→ Browser
```

**Interview session flow:**

1. User receives email invite → clicks link → consent screen (EU AI Act Annex III wording, record `interview_consent_at`)
2. WebRTC audio session opens via `/api/v1/interviews/{id}/session` (WebSocket upgrade)
3. Backend receives audio chunks → streams to Whisper → appends to `transcript`
4. After each user turn: send transcript to Interview Agent LLM with context:
   - Org's existing process hypotheses
   - Known bottlenecks to probe
   - Prior interview summaries (RAG retrieved)
   - Interview script template
5. LLM returns: `{next_question: str, is_complete: bool, extracted_signals: [...]}`
6. TTS converts `next_question` to audio → stream back to browser
7. On completion: save `transcript`, run `extract_interview_insights` task

**Interview Agent system prompt (in `ai_pipeline/interview_agent.py`):**

```
You are Klar's organizational intelligence interviewer. You conduct professional,
empathetic, structured conversations with employees to surface hidden processes and
blockers that don't appear in documentation.

Your goals:
1. Understand the employee's actual day-to-day workflow
2. Identify informal handoffs, approval bottlenecks, and recurring friction points
3. Discover processes that exist only in people's heads
4. Estimate time lost to each friction point (ask directly but conversationally)

Rules:
- Never ask about performance or blame individuals
- If the employee declines to answer, accept gracefully and move on
- Keep each question to one topic
- After 25 minutes or 15 exchanges, begin closing
- Extract: process names, delay estimates, responsible roles, blockers, workarounds

Return structured JSON:
{
  "next_question": "...",
  "is_complete": false,
  "extracted": {
    "processes": [{"name": "...", "owner_role": "...", "avg_delay": "..."}],
    "blockers": [{"description": "...", "estimated_weekly_hours": 0}],
    "handoffs": [{"from": "...", "to": "...", "friction": "..."}]
  }
}
```

### 4.7 Module: AI Engine (process mining + report generation)

Located in `ai_pipeline/`. Called by Celery tasks after each ingestion batch and interview completion.

**Step 1 — RAG retrieval (`rag.py`)**
```python
async def retrieve_context(org_id: str, query: str, k: int = 20) -> list[Signal]:
    # pgvector cosine similarity search on signals.embedding
    # filtered to org_id, sorted by relevance × recency
```

**Step 2 — Process mining (`process_miner.py`)**

Given a window of signals, identify:
- Recurring action sequences (process traces)
- Common actors in each trace (role → process mapping)
- Delay distributions between steps (queue mining)
- Informal coordination patterns (Slack DMs before Jira ticket = hidden approval)

Use Claude with a large context window:
```python
prompt = f"""
You are a process mining expert analyzing {len(signals)} organizational signals
from a European SME with ~{employee_count} employees.

SIGNALS (chronological, PII-stripped):
{format_signals(signals)}

PRIOR INTERVIEW INSIGHTS:
{format_interview_extractions(interviews)}

Your task:
1. Identify distinct business processes (name them)
2. Map the flow: which process feeds into which (directed graph)
3. For each edge/handoff, estimate average delay in working days
4. Assign a department and typical responsible role
5. Flag processes with high friction (many re-touches, long delays, informal workarounds)
6. Estimate annual cost of each bottleneck:
   - cost = avg_delay_days × daily_rate × affected_employees
   - use €350/day as default daily rate if not specified

Return as JSON matching ProcessGraph schema.
"""
```

**Step 3 — Bottleneck detection (`bottleneck_detector.py`)**

Score each process node and edge:
```python
friction_score = (
    0.4 * normalize(avg_delay_days) +
    0.3 * normalize(rework_count) +
    0.2 * (1 - confidence) +       # low confidence = uncertain = friction
    0.1 * normalize(informal_signal_ratio)
)
```

Classify as critical (>0.8) / high (>0.6) / medium (>0.4) / low.

**Step 4 — Report builder (`report_builder.py`)**

Generates the Mirror Report JSON and executive summary. Uses Claude:
```python
prompt = f"""
Generate a Mirror Report for {org_name}.
Data: {process_graph_json}
Bottlenecks: {bottlenecks_json}
Interview count: {n_interviews}
Signal count: {n_signals}

Write:
1. executive_summary (3 paragraphs: current state, top 3 bottlenecks with costs, recommended priorities)
2. For each bottleneck: concrete suggested_actions list (2-4 items, specific and implementable)
3. Overall confidence assessment

Be direct and specific. Name the processes and roles. Avoid generic consulting language.
"""
```

### 4.8 Module: Compliance

Endpoints required by GDPR and EU AI Act:

```
GET  /api/v1/compliance/consent          # Return current consent status for user
POST /api/v1/compliance/consent/interview # Record interview consent (Annex III)
POST /api/v1/compliance/withdraw          # Withdraw all consents
GET  /api/v1/compliance/export            # Data export (Art. 20 GDPR)
DELETE /api/v1/compliance/me              # Right to erasure (Art. 17 GDPR)
GET  /api/v1/compliance/audit-log         # Org admin: full audit trail
```

Data deletion cascade:
1. Anonymise `signals` rows (null content_text, null embedding, null actor_email)
2. Delete `interview_sessions.transcript`, set `recording_deleted_at`
3. Remove from `users` table
4. Append to `gdpr_audit_log`
5. Return deletion confirmation with timestamp

---

## 5. Frontend — build in this order

Use `create-next-app` with TypeScript, Tailwind, shadcn/ui.

### 5.1 Route structure (App Router)

```
app/
├── (auth)/
│   ├── login/page.tsx           # Stytch magic link entry
│   └── authenticate/page.tsx   # Token exchange + redirect
├── (app)/
│   ├── layout.tsx               # Sidebar + top bar shell
│   ├── dashboard/page.tsx       # Home: KPIs + bottleneck list + live signals
│   ├── mirror-map/page.tsx      # React Flow canvas of process graph
│   ├── interviews/
│   │   ├── page.tsx             # Interview queue + status
│   │   └── [id]/page.tsx        # Live interview voice session
│   ├── reports/
│   │   ├── page.tsx             # Report history
│   │   └── [id]/page.tsx        # Full Mirror Report viewer
│   ├── connect/page.tsx         # Integration setup (OAuth flows)
│   └── settings/
│       ├── compliance/page.tsx  # GDPR controls, consent management
│       └── team/page.tsx        # User management, role assignment
└── api/
    └── auth/callback/route.ts   # Stytch OAuth callback handler
```

### 5.2 Dashboard (`dashboard/page.tsx`)

Replicate the demo screenshot layout:

**Top bar**: KPI chips — `{n} Bottlenecks` | `{avg_delay}d avg delay` | `€{total_cost}K est. annual cost` | `{confidence}% avg confidence` | `{completed}/{total} interviews`

**Company Flow bar**: One chip per department (`SALES`, `PROPOSAL`, `ONBOARDING`, etc.) each showing bottleneck count. Chips are clickable → scroll to mirror map filtered by department.

**Left column — Bottleneck list**: Cards sorted by severity. Each card:
- Severity badge (CRITICAL / HIGH / MEDIUM)
- Department label
- Title (e.g. "Supplier Approval")
- Owner + delay + cost (e.g. "Sara M. · 2.3d delay · €64K/yr")
- Confidence progress bar
- "Act →" button → opens bottleneck detail drawer

**Right column — Live Signals feed**: Real-time list of ingested signals (Supabase Realtime subscription on `signals` table). Filter tabs: All | Slack | Calls | Documents. Each signal row: source icon | title | actor | time ago.

### 5.3 Mirror Map (`mirror-map/page.tsx`)

Use **React Flow** (`reactflow` npm package).

- Nodes: custom `ProcessNode` component — name, department color, bottleneck indicator dot
- Edges: animated edges where `friction_score > 0.6`
- Controls: department filter, confidence threshold slider, "show delays" toggle
- On node click: slide-in panel with signals, interviews, and suggested actions
- Layout: auto-layout via `dagre` library on load; user can drag nodes, positions persisted to `process_nodes.x_pos / y_pos`

```typescript
// components/mirror-map/ProcessNode.tsx
const ProcessNode = ({ data }: NodeProps<ProcessNodeData>) => (
  <div className={cn(
    "rounded-lg border bg-card px-4 py-3 shadow-sm min-w-[140px]",
    data.severity === 'critical' && "border-red-500",
    data.severity === 'high' && "border-amber-500",
  )}>
    <div className="text-xs text-muted-foreground">{data.department}</div>
    <div className="font-medium text-sm mt-0.5">{data.name}</div>
    {data.bottleneck_count > 0 && (
      <Badge variant="destructive" className="mt-1 text-xs">
        {data.bottleneck_count} bottleneck{data.bottleneck_count > 1 ? 's' : ''}
      </Badge>
    )}
    <div className="text-xs text-muted-foreground mt-1">
      {data.avg_delay_days}d · €{formatK(data.annual_cost_eur)}/yr
    </div>
  </div>
)
```

### 5.4 Interview runner (`interviews/[id]/page.tsx`)

This is the employee-facing interview UI. Must be clean, calm, non-intimidating.

1. **Consent gate**: Before any audio, show full consent text (EU AI Act Annex III wording). Two buttons: "I consent and want to continue" / "I'd rather not — skip this". Record choice server-side.

2. **Interview UI**: Central panel. AI avatar (simple animated waveform, not a face). Transcript scrolling below. Audio visualizer for microphone input. Timer showing elapsed duration. "Pause" and "End interview early" always visible.

3. **WebSocket client**: Connect to `/api/v1/interviews/{id}/session`. Send audio chunks (16kHz PCM). Receive JSON messages: `{type: "question", text: "...", audio_url: "..."}` | `{type: "complete"}`.

4. **Post-interview**: Thank you screen. Summary of themes discussed (non-evaluative). Link to GDPR data export.

### 5.5 API client (`lib/api.ts`)

Generate from OpenAPI spec using `openapi-typescript`:
```bash
npx openapi-typescript http://localhost:8000/openapi.json -o src/types/api.ts
```

Wrap with `openapi-fetch` for typed requests:
```typescript
import createClient from 'openapi-fetch'
import type { paths } from '@/types/api'

export const api = createClient<paths>({
  baseUrl: process.env.NEXT_PUBLIC_API_URL,
})
```

---

## 6. Celery workers — tasks reference

| Task | Trigger | Description |
|---|---|---|
| `sync_integration` | Periodic (every 30 min) | Pull new signals from one connector |
| `embed_signals_batch` | After sync | Compute embeddings for unembedded signals |
| `run_analysis` | After embed | Process mine + update nodes/edges/bottlenecks |
| `generate_mirror_report` | After analysis | Build full Mirror Report if significant changes |
| `send_interview_invite` | On schedule | Email invite via Stytch or Resend |
| `process_interview` | On session complete | Extract insights, update process graph |
| `gdpr_purge` | Periodic (daily) | Hard-delete data past retention window |

---

## 7. Docker Compose (local dev)

```yaml
# infra/docker-compose.yml
services:
  api:
    build: ../backend
    ports: ["8000:8000"]
    env_file: ../.env
    depends_on: [postgres, redis]
    command: uvicorn app.main:app --reload --host 0.0.0.0

  worker:
    build: ../backend
    env_file: ../.env
    depends_on: [postgres, redis]
    command: celery -A app.workers.celery_app worker --loglevel=info

  beat:
    build: ../backend
    env_file: ../.env
    depends_on: [redis]
    command: celery -A app.workers.celery_app beat --loglevel=info

  postgres:
    image: pgvector/pgvector:pg15
    environment:
      POSTGRES_DB: klar
      POSTGRES_USER: klar
      POSTGRES_PASSWORD: klar
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

volumes:
  pgdata:
```

---

## 8. EU AI Act compliance checklist

Klar's AI interview system is classified as **high-risk** under EU AI Act Annex III (AI systems used in employment contexts). Implement ALL of the following before any pilot:

- [ ] **Explicit prior consent** recorded server-side with timestamp and consent text version
- [ ] **Right to decline** without consequence — interview refusal must not be visible to employer in Klar UI
- [ ] **Human oversight toggle** — org admin can disable AI interviews; a human-led option must be offered
- [ ] **Transparency notice** — interviewees told they're talking to an AI before session starts
- [ ] **No individual scoring** — Mirror Report attributes friction to processes and roles, never to named individuals
- [ ] **Data minimisation** — raw audio deleted after transcription; transcript deleted after insight extraction if user requests
- [ ] **GDPR Data Processing Agreement** — signed before any data ingestion (track in `gdpr_dpa_signed_at`)
- [ ] **Technical documentation** — maintain `docs/ai_act_technical_doc.md` per Art. 11
- [ ] **Incident logging** — any AI system failure or unexpected output logged to `gdpr_audit_log`
- [ ] **EU data residency** — Supabase Frankfurt region; no data transfer outside EEA

---

## 9. Build order (milestone sequence)

Follow exactly in this sequence. Complete each milestone before starting the next.

### M1 — Foundation (Day 1–3)
- [ ] Docker Compose up and healthy
- [ ] Supabase schema applied
- [ ] FastAPI app starts, `/health` returns 200
- [ ] Stytch magic link → JWT → `CurrentUser` dependency works
- [ ] Celery worker registers and pings

### M2 — First integration (Day 4–6)
- [ ] Slack connector OAuth flow end-to-end
- [ ] `sync_integration` task pulls last 30 days of messages
- [ ] PII stripping (email regex + name NER via spaCy)
- [ ] Embeddings computed and stored in pgvector
- [ ] Signals appear in Supabase table

### M3 — First AI output (Day 7–10)
- [ ] `run_analysis` produces process nodes and edges from Slack signals
- [ ] Bottleneck detector scores and classifies them
- [ ] Mirror Report JSON generated
- [ ] All stored to DB

### M4 — Dashboard (Day 11–14)
- [ ] Next.js app boots, auth flow works
- [ ] Dashboard renders KPI bar from API
- [ ] Bottleneck list cards render with real data
- [ ] Live signals feed working via Supabase Realtime

### M5 — Mirror Map (Day 15–17)
- [ ] React Flow renders process graph from API
- [ ] Node detail drawer working
- [ ] Department filter working

### M6 — Interview agent (Day 18–24)
- [ ] WebSocket session endpoint
- [ ] STT → LLM → TTS loop working in dev
- [ ] Consent gate implemented and logged
- [ ] Interview insights feed into process graph

### M7 — More integrations (Day 25–28)
- [ ] Gmail connector
- [ ] Jira connector
- [ ] Google Drive connector
- [ ] Multi-source analysis (signals merged across providers)

### M8 — Compliance & hardening (Day 29–32)
- [ ] All GDPR endpoints working
- [ ] EU AI Act checklist fully implemented
- [ ] Role-based access control enforced
- [ ] Rate limiting on API
- [ ] Error monitoring (Sentry)

### M9 — Pilot-ready (Day 33–35)
- [ ] Render + Vercel deployment
- [ ] Onboarding flow for new org
- [ ] Demo org with synthetic data seeded
- [ ] Basic email notifications (Resend)

---

## 10. Key implementation notes

**Pseudonymisation strategy**: On first sight of a real email/name, assign a stable pseudonym (e.g. `User_A7`, `Role_Ops_1`). Store the mapping in an `org_pseudonym_map` table encrypted with the org's Fernet key. The Mirror Report uses roles not names. Admins with `owner` role can see the mapping; analysts and interviewees cannot.

**Cost estimation formula**: When Claude extracts a delay estimate from signals or interviews, apply:
```
annual_cost = delay_days × 250 (working days/yr) × affected_employee_count × daily_rate
```
Default `daily_rate = 350` EUR. Allow org-level override in settings.

**Confidence score**: Blend of signal density, interview corroboration, and recency:
```
confidence = 0.5 × min(signal_count / 20, 1) + 0.35 × interview_corroboration + 0.15 × recency_factor
```

**Interview focus areas**: Before scheduling an interview, query the AI engine:
```python
focus_areas = await generate_interview_focus(org_id, interviewee_department)
# Returns: top 3 process hypotheses to probe based on signal gaps
```
These are injected into the Interview Agent context so each interview is targeted.

**Incremental analysis**: Don't re-mine from scratch on every sync. Keep a `last_analyzed_at` timestamp per org. Only re-run if >50 new signals OR a new interview completed OR >7 days since last run.

**React Flow performance**: For orgs with >50 process nodes, enable virtualization (`useVirtualized` React Flow prop) and lazy-load node details on hover rather than embedding all data in initial render.

---

## 11. Testing strategy

```
tests/
├── unit/
│   ├── test_pii_stripper.py
│   ├── test_bottleneck_scorer.py
│   ├── test_cost_estimator.py
│   └── test_gdpr_audit.py
├── integration/
│   ├── test_slack_connector.py       # Requires Slack test workspace
│   ├── test_interview_session.py     # Mocked STT/TTS
│   └── test_analysis_pipeline.py    # Uses fixture signals
└── e2e/
    └── test_onboarding_flow.py       # Playwright: org signup → first report
```

Use `pytest-asyncio` for async tests. Mock Anthropic API calls with `pytest-mock` to avoid token spend in CI. Seed a `fixtures/synthetic_org.json` with 200 realistic signals and 3 interview transcripts for deterministic pipeline tests.

---

*End of CLAUDE.md. Each module above has enough spec to implement without further prompting.
When starting a new module, read this file top-to-bottom first, then implement the module in isolation, then wire it up.*
