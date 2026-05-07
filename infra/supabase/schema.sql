-- Klar Database Schema
-- Run in Supabase SQL editor or as initial migration

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ── Organisations (tenants) ─────────────────────────────────────────────────
CREATE TABLE organisations (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name          TEXT NOT NULL,
  slug          TEXT UNIQUE NOT NULL,
  plan          TEXT NOT NULL DEFAULT 'diagnostic',
  employee_count INT,
  gdpr_dpa_signed_at TIMESTAMPTZ,
  ai_act_consent_recorded_at TIMESTAMPTZ,
  data_region   TEXT NOT NULL DEFAULT 'eu-west',
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

-- ── Users ───────────────────────────────────────────────────────────────────
CREATE TABLE users (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  stytch_user_id TEXT UNIQUE NOT NULL,
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  email         TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'member',
  full_name     TEXT,
  gdpr_consent_at TIMESTAMPTZ,
  interview_consent_at TIMESTAMPTZ,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- ── Integrations (connected data sources) ──────────────────────────────────
CREATE TABLE integrations (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  provider      TEXT NOT NULL,
  status        TEXT NOT NULL DEFAULT 'pending',
  oauth_token   BYTEA,
  scopes        TEXT[],
  last_synced_at TIMESTAMPTZ,
  metadata      JSONB,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- ── Raw signals (ingested events before processing) ────────────────────────
CREATE TABLE signals (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  source        TEXT NOT NULL,
  signal_type   TEXT NOT NULL,
  external_id   TEXT,
  actor_email   TEXT,
  content_hash  TEXT,
  content_text  TEXT,
  metadata      JSONB,
  occurred_at   TIMESTAMPTZ,
  ingested_at   TIMESTAMPTZ DEFAULT now(),
  embedding     vector(1536),
  is_pii_stripped BOOLEAN DEFAULT false
);

CREATE INDEX signals_org_idx ON signals(org_id, occurred_at DESC);
-- Note: ivfflat index requires data to be present first; create after seeding
-- CREATE INDEX signals_embedding_idx ON signals USING ivfflat (embedding vector_cosine_ops);

-- ── Interviews ──────────────────────────────────────────────────────────────
CREATE TABLE interview_sessions (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  interviewee_id UUID REFERENCES users(id),
  status        TEXT NOT NULL DEFAULT 'scheduled',
  scheduled_at  TIMESTAMPTZ,
  started_at    TIMESTAMPTZ,
  completed_at  TIMESTAMPTZ,
  duration_sec  INT,
  focus_areas   TEXT[],
  transcript    JSONB,
  ai_summary    TEXT,
  process_mentions JSONB,
  blocker_mentions JSONB,
  consent_version TEXT,
  recording_deleted_at TIMESTAMPTZ
);

-- ── Process nodes (the Mirror Map graph) ────────────────────────────────────
CREATE TABLE process_nodes (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  name          TEXT NOT NULL,
  department    TEXT,
  node_type     TEXT NOT NULL DEFAULT 'process',
  description   TEXT,
  owner_role    TEXT,
  avg_delay_days NUMERIC,
  annual_cost_eur NUMERIC,
  confidence    NUMERIC,
  x_pos         NUMERIC,
  y_pos         NUMERIC,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

-- ── Process edges (handoffs between nodes) ──────────────────────────────────
CREATE TABLE process_edges (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  source_id     UUID REFERENCES process_nodes(id) ON DELETE CASCADE,
  target_id     UUID REFERENCES process_nodes(id) ON DELETE CASCADE,
  label         TEXT,
  avg_delay_days NUMERIC,
  friction_score NUMERIC,
  evidence_count INT DEFAULT 0
);

-- ── Bottlenecks ──────────────────────────────────────────────────────────────
CREATE TABLE bottlenecks (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  node_id       UUID REFERENCES process_nodes(id),
  edge_id       UUID REFERENCES process_edges(id),
  severity      TEXT NOT NULL,
  title         TEXT NOT NULL,
  description   TEXT,
  department    TEXT,
  owner_role    TEXT,
  avg_delay_days NUMERIC,
  annual_cost_eur NUMERIC,
  action_confidence NUMERIC,
  suggested_actions JSONB,
  evidence_signal_ids UUID[],
  status        TEXT DEFAULT 'open',
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

-- ── Mirror Reports (point-in-time snapshots) ─────────────────────────────────
CREATE TABLE mirror_reports (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  version       INT NOT NULL,
  generated_at  TIMESTAMPTZ DEFAULT now(),
  total_bottlenecks INT,
  total_annual_cost_eur NUMERIC,
  avg_confidence NUMERIC,
  interviews_completed INT,
  signals_processed INT,
  report_json   JSONB,
  executive_summary TEXT,
  is_current    BOOLEAN DEFAULT true
);

CREATE UNIQUE INDEX mirror_reports_current_idx ON mirror_reports(org_id) WHERE is_current = true;

-- ── GDPR audit log ──────────────────────────────────────────────────────────
CREATE TABLE gdpr_audit_log (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id),
  user_id       UUID REFERENCES users(id),
  action        TEXT NOT NULL,
  details       JSONB,
  performed_at  TIMESTAMPTZ DEFAULT now(),
  performed_by  UUID
);

-- ── Pseudonym mapping (for PII stripping) ────────────────────────────────────
CREATE TABLE org_pseudonym_map (
  id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  org_id        UUID REFERENCES organisations(id) ON DELETE CASCADE,
  real_identifier_hash TEXT NOT NULL,
  pseudonym     TEXT NOT NULL,
  identifier_type TEXT NOT NULL,
  created_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(org_id, real_identifier_hash)
);

-- ── Seed demo organisation for development ───────────────────────────────────
INSERT INTO organisations (id, name, slug, plan, employee_count, data_region)
VALUES (
  '00000000-0000-0000-0000-000000000001',
  'Klar Demo Company',
  'klar-demo',
  'diagnostic',
  85,
  'eu-west'
);

INSERT INTO users (id, stytch_user_id, org_id, email, role, full_name, gdpr_consent_at)
VALUES (
  '00000000-0000-0000-0000-000000000001',
  'dev-user',
  '00000000-0000-0000-0000-000000000001',
  'dev@klar.test',
  'owner',
  'Dev User',
  now()
);

-- Seed demo process nodes
INSERT INTO process_nodes (id, org_id, name, department, node_type, description, owner_role, avg_delay_days, annual_cost_eur, confidence, x_pos, y_pos) VALUES
  ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 'Lead Qualification', 'Sales', 'process', 'Initial lead scoring and qualification from inbound channels', 'Sales Rep', 0.5, 12000, 0.82, 50, 100),
  ('10000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-000000000001', 'Proposal Creation', 'Sales', 'process', 'Draft and review customer proposals', 'Account Executive', 2.3, 64000, 0.75, 300, 100),
  ('10000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-000000000001', 'Legal Review', 'Legal', 'process', 'Contract review and compliance check', 'Legal Counsel', 4.1, 98000, 0.68, 550, 100),
  ('10000000-0000-0000-0000-000000000004', '00000000-0000-0000-0000-000000000001', 'Supplier Approval', 'Procurement', 'decision', 'Vendor vetting and approval workflow', 'Procurement Lead', 3.2, 78000, 0.71, 300, 300),
  ('10000000-0000-0000-0000-000000000005', '00000000-0000-0000-0000-000000000001', 'Client Onboarding', 'Operations', 'process', 'New client setup, access provisioning, kickoff', 'Onboarding Manager', 1.8, 42000, 0.79, 800, 100),
  ('10000000-0000-0000-0000-000000000006', '00000000-0000-0000-0000-000000000001', 'Invoice Processing', 'Finance', 'process', 'Invoice creation, approval, and dispatch', 'Finance Analyst', 1.2, 28000, 0.85, 800, 300),
  ('10000000-0000-0000-0000-000000000007', '00000000-0000-0000-0000-000000000001', 'Support Escalation', 'Support', 'handoff', 'Tier 1 to Tier 2 support escalation', 'Support Lead', 0.8, 19000, 0.88, 550, 300),
  ('10000000-0000-0000-0000-000000000008', '00000000-0000-0000-0000-000000000001', 'Product Feedback Loop', 'Product', 'process', 'Customer feedback collection and prioritization', 'Product Manager', 5.5, 115000, 0.55, 550, 500);

-- Seed demo process edges
INSERT INTO process_edges (org_id, source_id, target_id, label, avg_delay_days, friction_score, evidence_count) VALUES
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000002', 'Qualified → Proposal', 0.5, 0.3, 47),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000003', 'Proposal → Legal', 1.8, 0.72, 31),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000003', '10000000-0000-0000-0000-000000000005', 'Approved → Onboarding', 2.1, 0.65, 22),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000004', '10000000-0000-0000-0000-000000000002', 'Supplier OK → Proposal', 1.5, 0.58, 18),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000005', '10000000-0000-0000-0000-000000000006', 'Onboarded → Invoice', 0.3, 0.2, 54),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000005', '10000000-0000-0000-0000-000000000007', 'Issue → Escalation', 0.5, 0.45, 38),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000007', '10000000-0000-0000-0000-000000000008', 'Escalation → Feedback', 1.2, 0.52, 15);

