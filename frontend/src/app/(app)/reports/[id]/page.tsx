"use client"

import { useParams, useRouter } from "next/navigation"
import { formatCurrency, formatDelay } from "@/lib/utils"

const REPORT = {
  id: "r1",
  version: 1,
  generated_at: new Date().toISOString(),
  total_bottlenecks: 5,
  total_annual_cost_eur: 397000,
  avg_confidence: 0.74,
  interviews_completed: 2,
  signals_processed: 10,
  executive_summary: `Klar Demo Company (85 employees) shows significant operational friction concentrated in three areas. The most critical bottleneck is the Product Feedback Loop, where customer insights take an average of 5.5 working days to reach the product team, costing an estimated €115K annually.

The second major friction point is Legal Review, where a single-reviewer dependency creates a 4.1-day average delay for contract approvals, resulting in approximately €98K in annual costs. Combined with the Supplier Approval process (3.2 days, €78K/year), these three bottlenecks alone account for €291K — 73% of the total estimated friction cost.

Recommended priorities: (1) Implement structured feedback intake to cut Product Feedback Loop delay by 60%, (2) Create pre-approved contract templates to parallelize Legal Review, (3) Consolidate supplier checks into a unified approval dashboard. Expected total savings if all three are addressed: €180-220K annually.`,
  bottlenecks: [
    { title: "Product Feedback Loop Stalled", severity: "critical", department: "Product", avg_delay_days: 5.5, annual_cost_eur: 115000, confidence: 0.72, suggested_actions: ["Create structured feedback intake form linked to Jira", "Implement weekly cross-team feedback triage meeting", "Set up automated Slack-to-Jira pipeline for tagged messages"] },
    { title: "Legal Review Bottleneck", severity: "critical", department: "Legal", avg_delay_days: 4.1, annual_cost_eur: 98000, confidence: 0.68, suggested_actions: ["Create pre-approved contract templates", "Add second legal reviewer for parallel processing", "Implement contract automation for routine clauses"] },
    { title: "Supplier Approval Delays", severity: "high", department: "Procurement", avg_delay_days: 3.2, annual_cost_eur: 78000, confidence: 0.71, suggested_actions: ["Consolidate vendor checks into single workflow", "Implement pre-approved vendor list", "Add automated compliance screening"] },
    { title: "Proposal Creation Overhead", severity: "high", department: "Sales", avg_delay_days: 2.3, annual_cost_eur: 64000, confidence: 0.75, suggested_actions: ["Build proposal template library", "Create cross-department brief form", "Implement 24h review SLA"] },
    { title: "Client Onboarding Gaps", severity: "medium", department: "Operations", avg_delay_days: 1.8, annual_cost_eur: 42000, confidence: 0.79, suggested_actions: ["Digitize onboarding checklist", "Create formal Sales→Ops handoff trigger", "Implement progress dashboard"] },
  ],
}

