"use client"

import { useState } from "react"

const INTEGRATIONS = [
  { provider: "slack", name: "Slack", icon: "💬", description: "Messages, threads, and channel activity", status: "active", last_synced: "2 hours ago" },
  { provider: "gmail", name: "Gmail", icon: "📧", description: "Email threads and metadata (no body content)", status: "active", last_synced: "3 hours ago" },
  { provider: "jira", name: "Jira", icon: "🎫", description: "Issues, comments, status changes", status: "pending", last_synced: null },
  { provider: "gdrive", name: "Google Drive", icon: "📄", description: "Document metadata and activity logs", status: "pending", last_synced: null },
]

export default function ConnectPage() {
  const [integrations] = useState(INTEGRATIONS)

  return (
    <div className="p-6 max-w-[900px] mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Connect Data Sources</h1>
        <p className="text-sm mt-1" style={{ color: "var(--klar-text-muted)" }}>
          Link your organization's tools to begin collecting operational signals for analysis.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {integrations.map(int => (
          <div key={int.provider} className="glass-card p-5 hover:border-opacity-60 transition-all">
            <div className="flex items-start gap-3">
              <span className="text-3xl">{int.icon}</span>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>{int.name}</h3>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase ${int.status === "active" ? "severity-low" : "severity-medium"}`}>
                    {int.status}
                  </span>
                </div>
                <p className="text-xs mt-1 mb-3" style={{ color: "var(--klar-text-muted)" }}>{int.description}</p>
                {int.last_synced && (
                  <p className="text-[10px] mb-2" style={{ color: "var(--klar-text-muted)" }}>Last synced: {int.last_synced}</p>
                )}
                <button
                  className="text-xs font-medium px-3 py-1.5 rounded-lg transition-all"
                  style={{
                    background: int.status === "active" ? "var(--klar-surface-3)" : "var(--klar-accent)",
                    color: int.status === "active" ? "var(--klar-text-secondary)" : "white",
                  }}
                >
                  {int.status === "active" ? "Manage" : "Connect"}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Privacy notice */}
      <div className="glass-card p-4" style={{ borderColor: "rgba(99,102,241,0.2)" }}>
        <div className="flex items-start gap-3">
          <span className="text-lg">🔒</span>
          <div>
            <h3 className="text-sm font-semibold mb-1" style={{ color: "var(--klar-text)" }}>Privacy & Data Handling</h3>
            <p className="text-xs leading-relaxed" style={{ color: "var(--klar-text-muted)" }}>
              All data is processed within the EU (eu-west region). PII is automatically stripped and pseudonymised before analysis.
              OAuth tokens are encrypted at rest. You can revoke access at any time.
              Klar is fully GDPR and EU AI Act compliant.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
