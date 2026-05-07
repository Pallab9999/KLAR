# EU AI Act — Article 11 Technical Documentation

## System Identification

| Field | Value |
|-------|-------|
| **System Name** | Klar AI Interview Agent |
| **Version** | 1.0 |
| **Provider** | Klar Intelligence GmbH |
| **Classification** | High-Risk AI System (Annex III, Category 4) |
| **Intended Purpose** | Organizational process analysis via AI-conducted employee interviews |
| **Date** | 2026-01-15 |

---

## 1. General Description (Article 11.1(a))

Klar is an organizational intelligence platform that conducts AI-driven voice interviews with employees to identify workflow bottlenecks, hidden dependencies, and operational friction points. The AI Interview Agent module is classified as **high-risk** under EU AI Act Annex III, Category 4 (Employment, workers management and access to self-employment) because it processes employee data in a workplace context.

### System Architecture

```
Employee → WebRTC Audio → Whisper STT → Claude LLM → Structured Extraction
                                                           ↓
                            Dashboard ← Process Mining ← Signal Analysis
```

### Key Components
- **Speech-to-Text**: OpenAI Whisper (real-time transcription)
- **Interview Agent**: Anthropic Claude (conversational AI)
- **Process Mining**: Anthropic Claude (structured analysis)
- **Embeddings**: OpenAI text-embedding-3-small (semantic search)

---

## 2. Intended Purpose and Foreseeable Misuse (Article 11.1(b))

### Intended Purpose
- Understand actual organizational workflows through voluntary employee interviews
- Identify process bottlenecks and estimate their cost
- Generate actionable recommendations for organizational improvement

### NOT Intended For
- Individual employee performance evaluation
- Hiring, firing, or promotion decisions
- Surveillance or monitoring of individual employees
- Automated decision-making about individual employees (Article 22 GDPR)

### Foreseeable Misuse Mitigations
1. **No individual scoring**: The system explicitly does not produce individual performance scores
2. **Voluntary participation**: Participation is optional; declining is hidden from employer
3. **Aggregate analysis only**: Outputs are organizational-level, never individual-level
4. **Consent gate**: EU AI Act transparency notice shown before every interview

---

## 3. Interaction with Other Systems (Article 11.1(c))

| System | Purpose | Data Flow |
|--------|---------|-----------|
| Slack | Message ingestion | Read-only API access |
| Gmail | Email metadata | Read-only API access |
| Jira | Ticket data | Read-only API access |
| Google Drive | Document metadata | Read-only API access |
| Supabase (Postgres) | Data storage | Encrypted at rest |
| Redis | Task queue | Ephemeral data only |

---

## 4. Hardware and Software Requirements (Article 11.1(d))

- **Runtime**: Docker containers on Linux
- **Database**: PostgreSQL 15 with pgvector extension
- **Compute**: 2 vCPU, 4GB RAM minimum
- **Region**: EU-West (Frankfurt) for data residency
- **Network**: TLS 1.3 for all connections

---

## 5. Design Specifications (Article 11.1(e))

### Data Pipeline
1. **Ingestion**: OAuth-connected sources provide operational signals
2. **PII Stripping**: All personal identifiers are pseudonymised before analysis
3. **Embedding**: Signals are vectorised for semantic retrieval
4. **Interview**: AI conducts structured interview with extraction
5. **Process Mining**: Claude analyses signals + interview data for patterns
6. **Report**: Mirror Report generated with bottlenecks and recommendations

### Pseudonymisation
- Email addresses replaced with stable pseudonyms (`[User_001]`)
- Phone numbers redacted
- Names replaced via spaCy NER (when enabled)
- Mapping stored in org-scoped hash table, deletable per GDPR

---

## 6. Human Oversight Measures (Article 14)

1. **Pre-deployment review**: All AI system prompts reviewed by human before deployment
2. **Interview consent**: Every interview requires explicit informed consent
3. **Decline hiding**: Employer cannot see who declined to participate
4. **Report review**: Generated reports can be reviewed before distribution
5. **Override capability**: Administrators can disable the AI interview module
6. **Human reviewer**: Available upon request during any interview session
7. **Audit trail**: All consent actions logged immutably

---

## 7. Risk Management (Article 9)

### Identified Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Employee coercion | High | Voluntary participation, decline hidden from employer |
| PII leakage | High | Pseudonymisation, encryption at rest, EU data residency |
| Biased analysis | Medium | Aggregate-only analysis, no individual scoring |
| Inaccurate process mapping | Medium | Confidence scores, multi-source triangulation |
| Data breach | High | Encryption, access controls, audit logging |

### Residual Risk Assessment
The residual risk after mitigation is assessed as **acceptable** given the voluntary nature of participation, aggregate-only analysis, and comprehensive data protection measures.

---

## 8. Data Governance (Article 10)

### Training Data
- The system uses **pre-trained foundation models** (Claude, GPT)
- **No fine-tuning** on customer data is performed
- Customer data is used only for inference (prompting)

### Input Data
- Organizational signals (messages, tickets, documents)
- Interview transcripts (with consent)
- All inputs are PII-stripped before AI processing

### Data Retention
- Raw signals: 90 days (configurable)
- Interview transcripts: Until user requests deletion
- Audio recordings: Deleted immediately after transcription
- Pseudonym mappings: Deleted on user erasure request

---

## 9. Logging and Monitoring (Article 12)

All system activities are logged:
- GDPR audit log: Consent, exports, deletions (immutable)
- API access logs: All authenticated requests
- AI inference logs: Prompts sent, responses received (anonymised)
- Error logs: System failures and recovery actions

Logs are retained for 2 years for compliance purposes.

---

## 10. Accuracy, Robustness, Cybersecurity (Article 15)

### Accuracy
- Process mining confidence scores range 0.0–1.0
- Multi-source triangulation (signals + interviews) increases confidence
- Minimum threshold for report inclusion: 0.5 confidence

### Robustness
- Graceful degradation when AI services are unavailable
- Fallback questions when Claude is unreachable
- Retry logic with exponential backoff

### Cybersecurity
- OAuth 2.0 for all integrations
- Fernet symmetric encryption for stored tokens
- JWT authentication for API access
- Role-based access control (RBAC)
- Regular dependency scanning

---

## 11. Contact Information

**Provider**: Klar Intelligence GmbH
**DPO**: privacy@klar.eu
**AI Act Contact**: compliance@klar.eu
**Human Oversight Contact**: oversight@klar.eu
