"use client"

import { useState } from "react"
import { formatCurrency } from "@/lib/utils"

interface DepartmentStats {
  department: string
  bottleneck_count: number
  avg_delay_days: number
  total_annual_cost_eur: number
  avg_confidence: number
  signal_count: number
  trend: "improving" | "stable" | "worsening"
}

interface TrendPoint {
  date: string
  friction_score: number
  bottleneck_count: number
  cost_eur: number
}

const DEPARTMENTS: DepartmentStats[] = [
  { department: "Finance", bottleneck_count: 1, avg_delay_days: 11.0, total_annual_cost_eur: 245000, avg_confidence: 0.52, signal_count: 8, trend: "worsening" },
  { department: "Legal", bottleneck_count: 2, avg_delay_days: 4.8, total_annual_cost_eur: 196000, avg_confidence: 0.68, signal_count: 14, trend: "stable" },
  { department: "Procurement", bottleneck_count: 1, avg_delay_days: 7.5, total_annual_cost_eur: 156000, avg_confidence: 0.55, signal_count: 6, trend: "stable" },
  { department: "Client Success", bottleneck_count: 1, avg_delay_days: 5.0, total_annual_cost_eur: 125000, avg_confidence: 0.79, signal_count: 11, trend: "worsening" },
  { department: "Engineering", bottleneck_count: 2, avg_delay_days: 2.1, total_annual_cost_eur: 100000, avg_confidence: 0.85, signal_count: 22, trend: "improving" },
  { department: "Product", bottleneck_count: 1, avg_delay_days: 2.0, total_annual_cost_eur: 76000, avg_confidence: 0.75, signal_count: 15, trend: "improving" },
]

const TRENDS: TrendPoint[] = [
  { date: "Jan", friction_score: 0.72, bottleneck_count: 8, cost_eur: 420000 },
  { date: "Feb", friction_score: 0.68, bottleneck_count: 7, cost_eur: 395000 },
  { date: "Mar", friction_score: 0.65, bottleneck_count: 6, cost_eur: 370000 },
  { date: "Apr", friction_score: 0.61, bottleneck_count: 5, cost_eur: 340000 },
  { date: "May", friction_score: 0.58, bottleneck_count: 5, cost_eur: 310000 },
]

const TREND_ICONS = { improving: "📈", stable: "➡️", worsening: "📉" }
const TREND_COLORS = { improving: "var(--klar-success)", stable: "var(--klar-medium)", worsening: "var(--klar-critical)" }

