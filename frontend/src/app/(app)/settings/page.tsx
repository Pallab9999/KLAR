"use client"

import { useState } from "react"

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<"team" | "compliance" | "general">("general")

  const tabs = [
    { id: "general" as const, label: "General", icon: "⚙️" },
    { id: "team" as const, label: "Team", icon: "👥" },
    { id: "compliance" as const, label: "Compliance", icon: "🛡️" },
  ]

  return (
    <div className="p-6 max-w-[900px] mx-auto space-y-6">
      <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Settings</h1>

      {/* Tab bar */}
      <div className="flex gap-1 p-1 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className="flex-1 text-sm font-medium py-2 rounded-md transition-all"
            style={{
              background: activeTab === tab.id ? "var(--klar-accent-glow)" : "transparent",
              color: activeTab === tab.id ? "var(--klar-accent-light)" : "var(--klar-text-muted)",
            }}
          >
            {tab.icon} {tab.label}
          </button>
        ))}
      </div>

      {/* General */}
      {activeTab === "general" && (
        <div className="space-y-4">
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>Organisation</h3>
            <div className="grid gap-3">
              <div>
                <label className="text-xs mb-1 block" style={{ color: "var(--klar-text-muted)" }}>Name</label>
                <input type="text" defaultValue="Klar Demo Company" className="w-full text-sm px-3 py-2 rounded-lg border outline-none" style={{ background: "var(--klar-surface-2)", borderColor: "var(--klar-border)", color: "var(--klar-text)" }} />
              </div>
              <div>
                <label className="text-xs mb-1 block" style={{ color: "var(--klar-text-muted)" }}>Employees</label>
                <input type="number" defaultValue={85} className="w-full text-sm px-3 py-2 rounded-lg border outline-none" style={{ background: "var(--klar-surface-2)", borderColor: "var(--klar-border)", color: "var(--klar-text)" }} />
              </div>
              <div>
                <label className="text-xs mb-1 block" style={{ color: "var(--klar-text-muted)" }}>Data Region</label>
                <div className="text-sm px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)", color: "var(--klar-text-secondary)" }}>🇪🇺 eu-west (Frankfurt)</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Team */}
      {activeTab === "team" && (
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>Team Members</h3>
            <button className="text-xs font-medium px-3 py-1.5 rounded-lg" style={{ background: "var(--klar-accent)", color: "white" }}>
              + Invite Member
            </button>
          </div>
          <div className="space-y-2">
            {[{ name: "Dev User", email: "dev@klar.test", role: "owner" }].map(user => (
              <div key={user.email} className="flex items-center gap-3 px-3 py-3 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
                <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
                  {user.name.split(" ").map(n => n[0]).join("")}
                </div>
                <div className="flex-1">
                  <div className="text-sm font-medium" style={{ color: "var(--klar-text)" }}>{user.name}</div>
                  <div className="text-xs" style={{ color: "var(--klar-text-muted)" }}>{user.email}</div>
                </div>
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full uppercase severity-low">{user.role}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Compliance */}
      {activeTab === "compliance" && (
        <div className="space-y-4">
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>GDPR Compliance</h3>
            <div className="space-y-3">
              {[
                { label: "Data Processing Agreement", status: "Signed", ok: true },
                { label: "EU AI Act Consent", status: "Recorded", ok: true },
                { label: "Data Region", status: "EU-West", ok: true },
              ].map(item => (
                <div key={item.label} className="flex items-center justify-between px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
                  <span className="text-sm" style={{ color: "var(--klar-text)" }}>{item.label}</span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full uppercase severity-low">{item.status}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>Data Rights</h3>
            <div className="flex gap-2 flex-wrap">
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
                📦 Export My Data
              </button>
              <button className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-critical-bg)", color: "var(--klar-critical)" }}>
                🗑️ Delete My Data
              </button>
            </div>
          </div>

          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold mb-3" style={{ color: "var(--klar-text)" }}>Audit Log</h3>
            <p className="text-xs" style={{ color: "var(--klar-text-muted)" }}>All consent changes, data exports, and deletions are logged and immutable.</p>
          </div>
        </div>
      )}
    </div>
  )
}
