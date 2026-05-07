"use client"

import { formatCurrency } from "@/lib/utils"

const FALLBACK_REPORT = {
  version: 1,
  generated_at: new Date().toISOString(),
  total_bottlenecks: 5,
  total_annual_cost_eur: 397000,
  avg_confidence: 0.74,
  interviews_completed: 2,
  signals_processed: 10,
  executive_summary: `Klar Demo Company (85 employees) shows significant operational friction concentrated in three areas. The most critical bottleneck is the Product Feedback Loop, where customer insights take an average of 5.5 working days to reach the product team, costing an estimated €115K annually in delayed responses and lost opportunities.

The second major friction point is Legal Review, where a single-reviewer dependency creates a 4.1-day average delay for contract approvals, resulting in approximately €98K in annual costs. Combined with the Supplier Approval process (3.2 days, €78K/year), these three bottlenecks alone account for €291K — 73% of the total estimated friction cost.

Recommended priorities: (1) Implement structured feedback intake to cut Product Feedback Loop delay by 60%, (2) Create pre-approved contract templates to parallelize Legal Review, (3) Consolidate supplier checks into a unified approval dashboard. Expected total savings if all three are addressed: €180-220K annually.`,
}

export default function ReportsPage() {
  const report = FALLBACK_REPORT

  return (
    <div className="p-6 max-w-[1000px] mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Mirror Report</h1>
        <span className="text-xs" style={{ color: "var(--klar-text-muted)" }}>v{report.version} · Generated {new Date(report.generated_at).toLocaleDateString()}</span>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-4 gap-3">
        {[
          { label: "Bottlenecks", value: report.total_bottlenecks, icon: "⚠️" },
          { label: "Annual Cost", value: formatCurrency(report.total_annual_cost_eur), icon: "💰" },
          { label: "Confidence", value: `${Math.round(report.avg_confidence * 100)}%`, icon: "📊" },
          { label: "Signals", value: report.signals_processed, icon: "📡" },
        ].map(s => (
          <div key={s.label} className="glass-card p-4 text-center">
            <div className="text-xl mb-1">{s.icon}</div>
            <div className="text-xl font-bold" style={{ color: "var(--klar-text)" }}>{s.value}</div>
            <div className="text-[11px]" style={{ color: "var(--klar-text-muted)" }}>{s.label}</div>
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

      {/* Report history */}
      <div className="glass-card p-4">
        <h2 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text-secondary)" }}>REPORT HISTORY</h2>
        <div className="flex items-center gap-3 px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
          <div className="live-dot" />
          <div className="flex-1">
            <span className="text-sm font-medium" style={{ color: "var(--klar-text)" }}>Version {report.version}</span>
            <span className="text-xs ml-2" style={{ color: "var(--klar-text-muted)" }}>Current</span>
          </div>
          <span className="text-xs" style={{ color: "var(--klar-text-muted)" }}>{new Date(report.generated_at).toLocaleDateString()}</span>
        </div>
      </div>
    </div>
  )
}
