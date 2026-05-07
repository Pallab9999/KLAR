"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { cn } from "@/lib/utils"
import { ApiStatusIndicator } from "@/components/api-status"
import { ErrorBoundary } from "@/components/error-boundary"
import { NotificationBell } from "@/components/notification-bell"
import { useSignalStream } from "@/hooks/use-signal-stream"
import { GuidedTour } from "@/components/guided-tour"
import { ChatCopilot } from "@/components/chat-copilot"
import { useState } from "react"

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: "📊", tourClass: "tour-nav-dashboard" },
  { href: "/analytics", label: "Analytics", icon: "📈", tourClass: "tour-nav-analytics" },
  { href: "/mirror-map", label: "Mirror Map", icon: "🗺️", tourClass: "tour-nav-mirror-map" },
  { href: "/interviews", label: "Interviews", icon: "🎙️", tourClass: "tour-nav-interviews" },
  { href: "/reports", label: "Reports", icon: "📋", tourClass: "tour-nav-reports" },
  { href: "/connect", label: "Integrations", icon: "🔗" },
  { href: "/compliance", label: "Compliance", icon: "🛡️", tourClass: "tour-nav-compliance" },
  { href: "/settings", label: "Settings", icon: "⚙️" },
]

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const { signals, unreadCount, markRead } = useSignalStream()
  const [demoMode, setDemoMode] = useState(true)

  return (
    <div className="flex h-screen overflow-hidden">
      <GuidedTour />
      <ChatCopilot />
      {/* Sidebar */}
      <aside className="w-[240px] flex-shrink-0 border-r flex flex-col" style={{ background: "var(--klar-surface)", borderColor: "var(--klar-border)" }}>
        {/* Logo */}
        <div className="h-16 flex items-center px-5 border-b" style={{ borderColor: "var(--klar-border)" }}>
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center text-white font-bold text-sm" style={{ background: "linear-gradient(135deg, var(--klar-accent), #a855f7)" }}>
              K
            </div>
            <span className="text-lg font-semibold tracking-tight" style={{ color: "var(--klar-text)" }}>klar</span>
            <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-full" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
              BETA
            </span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-3 px-3 space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname.startsWith(item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200",
                  item.tourClass,
                  isActive
                    ? "text-white"
                    : "hover:text-white"
                )}
                style={{
                  color: isActive ? "var(--klar-text)" : "var(--klar-text-muted)",
                  background: isActive ? "var(--klar-accent-glow)" : "transparent",
                  borderLeft: isActive ? "2px solid var(--klar-accent)" : "2px solid transparent",
                }}
              >
                <span className="text-base">{item.icon}</span>
                {item.label}
              </Link>
            )
          })}
        </nav>

        {/* Demo Mode Toggle */}
        <div className="px-4 py-2 border-t" style={{ borderColor: "var(--klar-border)" }}>
          <label className="flex items-center justify-between cursor-pointer">
            <span className="text-xs text-white/70">Demo Data</span>
            <div className="relative">
              <input type="checkbox" className="sr-only" checked={demoMode} onChange={() => setDemoMode(!demoMode)} />
              <div className={`block w-8 h-5 rounded-full transition-colors ${demoMode ? 'bg-indigo-500' : 'bg-gray-600'}`}></div>
              <div className={`absolute left-1 top-1 bg-white w-3 h-3 rounded-full transition-transform ${demoMode ? 'translate-x-3' : ''}`}></div>
            </div>
          </label>
        </div>

        {/* API Status & Notifications */}
        <div className="px-3 py-2 flex items-center justify-between border-t" style={{ borderColor: "var(--klar-border)" }}>
          <ApiStatusIndicator />
          <NotificationBell unreadCount={unreadCount} signals={signals} onMarkRead={markRead} />
        </div>

        {/* User */}
        <div className="p-3 border-t" style={{ borderColor: "var(--klar-border)" }}>
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
            <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
              DU
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-sm font-medium truncate" style={{ color: "var(--klar-text)" }}>Dev User</div>
              <div className="text-xs truncate" style={{ color: "var(--klar-text-muted)" }}>Klar Demo Company</div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto" style={{ background: "var(--klar-bg)" }}>
        <ErrorBoundary>
          {children}
        </ErrorBoundary>
      </main>
    </div>
  )
}
