"use client"

import { useState } from "react"
import { formatDelay, timeAgo } from "@/lib/utils"

const FALLBACK_INTERVIEWS = [
  { id: "1", status: "completed", scheduled_at: new Date(Date.now() - 5 * 86400000).toISOString(), completed_at: new Date(Date.now() - 5 * 86400000 + 22 * 60000).toISOString(), duration_sec: 1320, focus_areas: ["Legal review process", "Contract approval workflow"], ai_summary: "Legal review relies heavily on single counsel. Contracts queue 4+ days." },
  { id: "2", status: "completed", scheduled_at: new Date(Date.now() - 3 * 86400000).toISOString(), completed_at: new Date(Date.now() - 3 * 86400000 + 18 * 60000).toISOString(), duration_sec: 1080, focus_areas: ["Supplier approval", "Procurement workflow"], ai_summary: "Procurement checks 3 separate systems per vendor. 30% time on duplicate entry." },
  { id: "3", status: "scheduled", scheduled_at: new Date(Date.now() + 2 * 86400000).toISOString(), focus_areas: ["Product feedback loop", "Support escalation"], ai_summary: null },
]

export default function InterviewsPage() {
  const [interviews] = useState(FALLBACK_INTERVIEWS)

  return (
    <div className="p-6 max-w-[1200px] mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Interviews</h1>
        <button className="text-sm font-medium px-4 py-2 rounded-lg transition-all" style={{ background: "var(--klar-accent)", color: "white" }}>
          + Schedule Interview
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "Completed", value: interviews.filter(i => i.status === "completed").length, icon: "✅" },
          { label: "Scheduled", value: interviews.filter(i => i.status === "scheduled").length, icon: "📅" },
          { label: "Total Insights", value: interviews.filter(i => i.ai_summary).length, icon: "💡" },
        ].map(s => (
          <div key={s.label} className="glass-card p-4 text-center">
            <div className="text-2xl mb-1">{s.icon}</div>
            <div className="text-2xl font-bold" style={{ color: "var(--klar-text)" }}>{s.value}</div>
            <div className="text-xs" style={{ color: "var(--klar-text-muted)" }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Interview list */}
      <div className="space-y-3">
        {interviews.map(iv => (
          <div key={iv.id} className="glass-card p-5 hover:border-opacity-60 transition-all cursor-pointer group">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider ${iv.status === "completed" ? "severity-low" : "severity-medium"}`}>
                    {iv.status}
                  </span>
                  {iv.duration_sec && (
                    <span className="text-xs" style={{ color: "var(--klar-text-muted)" }}>
                      {Math.round(iv.duration_sec / 60)} min
                    </span>
                  )}
                </div>

                <div className="flex gap-1.5 mb-2 flex-wrap">
                  {iv.focus_areas?.map(f => (
                    <span key={f} className="text-[11px] px-2.5 py-0.5 rounded-full" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
                      {f}
                    </span>
                  ))}
                </div>

                {iv.ai_summary && (
                  <p className="text-xs leading-relaxed" style={{ color: "var(--klar-text-secondary)" }}>{iv.ai_summary}</p>
                )}

                <div className="mt-2 text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
                  {iv.status === "completed" ? `Completed ${timeAgo(iv.completed_at!)}` : `Scheduled for ${new Date(iv.scheduled_at).toLocaleDateString()}`}
                </div>
              </div>

              <button className="text-xs font-medium px-3 py-1.5 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
                {iv.status === "scheduled" ? "Start →" : "View →"}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
