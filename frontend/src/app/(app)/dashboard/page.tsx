"use client"

import { useEffect, useState } from "react"
import { api } from "@/lib/api"
import { formatCurrency, formatDelay, timeAgo, getSourceIcon } from "@/lib/utils"

interface OrgStats {
  total_bottlenecks: number
  avg_delay_days: number
  total_annual_cost_eur: number
  avg_confidence: number
  interviews_completed: number
  interviews_total: number
  signals_count: number
  departments: { name: string; bottleneck_count: number }[]
}

interface Bottleneck {
  id: string
  severity: string
  title: string
  description: string
  department: string
  owner_role: string
  avg_delay_days: number
  annual_cost_eur: number
  action_confidence: number
  suggested_actions: any
  status: string
}

interface Signal {
  id: string
  source: string
  signal_type: string
  content_text: string
  actor_email: string
  occurred_at: string
  metadata_: any
}

// ── Static fallback data (used if API is unreachable) ────────────────────────
const FALLBACK_STATS: OrgStats = {
  total_bottlenecks: 5, avg_delay_days: 3.4, total_annual_cost_eur: 397000, avg_confidence: 74,
  interviews_completed: 2, interviews_total: 3, signals_count: 10,
  departments: [
    { name: "Product", bottleneck_count: 1 }, { name: "Legal", bottleneck_count: 1 },
    { name: "Procurement", bottleneck_count: 1 }, { name: "Sales", bottleneck_count: 1 },
    { name: "Operations", bottleneck_count: 1 },
  ],
}

const FALLBACK_BOTTLENECKS: Bottleneck[] = [
  { id: "1", severity: "critical", title: "Product Feedback Loop Stalled", description: "Customer feedback takes 5.5 days to reach product team.", department: "Product", owner_role: "Product Manager", avg_delay_days: 5.5, annual_cost_eur: 115000, action_confidence: 0.72, suggested_actions: ["Create structured feedback intake", "Weekly cross-team triage"], status: "open" },
  { id: "2", severity: "critical", title: "Legal Review Bottleneck", description: "Single reviewer dependency causes 4.1 day delays.", department: "Legal", owner_role: "Legal Counsel", avg_delay_days: 4.1, annual_cost_eur: 98000, action_confidence: 0.68, suggested_actions: ["Pre-approved templates", "Add second reviewer"], status: "open" },
  { id: "3", severity: "high", title: "Supplier Approval Delays", description: "Manual checks across 3 systems, 3.2 day delay.", department: "Procurement", owner_role: "Procurement Lead", avg_delay_days: 3.2, annual_cost_eur: 78000, action_confidence: 0.71, suggested_actions: ["Unified approval dashboard", "Automated screening"], status: "open" },
  { id: "4", severity: "high", title: "Proposal Creation Overhead", description: "Cross-department coordination via informal Slack.", department: "Sales", owner_role: "Account Executive", avg_delay_days: 2.3, annual_cost_eur: 64000, action_confidence: 0.75, suggested_actions: ["Template library", "24h review SLA"], status: "open" },
  { id: "5", severity: "medium", title: "Client Onboarding Gaps", description: "Inconsistent checklist, no formal handoff trigger.", department: "Operations", owner_role: "Onboarding Manager", avg_delay_days: 1.8, annual_cost_eur: 42000, action_confidence: 0.79, suggested_actions: ["Digitize checklist", "CRM handoff trigger"], status: "open" },
]