export default function AnalyticsPage() {
  const [view, setView] = useState<"departments" | "trends" | "export">("departments")
  const totalCost = DEPARTMENTS.reduce((s, d) => s + d.total_annual_cost_eur, 0)
  const avgDelay = (DEPARTMENTS.reduce((s, d) => s + d.avg_delay_days, 0) / DEPARTMENTS.length).toFixed(1)
  const healthScore = 62

  return (
    <div className="p-6 max-w-[1200px] mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Analytics</h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--klar-text-muted)" }}>Department comparison · Friction trends · Data export</p>
        </div>
        <div className="flex gap-2">
          <button className="text-xs font-medium px-3 py-1.5 rounded-lg flex items-center gap-1" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
            📥 CSV
          </button>
          <button className="text-xs font-medium px-3 py-1.5 rounded-lg flex items-center gap-1" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
            📄 PDF
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-4 gap-3">
        {[
          { label: "Health Score", value: `${healthScore}/100`, icon: "💚", color: healthScore > 70 ? "var(--klar-success)" : healthScore > 50 ? "var(--klar-high)" : "var(--klar-critical)" },
          { label: "Total Friction Cost", value: formatCurrency(totalCost), icon: "💰", color: "var(--klar-critical)" },
          { label: "Avg Delay", value: `${avgDelay}d`, icon: "⏱", color: "var(--klar-high)" },
          { label: "Departments", value: DEPARTMENTS.length, icon: "🏢", color: "var(--klar-accent-light)" },
        ].map(k => (
          <div key={k.label} className="glass-card p-4 text-center">
            <div className="text-lg mb-1">{k.icon}</div>
            <div className="text-lg font-bold" style={{ color: k.color }}>{k.value}</div>
            <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{k.label}</div>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 p-1 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
        {[
          { id: "departments" as const, label: "Department View", icon: "🏢" },
          { id: "trends" as const, label: "Friction Trends", icon: "📊" },
          { id: "export" as const, label: "Export Data", icon: "📥" },
        ].map(tab => (
          <button key={tab.id} onClick={() => setView(tab.id)} className="flex-1 text-sm font-medium py-2 rounded-md transition-all" style={{ background: view === tab.id ? "var(--klar-accent-glow)" : "transparent", color: view === tab.id ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
            {tab.icon} {tab.label}
          </button>
        ))}
      </div>

      {/* Department Comparison */}
      {view === "departments" && (
        <div className="space-y-3">
          {/* Cost bar chart */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-4" style={{ color: "var(--klar-text-secondary)" }}>ANNUAL FRICTION COST BY DEPARTMENT</h3>
            <div className="space-y-3">
              {DEPARTMENTS.map(d => {
                const pct = (d.total_annual_cost_eur / Math.max(...DEPARTMENTS.map(x => x.total_annual_cost_eur))) * 100
                return (
                  <div key={d.department} className="flex items-center gap-3">
                    <span className="text-xs w-28 truncate font-medium" style={{ color: "var(--klar-text)" }}>{d.department}</span>
                    <div className="flex-1 h-7 rounded overflow-hidden" style={{ background: "var(--klar-surface-3)" }}>
                      <div className="h-full rounded flex items-center px-2 transition-all duration-700" style={{ width: `${pct}%`, background: d.trend === "worsening" ? "linear-gradient(90deg, #ef4444, #f87171)" : d.trend === "improving" ? "linear-gradient(90deg, #22c55e, #4ade80)" : "linear-gradient(90deg, #f59e0b, #fbbf24)" }}>
                        <span className="text-[10px] font-bold text-white whitespace-nowrap">{formatCurrency(d.total_annual_cost_eur)}</span>
                      </div>
                    </div>
                    <span className="text-sm w-6 text-center">{TREND_ICONS[d.trend]}</span>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Department cards */}
          <div className="grid grid-cols-2 gap-3">
            {DEPARTMENTS.map(d => (
              <div key={d.department} className="glass-card p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>{d.department}</h3>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full" style={{ background: TREND_COLORS[d.trend] + "20", color: TREND_COLORS[d.trend] }}>
                    {TREND_ICONS[d.trend]} {d.trend}
                  </span>
                </div>
                <div className="grid grid-cols-4 gap-2 text-center">
                  {[
                    { v: d.bottleneck_count, l: "Bottlenecks" },
                    { v: `${d.avg_delay_days}d`, l: "Avg Delay" },
                    { v: `${Math.round(d.avg_confidence * 100)}%`, l: "Confidence" },
                    { v: d.signal_count, l: "Signals" },
                  ].map(s => (
                    <div key={s.l}>
                      <div className="text-sm font-bold" style={{ color: "var(--klar-text)" }}>{s.v}</div>
                      <div className="text-[9px]" style={{ color: "var(--klar-text-muted)" }}>{s.l}</div>
                    </div>
                  ))}
                </div>
                <div className="mt-2">
                  <div className="confidence-bar">
                    <div className="confidence-bar-fill" style={{ width: `${d.avg_confidence * 100}%` }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Friction Trends */}
      {view === "trends" && (
        <div className="space-y-4">
          <div className="glass-card-elevated p-5">
            <h3 className="text-sm font-semibold mb-4" style={{ color: "var(--klar-text-secondary)" }}>FRICTION SCORE TREND (5 MONTHS)</h3>
            {/* Sparkline chart */}
            <div className="flex items-end gap-1 h-40 px-4">
              {TRENDS.map((t, i) => {
                const maxScore = Math.max(...TRENDS.map(x => x.friction_score))
                const height = (t.friction_score / maxScore) * 100
                const isLatest = i === TRENDS.length - 1
                return (
                  <div key={t.date} className="flex-1 flex flex-col items-center gap-1">
                    <span className="text-[10px] font-bold" style={{ color: isLatest ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
                      {(t.friction_score * 100).toFixed(0)}
                    </span>
                    <div className="w-full rounded-t-md transition-all duration-700" style={{
                      height: `${height}%`,
                      background: isLatest ? "linear-gradient(180deg, var(--klar-accent), var(--klar-accent-light))" : t.friction_score > 0.65 ? "linear-gradient(180deg, #ef4444, #f87171)" : t.friction_score > 0.55 ? "linear-gradient(180deg, #f59e0b, #fbbf24)" : "linear-gradient(180deg, #22c55e, #4ade80)",
                      minHeight: "20px",
                    }} />
                    <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{t.date}</span>
                  </div>
                )
              })}
            </div>
            <div className="flex items-center gap-2 mt-4 justify-center">
              <span className="text-xs" style={{ color: "var(--klar-success)" }}>↓ {((TRENDS[0].friction_score - TRENDS[TRENDS.length - 1].friction_score) * 100).toFixed(0)}% improvement over 5 months</span>
            </div>
          </div>

          {/* Cost trend */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-4" style={{ color: "var(--klar-text-secondary)" }}>COST REDUCTION TREND</h3>
            <div className="flex items-end gap-1 h-32 px-4">
              {TRENDS.map((t, i) => {
                const maxCost = Math.max(...TRENDS.map(x => x.cost_eur))
                const height = (t.cost_eur / maxCost) * 100
                return (
                  <div key={t.date} className="flex-1 flex flex-col items-center gap-1">
                    <span className="text-[10px] font-bold" style={{ color: "var(--klar-text-muted)" }}>{formatCurrency(t.cost_eur)}</span>
                    <div className="w-full rounded-t-md transition-all" style={{ height: `${height}%`, background: "linear-gradient(180deg, var(--klar-accent), rgba(99,102,241,0.3))", minHeight: "20px" }} />
                    <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{t.date}</span>
                  </div>
                )
              })}
            </div>
            <div className="flex items-center gap-2 mt-4 justify-center">
              <span className="text-xs" style={{ color: "var(--klar-success)" }}>↓ {formatCurrency(TRENDS[0].cost_eur - TRENDS[TRENDS.length - 1].cost_eur)} saved since January</span>
            </div>
          </div>

          {/* Monthly breakdown */}
          <div className="glass-card overflow-hidden">
            <div className="grid grid-cols-4 gap-0 text-[10px] font-semibold uppercase tracking-wider px-4 py-2 border-b" style={{ borderColor: "var(--klar-border)", color: "var(--klar-text-muted)" }}>
              <span>Month</span><span>Friction</span><span>Bottlenecks</span><span>Est. Cost</span>
            </div>
            {TRENDS.map(t => (
              <div key={t.date} className="grid grid-cols-4 gap-0 px-4 py-2 border-b text-xs" style={{ borderColor: "var(--klar-border)" }}>
                <span style={{ color: "var(--klar-text)" }}>{t.date}</span>
                <span style={{ color: t.friction_score > 0.65 ? "var(--klar-critical)" : t.friction_score > 0.55 ? "var(--klar-high)" : "var(--klar-success)" }}>{(t.friction_score * 100).toFixed(0)}%</span>
                <span style={{ color: "var(--klar-text)" }}>{t.bottleneck_count}</span>
                <span style={{ color: "var(--klar-text)" }}>{formatCurrency(t.cost_eur)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Export */}
      {view === "export" && (
        <div className="grid grid-cols-3 gap-4">
          {[
            { title: "Bottleneck Report", desc: "Department bottlenecks with severity, cost, and suggested actions", icon: "⚠️", format: "CSV", endpoint: "bottlenecks" },
            { title: "Signal Feed", desc: "Raw operational signals from all connected integrations", icon: "📡", format: "CSV", endpoint: "signals" },
            { title: "Process Graph", desc: "Process nodes and edges with friction scores", icon: "🗺️", format: "CSV", endpoint: "processes" },
            { title: "Mirror Report", desc: "Full executive summary with analysis and recommendations", icon: "📋", format: "PDF", endpoint: "report" },
            { title: "Compliance Audit", desc: "GDPR audit trail with all consent and data actions", icon: "🛡️", format: "CSV", endpoint: "audit" },
            { title: "Interview Summaries", desc: "AI-generated summaries from completed interviews", icon: "🎙️", format: "CSV", endpoint: "interviews" },
          ].map(exp => (
            <div key={exp.title} className="glass-card p-5">
              <div className="text-2xl mb-2">{exp.icon}</div>
              <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>{exp.title}</h3>
              <p className="text-[10px] mt-1 mb-3" style={{ color: "var(--klar-text-muted)" }}>{exp.desc}</p>
              <button className="w-full text-xs font-medium py-2 rounded-lg" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
                📥 Export {exp.format}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