-- Seed demo bottlenecks
INSERT INTO bottlenecks (org_id, node_id, severity, title, description, department, owner_role, avg_delay_days, annual_cost_eur, action_confidence, suggested_actions, status) VALUES
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000008', 'critical', 'Product Feedback Loop Stalled', 'Customer feedback takes an average of 5.5 days to reach product team. Insights from support escalations are lost in Slack threads and not systematically captured.', 'Product', 'Product Manager', 5.5, 115000, 0.72, '["Create structured feedback intake form linked to Jira","Implement weekly cross-team feedback triage meeting","Set up automated Slack-to-Jira pipeline for tagged messages"]', 'open'),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000003', 'critical', 'Legal Review Bottleneck', 'Legal review takes 4.1 days on average due to single reviewer dependency and lack of standardized contract templates.', 'Legal', 'Legal Counsel', 4.1, 98000, 0.68, '["Create pre-approved contract templates for standard deals","Add second legal reviewer for parallel processing","Implement contract automation tool for routine clauses"]', 'open'),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000004', 'high', 'Supplier Approval Delays', 'Supplier vetting requires manual checks across 3 systems with no unified dashboard. Average 3.2 day delay per approval.', 'Procurement', 'Procurement Lead', 3.2, 78000, 0.71, '["Consolidate vendor checks into single approval workflow","Implement pre-approved vendor list for common categories","Add automated compliance screening"]', 'open'),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000002', 'high', 'Proposal Creation Overhead', 'Proposals require information from 3 departments and involve informal Slack coordination. No standardized template.', 'Sales', 'Account Executive', 2.3, 64000, 0.75, '["Build proposal template library with pre-approved sections","Create cross-department proposal brief form","Implement proposal review SLA of 24 hours"]', 'open'),
  ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000005', 'medium', 'Client Onboarding Gaps', 'Onboarding checklist exists in Google Docs but is inconsistently followed. Handoff from Sales to Ops lacks formal trigger.', 'Operations', 'Onboarding Manager', 1.8, 42000, 0.79, '["Digitize onboarding checklist with automated task assignments","Create formal Sales→Ops handoff trigger in CRM","Implement onboarding progress dashboard"]', 'open');

