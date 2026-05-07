"use client"

import { useState } from "react"
import { timeAgo } from "@/lib/utils"

const FALLBACK_LOG = [
  { id: "1", action: "consent_given", details: { consent_type: "interview_ai_act_annex_iii", version: "1.0" }, performed_at: new Date(Date.now() - 5 * 86400000).toISOString(), user_email: "dev@klar.test" },
  { id: "2", action: "consent_given", details: { consent_type: "interview_ai_act_annex_iii", version: "1.0" }, performed_at: new Date(Date.now() - 3 * 86400000).toISOString(), user_email: "dev@klar.test" },
  { id: "3", action: "data_export", details: { signals_count: 10, interviews_count: 2 }, performed_at: new Date(Date.now() - 1 * 86400000).toISOString(), user_email: "dev@klar.test" },
  { id: "4", action: "interview_declined", details: { interview_id: "abc-123" }, performed_at: new Date(Date.now() - 2 * 86400000).toISOString(), user_email: "employee@klar.test" },
  { id: "5", action: "consent_given", details: { consent_type: "gdpr_processing" }, performed_at: new Date(Date.now() - 10 * 86400000).toISOString(), user_email: "admin@klar.test" },
]

const ACTION_META: Record<string, { label: string; icon: string; color: string }> = {
  consent_given: { label: "Consent Recorded", icon: "✅", color: "var(--klar-success)" },
  consent_withdrawn: { label: "Consent Withdrawn", icon: "🚫", color: "var(--klar-critical)" },
  data_export: { label: "Data Exported", icon: "📦", color: "var(--klar-medium)" },
  data_deletion: { label: "Data Deleted", icon: "🗑️", color: "var(--klar-critical)" },
  interview_declined: { label: "Interview Declined", icon: "🤐", color: "var(--klar-high)" },
}

export default function CompliancePage() {
  const [log] = useState(FALLBACK_LOG)
  const [activeTab, setActiveTab] = useState<"overview" | "audit" | "dpa">("overview")

  return (
    <div className="p-6 max-w-[1000px] mx-auto space-y-6">
      <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Compliance Center</h1>

      {/* Tabs */}
      <div className="flex gap-1 p-1 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
        {[
          { id: "overview" as const, label: "Overview", icon: "🛡️" },
          { id: "audit" as const, label: "Audit Log", icon: "📜" },
          { id: "dpa" as const, label: "DPA & Policies", icon: "📋" },
        ].map(tab => (
          <button key={tab.id} onClick={() => setActiveTab(tab.id)} className="flex-1 text-sm font-medium py-2 rounded-md transition-all" style={{ background: activeTab === tab.id ? "var(--klar-accent-glow)" : "transparent", color: activeTab === tab.id ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
            {tab.icon} {tab.label}
          </button>
        ))}
      </div>

      {/* Overview */}
      {activeTab === "overview" && (
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            {[
              { label: "GDPR Status", value: "Compliant", icon: "🇪🇺", ok: true },
              { label: "EU AI Act", value: "Compliant", icon: "🤖", ok: true },
              { label: "Data Region", value: "EU-West (Frankfurt)", icon: "📍", ok: true },
            ].map(s => (
              <div key={s.label} className="glass-card p-4 text-center">
                <div className="text-xl mb-1">{s.icon}</div>
                <div className="text-sm font-bold" style={{ color: s.ok ? "var(--klar-success)" : "var(--klar-critical)" }}>{s.value}</div>
                <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>{s.label}</div>
              </div>
            ))}
          </div>

          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>Compliance Checklist</h3>
            <div className="space-y-2">
              {[
                { label: "Data Processing Agreement signed", done: true },
                { label: "EU AI Act Annex III transparency notice configured", done: true },
                { label: "Interview consent flow active", done: true },
                { label: "PII pseudonymisation enabled", done: true },
                { label: "Data retention policy configured (90 days)", done: true },
                { label: "Right to erasure endpoint active", done: true },
                { label: "Audit logging enabled", done: true },
                { label: "Human oversight contact configured", done: false },
              ].map(item => (
                <div key={item.label} className="flex items-center gap-3 px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
                  <span className={`text-sm ${item.done ? "" : "opacity-40"}`}>{item.done ? "✅" : "⬜"}</span>
                  <span className="text-xs" style={{ color: item.done ? "var(--klar-text)" : "var(--klar-text-muted)" }}>{item.label}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>Data Rights</h3>
            <p className="text-xs mb-3" style={{ color: "var(--klar-text-muted)" }}>
              Manage data subject rights under GDPR Articles 15-22.
            </p>
            <div className="flex gap-2 flex-wrap">
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>📋 Subject Access Request</button>
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>📦 Data Portability Export</button>
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-critical-bg)", color: "var(--klar-critical)" }}>🗑️ Right to Erasure</button>
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>✋ Withdraw Consent</button>
            </div>
          </div>
        </div>
      )}

      {/* Audit Log */}
      {activeTab === "audit" && (
        <div className="glass-card overflow-hidden">
          <div className="p-3 border-b flex items-center justify-between" style={{ borderColor: "var(--klar-border)" }}>
            <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>GDPR Audit Trail</h3>
            <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>Immutable log of all consent and data actions</span>
          </div>
          <div className="divide-y" style={{ borderColor: "var(--klar-border)" }}>
            {log.map(entry => {
              const meta = ACTION_META[entry.action] || { label: entry.action, icon: "📌", color: "var(--klar-text)" }
              return (
                <div key={entry.id} className="px-4 py-3 flex items-center gap-3 hover:bg-white/[0.02] transition-colors" style={{ borderColor: "var(--klar-border)" }}>
                  <span className="text-lg">{meta.icon}</span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold" style={{ color: meta.color }}>{meta.label}</span>
                    </div>
                    <div className="text-[10px] mt-0.5" style={{ color: "var(--klar-text-muted)" }}>
                      {entry.user_email} · {entry.details ? JSON.stringify(entry.details) : "—"}
                    </div>
                  </div>
                  <span className="text-[10px] whitespace-nowrap" style={{ color: "var(--klar-text-muted)" }}>{timeAgo(entry.performed_at)}</span>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* DPA & Policies */}
      {activeTab === "dpa" && (
        <div className="space-y-4">
          {[
            { title: "Data Processing Agreement (DPA)", status: "Signed", date: "2026-01-15", desc: "Standard contractual clauses for EU data processing under GDPR Article 28." },
            { title: "AI System Risk Assessment", status: "Completed", date: "2026-02-01", desc: "EU AI Act Annex III high-risk system assessment for the interview AI module." },
            { title: "Privacy Impact Assessment (DPIA)", status: "Completed", date: "2026-01-20", desc: "Data protection impact assessment covering all processing activities." },
            { title: "Sub-processor List", status: "Current", date: "2026-03-01", desc: "OpenAI (embeddings), Anthropic (analysis), Supabase (database). All EU data processing agreements in place." },
          ].map(doc => (
            <div key={doc.title} className="glass-card p-5">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>{doc.title}</h3>
                  <p className="text-xs mt-1" style={{ color: "var(--klar-text-muted)" }}>{doc.desc}</p>
                </div>
                <div className="text-right">
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full severity-low">{doc.status}</span>
                  <div className="text-[10px] mt-1" style={{ color: "var(--klar-text-muted)" }}>{doc.date}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
