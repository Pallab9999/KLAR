"use client"

import { useState } from "react"

interface NotificationBellProps {
  unreadCount: number
  signals: Array<{ id: string; source: string; content_preview: string; occurred_at: string }>
  onMarkRead: () => void
}

const SOURCE_ICONS: Record<string, string> = {
  slack: "💬",
  jira: "🎫",
  gmail: "📧",
  gdrive: "📄",
}

export function NotificationBell({ unreadCount, signals, onMarkRead }: NotificationBellProps) {
  const [open, setOpen] = useState(false)

  const toggle = () => {
    setOpen(!open)
    if (!open && unreadCount > 0) onMarkRead()
  }

  return (
    <div className="relative">
      <button
        onClick={toggle}
        className="w-8 h-8 rounded-lg flex items-center justify-center transition-all relative"
        style={{ background: "var(--klar-surface-2)" }}
      >
        🔔
        {unreadCount > 0 && (
          <span
            className="absolute -top-1 -right-1 w-4 h-4 rounded-full text-[9px] font-bold flex items-center justify-center animate-pulse"
            style={{ background: "var(--klar-critical)", color: "white" }}
          >
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div
          className="absolute right-0 top-10 w-[340px] rounded-xl border overflow-hidden z-50 shadow-2xl"
          style={{ background: "var(--klar-surface)", borderColor: "var(--klar-border)" }}
        >
          <div
            className="px-4 py-3 border-b flex items-center justify-between"
            style={{ borderColor: "var(--klar-border)" }}
          >
            <span className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>
              Live Signals
            </span>
            <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
              {signals.length} recent
            </span>
          </div>

          <div className="max-h-[360px] overflow-y-auto">
            {signals.length === 0 ? (
              <div className="px-4 py-8 text-center">
                <p className="text-sm" style={{ color: "var(--klar-text-muted)" }}>
                  No signals yet. Connect integrations or wait for webhook events.
                </p>
              </div>
            ) : (
              signals.slice(0, 10).map((signal) => (
                <div
                  key={signal.id}
                  className="px-4 py-2.5 border-b hover:bg-white/[0.02] transition-colors"
                  style={{ borderColor: "var(--klar-border)" }}
                >
                  <div className="flex items-start gap-2">
                    <span className="text-sm mt-0.5">{SOURCE_ICONS[signal.source] || "📡"}</span>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs truncate" style={{ color: "var(--klar-text)" }}>
                        {signal.content_preview}
                      </p>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span
                          className="text-[10px] font-medium px-1.5 py-0.5 rounded"
                          style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-muted)" }}
                        >
                          {signal.source}
                        </span>
                        <span className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
                          just now
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="px-4 py-2 border-t" style={{ borderColor: "var(--klar-border)" }}>
            <button
              onClick={() => setOpen(false)}
              className="w-full text-xs font-medium py-1.5 rounded-md text-center"
              style={{ color: "var(--klar-accent-light)" }}
            >
              View All Signals →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