-- Seed demo signals
INSERT INTO signals (org_id, source, signal_type, external_id, actor_email, content_text, metadata, occurred_at, is_pii_stripped) VALUES
  ('00000000-0000-0000-0000-000000000001', 'slack', 'message', 'slack_C01_1001', '[User_001]', 'Can someone from legal review the Meridian contract? Been waiting since Tuesday.', '{"channel_name": "sales-general", "reply_count": 3}', now() - interval '2 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'slack', 'message', 'slack_C01_1002', '[User_002]', 'Supplier check for CloudNine is still pending — procurement team any update?', '{"channel_name": "procurement", "reply_count": 1}', now() - interval '3 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'jira', 'ticket', 'jira_KL-142', '[User_003]', 'KL-142: Onboarding template needs update for new compliance requirements', '{"status": "In Progress", "assignee": "User_005"}', now() - interval '4 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'gmail', 'message', 'gmail_msg_5521', '[User_004]', 'Re: Proposal feedback — waiting on final numbers from finance before we can send', '{"subject": "Re: Proposal feedback"}', now() - interval '5 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'slack', 'message', 'slack_C02_1003', '[User_005]', 'Just had a call with the client — they need the onboarding docs by Friday or we lose the slot', '{"channel_name": "operations", "reply_count": 5}', now() - interval '6 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'gdrive', 'document', 'gdrive_doc_881', '[User_006]', 'Q2 Vendor Assessment Spreadsheet — last modified', '{"mime_type": "application/vnd.google-apps.spreadsheet"}', now() - interval '7 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'slack', 'message', 'slack_C03_1004', '[User_001]', 'Product feedback from last 3 support tickets attached — @product-team please review', '{"channel_name": "support-escalations", "reply_count": 0}', now() - interval '8 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'jira', 'ticket', 'jira_KL-139', '[User_007]', 'KL-139: Legal review SLA exceeded for ActiveStack deal — escalating', '{"status": "Blocked", "assignee": "User_003"}', now() - interval '1 day', true),
  ('00000000-0000-0000-0000-000000000001', 'slack', 'message', 'slack_C01_1005', '[User_008]', 'Invoice for Project Helios is stuck in approval — finance team please expedite', '{"channel_name": "finance", "reply_count": 2}', now() - interval '1 day 2 hours', true),
  ('00000000-0000-0000-0000-000000000001', 'gmail', 'message', 'gmail_msg_5518', '[User_002]', 'FYI — supplier GreenLeaf passed initial screening, awaiting final sign-off from procurement head', '{"subject": "Supplier screening update"}', now() - interval '1 day 4 hours', true);

-- Seed demo interview sessions
INSERT INTO interview_sessions (org_id, interviewee_id, status, scheduled_at, started_at, completed_at, duration_sec, focus_areas, ai_summary, consent_version) VALUES
  ('00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 'completed', now() - interval '5 days', now() - interval '5 days', now() - interval '5 days' + interval '22 minutes', 1320, '{"Legal review process", "Contract approval workflow"}', 'The interviewee described a legal review process that relies heavily on a single legal counsel. Contracts queue up and wait an average of 4 days. There is no template system — each contract is reviewed from scratch. The interviewee suggested that 60% of contracts are "standard" and could use pre-approved templates.', '1.0'),
  ('00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 'completed', now() - interval '3 days', now() - interval '3 days', now() - interval '3 days' + interval '18 minutes', 1080, '{"Supplier approval", "Procurement workflow"}', 'Procurement involves checking 3 separate systems (ERP, compliance DB, internal wiki) for each new vendor. The process is fully manual with no automated screening. The interviewee estimates 30% of approval time is spent on duplicate data entry across systems.', '1.0'),
  ('00000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 'scheduled', now() + interval '2 days', NULL, NULL, NULL, '{"Product feedback loop", "Support escalation"}', NULL, NULL);

-- Seed demo mirror report
INSERT INTO mirror_reports (org_id, version, total_bottlenecks, total_annual_cost_eur, avg_confidence, interviews_completed, signals_processed, executive_summary, is_current) VALUES
  ('00000000-0000-0000-0000-000000000001', 1, 5, 397000, 0.74, 2, 10, 'Klar Demo Company (85 employees) shows significant operational friction concentrated in three areas. The most critical bottleneck is the Product Feedback Loop, where customer insights take an average of 5.5 working days to reach the product team, costing an estimated €115K annually in delayed responses and lost opportunities.

The second major friction point is Legal Review, where a single-reviewer dependency creates a 4.1-day average delay for contract approvals, resulting in approximately €98K in annual costs. Combined with the Supplier Approval process (3.2 days, €78K/year), these three bottlenecks alone account for €291K — 73% of the total estimated friction cost.

Recommended priorities: (1) Implement structured feedback intake to cut Product Feedback Loop delay by 60%, (2) Create pre-approved contract templates to parallelize Legal Review, (3) Consolidate supplier checks into a unified approval dashboard. Expected total savings if all three are addressed: €180-220K annually.', true);