const FALLBACK_SIGNALS: Signal[] = [
  { id: "s1", source: "slack", signal_type: "message", content_text: "Can someone from legal review the Meridian contract? Been waiting since Tuesday.", actor_email: "[User_001]", occurred_at: new Date(Date.now() - 2 * 3600000).toISOString(), metadata_: { channel_name: "sales-general" } },
  { id: "s2", source: "slack", signal_type: "message", content_text: "Supplier check for CloudNine is still pending — procurement team any update?", actor_email: "[User_002]", occurred_at: new Date(Date.now() - 3 * 3600000).toISOString(), metadata_: { channel_name: "procurement" } },
  { id: "s3", source: "jira", signal_type: "ticket", content_text: "KL-142: Onboarding template needs update for new compliance requirements", actor_email: "[User_003]", occurred_at: new Date(Date.now() - 4 * 3600000).toISOString(), metadata_: { status: "In Progress" } },
  { id: "s4", source: "gmail", signal_type: "message", content_text: "Re: Proposal feedback — waiting on final numbers from finance", actor_email: "[User_004]", occurred_at: new Date(Date.now() - 5 * 3600000).toISOString(), metadata_: { subject: "Re: Proposal feedback" } },
  { id: "s5", source: "slack", signal_type: "message", content_text: "Just had a call with the client — onboarding docs needed by Friday", actor_email: "[User_005]", occurred_at: new Date(Date.now() - 6 * 3600000).toISOString(), metadata_: { channel_name: "operations" } },
  { id: "s6", source: "gdrive", signal_type: "document", content_text: "Q2 Vendor Assessment Spreadsheet — last modified", actor_email: "[User_006]", occurred_at: new Date(Date.now() - 7 * 3600000).toISOString(), metadata_: {} },
  { id: "s7", source: "slack", signal_type: "message", content_text: "Product feedback from last 3 support tickets — @product-team please review", actor_email: "[User_001]", occurred_at: new Date(Date.now() - 8 * 3600000).toISOString(), metadata_: { channel_name: "support-escalations" } },
  { id: "s8", source: "jira", signal_type: "ticket", content_text: "KL-139: Legal review SLA exceeded — escalating", actor_email: "[User_007]", occurred_at: new Date(Date.now() - 86400000).toISOString(), metadata_: { status: "Blocked" } },
]