export default function ReportDetailPage() {
  const router = useRouter()
  const report = REPORT

  return (
    <div className="p-6 max-w-[1100px] mx-auto space-y-6">
      <button onClick={() => router.push("/reports")} className="text-xs font-medium flex items-center gap-1" style={{ color: "var(--klar-text-muted)" }}>
        ← Back to Reports
      </button>

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Mirror Report v{report.version}</h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--klar-text-muted)" }}>Generated {new Date(report.generated_at).toLocaleDateString()} · {report.signals_processed} signals · {report.interviews_completed} interviews</p>
        </div>
        <button className="text-xs font-medium px-4 py-2 rounded-lg flex items-center gap-1.5" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
          📥 Export PDF
        </button>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-5 gap-3">
        {[
          { label: "Bottlenecks", value: report.total_bottlenecks, icon: "⚠️", color: "var(--klar-critical)" },
          { label: "Annual Cost", value: formatCurrency(report.total_annual_cost_eur), icon: "💰", color: "var(--klar-high)" },
          { label: "Avg Delay", value: `${(report.bottlenecks.reduce((s, b) => s + b.avg_delay_days, 0) / report.bottlenecks.length).toFixed(1)}d`, icon: "⏱", color: "var(--klar-medium)" },
          { label: "Confidence", value: `${Math.round(report.avg_confidence * 100)}%`, icon: "📊", color: "var(--klar-accent-light)" },
          { label: "Signals", value: report.signals_processed, icon: "📡", color: "var(--klar-success)" },
        ].map(s => (
          <div key={s.label} className="glass-card p-3 text-center">
            <div className="text-lg mb-0.5">{s.icon}</div>
            <div className="text-lg font-bold" style={{ color: s.color }}>{s.value}</div>
            <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Executive summary */}
      <div className="glass-card-elevated p-6">
        <h2 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text-secondary)" }}>EXECUTIVE SUMMARY</h2>
        <div className="text-sm leading-relaxed whitespace-pre-line" style={{ color: "var(--klar-text)" }}>
          {report.executive_summary}
        </div>
      </div>

      {/* Bottleneck details with actions */}
      <div>
        <h2 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text-secondary)" }}>BOTTLENECK ANALYSIS</h2>
        <div className="space-y-4">
          {report.bottlenecks.map((b, i) => (
            <div key={i} className="glass-card p-5" style={{ borderColor: b.severity === "critical" ? "rgba(239,68,68,0.3)" : b.severity === "high" ? "rgba(245,158,11,0.2)" : "var(--klar-border)" }}>
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                  <span className="text-lg">#{i + 1}</span>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className={`severity-${b.severity} text-[10px] font-bold px-2 py-0.5 rounded-full uppercase`}>{b.severity}</span>
                      <span className="text-[11px] font-medium px-2 py-0.5 rounded-full" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>{b.department}</span>
                    </div>
                    <h3 className="text-sm font-semibold mt-1" style={{ color: "var(--klar-text)" }}>{b.title}</h3>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold" style={{ color: b.severity === "critical" ? "var(--klar-critical)" : "var(--klar-high)" }}>
                    {formatCurrency(b.annual_cost_eur)}/yr
                  </div>
                  <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{formatDelay(b.avg_delay_days)} avg delay</div>
                </div>
              </div>

              {/* Confidence */}
              <div className="flex items-center gap-2 mb-3">
                <div className="confidence-bar flex-1">
                  <div className="confidence-bar-fill" style={{ width: `${b.confidence * 100}%` }} />
                </div>
                <span className="text-[10px] font-medium" style={{ color: "var(--klar-text-muted)" }}>{Math.round(b.confidence * 100)}% confidence</span>
              </div>

              {/* Suggested actions */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-semibold uppercase tracking-wider" style={{ color: "var(--klar-text-muted)" }}>Suggested Actions</span>
                {b.suggested_actions.map((action: string, j: number) => (
                  <div key={j} className="flex items-start gap-2 text-xs px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)", color: "var(--klar-text)" }}>
                    <span style={{ color: "var(--klar-success)" }}>→</span>
                    <span>{action}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Cost breakdown chart */}
      <div className="glass-card p-5">
        <h2 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text-secondary)" }}>COST DISTRIBUTION</h2>
        <div className="space-y-2">
          {report.bottlenecks.map((b, i) => {
            const pct = (b.annual_cost_eur / report.total_annual_cost_eur) * 100
            return (
              <div key={i} className="flex items-center gap-3">
                <span className="text-xs w-40 truncate" style={{ color: "var(--klar-text)" }}>{b.title}</span>
                <div className="flex-1 h-5 rounded overflow-hidden" style={{ background: "var(--klar-surface-3)" }}>
                  <div className="h-full rounded transition-all duration-500 flex items-center px-2" style={{
                    width: `${pct}%`,
                    background: b.severity === "critical" ? "linear-gradient(90deg, #ef4444, #f87171)" : b.severity === "high" ? "linear-gradient(90deg, #f59e0b, #fbbf24)" : "linear-gradient(90deg, #3b82f6, #60a5fa)",
                  }}>
                    <span className="text-[10px] font-bold text-white whitespace-nowrap">{formatCurrency(b.annual_cost_eur)}</span>
                  </div>
                </div>
                <span className="text-[10px] w-10 text-right" style={{ color: "var(--klar-text-muted)" }}>{pct.toFixed(0)}%</span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
