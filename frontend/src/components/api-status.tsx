"use client"

import { useEffect, useState } from "react"

interface ApiStatus {
  status: "checking" | "healthy" | "unavailable"
  version?: string
  environment?: string
  latency?: number
}

export function ApiStatusIndicator() {
  const [api, setApi] = useState<ApiStatus>({ status: "checking" })

  useEffect(() => {
    const check = async () => {
      const start = Date.now()
      try {
        const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/health`, {
          signal: AbortSignal.timeout(3000),
        })
        const data = await res.json()
        setApi({
          status: "healthy",
          version: data.version,
          environment: data.environment,
          latency: Date.now() - start,
        })
      } catch {
        setApi({ status: "unavailable", latency: Date.now() - start })
      }
    }

    check()
    const interval = setInterval(check, 30000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex items-center gap-2 text-[10px] px-2.5 py-1 rounded-md" style={{ background: "var(--klar-surface-2)" }}>
      <div
        className="w-1.5 h-1.5 rounded-full"
        style={{
          background:
            api.status === "healthy"
              ? "var(--klar-success)"
              : api.status === "checking"
                ? "var(--klar-high)"
                : "var(--klar-critical)",
        }}
      />
      <span style={{ color: "var(--klar-text-muted)" }}>
        {api.status === "healthy"
          ? `API v${api.version} · ${api.latency}ms`
          : api.status === "checking"
            ? "Checking API..."
            : "API offline · Demo mode"}
      </span>
    </div>
  )
}