export default function DashboardPage() {
  const [stats, setStats] = useState<OrgStats>(FALLBACK_STATS)
  const [bottlenecks, setBottlenecks] = useState<Bottleneck[]>(FALLBACK_BOTTLENECKS)
  const [signals, setSignals] = useState<Signal[]>(FALLBACK_SIGNALS)
  const [signalFilter, setSignalFilter] = useState<string>("all")
  const [loading, setLoading] = useState(true)
  const [resolvingId, setResolvingId] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        const [s, b, sig] = await Promise.all([api.getOrgStats(), api.getBottlenecks(), api.getSignals()])
        setStats(s)
        if (b.length) setBottlenecks(b)
        if (sig.length) setSignals(sig)
      } catch (e) {
        console.log("Using fallback data — API unavailable")
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const handleResolve = async (id: string) => {
    setResolvingId(id)
    try {
      const res = await api.resolveBottleneck(id)
      alert(`Agent Response:\n\n${res.agent_response}`)
      // In a real app we'd update the bottleneck status in the UI
    } catch (e: any) {
      alert(`Failed to trigger agent: ${e.message}`)
    } finally {
      setResolvingId(null)
    }
  }

  const filteredSignals = signalFilter === "all" ? signals : signals.filter((s) => s.source === signalFilter)

  return (
    <div className="p-6 max-w-[1600px] mx-auto space-y-6">
      {/* ── Top Bar: KPI Chips ────────────────────────────────────────────── */}
      <div className="flex items-center gap-3 flex-wrap tour-kpi-cards">
        <h1 className="text-xl font-semibold mr-4" style={{ color: "var(--klar-text)" }}>Dashboard</h1>
        <div className="flex items-center gap-2 flex-wrap">
          <span className="kpi-chip">
            <span style={{ color: "var(--klar-critical)" }}>●</span>
            <span className="font-semibold">{stats.total_bottlenecks}</span> Bottlenecks
          </span>
          <span className="kpi-chip">
            <span>⏱</span>
            <span className="font-semibold">{formatDelay(stats.avg_delay_days)}</span> avg delay
          </span>
          <span className="kpi-chip">
            <span>💰</span>
            <span className="font-semibold">{formatCurrency(stats.total_annual_cost_eur)}</span> est. annual cost
          </span>
          <span className="kpi-chip">
            <span>📈</span>
            <span className="font-semibold">{stats.avg_confidence}%</span> avg confidence
          </span>
          <span className="kpi-chip">
            <span>🎙️</span>
            <span className="font-semibold">{stats.interviews_completed}/{stats.interviews_total}</span> interviews
          </span>
        </div>
      </div>

      {/* ── Company Flow Bar ──────────────────────────────────────────────── */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        <span className="text-xs font-medium whitespace-nowrap" style={{ color: "var(--klar-text-muted)" }}>COMPANY FLOW</span>
        {stats.departments.map((dept) => (
          <button key={dept.name} className="dept-chip">
            {dept.name}
            {dept.bottleneck_count > 0 && <span className="dept-count">{dept.bottleneck_count}</span>}
          </button>
        ))}
      </div>

      {/* ── Main Grid: Bottlenecks + Signals ──────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Left: Bottleneck list (3 cols) */}
        <div className="lg:col-span-3 space-y-3 tour-bottleneck-list">
          <div className="flex items-center justify-between mb-1">
            <h2 className="text-sm font-semibold" style={{ color: "var(--klar-text-secondary)" }}>BOTTLENECKS</h2>
            <span className="text-xs" style={{ color: "var(--klar-text-muted)" }}>Sorted by severity</span>
          </div>

          {bottlenecks.map((b) => (
            <div key={b.id} className="glass-card p-4 hover:border-opacity-60 transition-all duration-200 cursor-pointer group" style={{ borderColor: b.severity === "critical" ? "rgba(239,68,68,0.3)" : b.severity === "high" ? "rgba(245,158,11,0.3)" : "var(--klar-border)" }}>
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className={`severity-${b.severity} text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider`}>
                      {b.severity}
                    </span>
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
                      {b.department}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold mb-1" style={{ color: "var(--klar-text)" }}>{b.title}</h3>
                  <p className="text-xs leading-relaxed mb-2" style={{ color: "var(--klar-text-muted)" }}>{b.description}</p>
                  <div className="flex items-center gap-3 text-xs" style={{ color: "var(--klar-text-secondary)" }}>
                    <span>{b.owner_role}</span>
                    <span>·</span>
                    <span>{formatDelay(b.avg_delay_days)} delay</span>
                    <span>·</span>
                    <span className="font-semibold" style={{ color: b.severity === "critical" ? "var(--klar-critical)" : "var(--klar-high)" }}>
                      {formatCurrency(b.annual_cost_eur)}/yr
                    </span>
                  </div>
                  {/* Confidence bar */}
                  <div className="mt-2 flex items-center gap-2">
                    <div className="confidence-bar flex-1">
                      <div className="confidence-bar-fill" style={{ width: `${(b.action_confidence || 0) * 100}%` }} />
                    </div>
                    <span className="text-[10px] font-medium" style={{ color: "var(--klar-text-muted)" }}>
                      {Math.round((b.action_confidence || 0) * 100)}%
                    </span>
                  </div>
                </div>
                <button 
                  onClick={() => handleResolve(b.id)}
                  disabled={resolvingId === b.id}
                  className="text-xs font-medium px-3 py-1.5 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity disabled:opacity-50" 
                  style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}
                >
                  {resolvingId === b.id ? "Working..." : "Act →"}
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Right: Live Signals (2 cols) */}
        <div className="lg:col-span-2 tour-live-signals">
          <div className="glass-card overflow-hidden" style={{ maxHeight: "calc(100vh - 220px)" }}>
            <div className="p-3 border-b flex items-center justify-between" style={{ borderColor: "var(--klar-border)" }}>
              <div className="flex items-center gap-2">
                <div className="live-dot" />
                <h2 className="text-sm font-semibold" style={{ color: "var(--klar-text-secondary)" }}>LIVE SIGNALS</h2>
              </div>
              <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{signals.length} signals</span>
            </div>

            {/* Filter tabs */}
            <div className="flex gap-1 p-2 border-b" style={{ borderColor: "var(--klar-border)" }}>
              {["all", "slack", "jira", "gmail", "gdrive"].map((f) => (
                <button
                  key={f}
                  onClick={() => setSignalFilter(f)}
                  className="text-[11px] font-medium px-2.5 py-1 rounded-md transition-all capitalize"
                  style={{
                    background: signalFilter === f ? "var(--klar-accent-glow)" : "transparent",
                    color: signalFilter === f ? "var(--klar-accent-light)" : "var(--klar-text-muted)",
                  }}
                >
                  {f === "all" ? "All" : f === "gdrive" ? "Drive" : f}
                </button>
              ))}
            </div>

            {/* Signal list */}
            <div className="overflow-y-auto" style={{ maxHeight: "calc(100vh - 340px)" }}>
              {filteredSignals.map((s) => (
                <div key={s.id} className="flex items-start gap-3 px-4 py-3 border-b transition-colors hover:bg-white/[0.02]" style={{ borderColor: "var(--klar-border)" }}>
                  <span className="text-lg mt-0.5">{getSourceIcon(s.source)}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs leading-relaxed line-clamp-2" style={{ color: "var(--klar-text)" }}>{s.content_text}</p>
                    <div className="flex items-center gap-2 mt-1 text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
                      <span>{s.actor_email}</span>
                      <span>·</span>
                      <span>{timeAgo(s.occurred_at)}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
