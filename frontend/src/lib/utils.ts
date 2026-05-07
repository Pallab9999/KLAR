import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(value: number): string {
  if (value >= 1000000) return `€${(value / 1000000).toFixed(1)}M`
  if (value >= 1000) return `€${Math.round(value / 1000)}K`
  return `€${Math.round(value)}`
}

export function formatDelay(days: number): string {
  if (days < 1) return `${Math.round(days * 24)}h`
  return `${days.toFixed(1)}d`
}

export function timeAgo(date: string | Date): string {
  const now = new Date()
  const past = new Date(date)
  const diffMs = now.getTime() - past.getTime()
  const diffMins = Math.floor(diffMs / 60000)
  if (diffMins < 1) return "just now"
  if (diffMins < 60) return `${diffMins}m ago`
  const diffHours = Math.floor(diffMins / 60)
  if (diffHours < 24) return `${diffHours}h ago`
  const diffDays = Math.floor(diffHours / 24)
  return `${diffDays}d ago`
}

export function getSourceIcon(source: string): string {
  const icons: Record<string, string> = {
    slack: "💬",
    gmail: "📧",
    jira: "🎫",
    gdrive: "📄",
    interview: "🎙️",
    teams: "👥",
  }
  return icons[source] || "📌"
}
