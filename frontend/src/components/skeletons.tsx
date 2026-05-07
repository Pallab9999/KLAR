"use client"

export function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="glass-card p-4 space-y-3 animate-pulse">
      <div className="flex items-center gap-2">
        <div className="w-16 h-4 rounded-full" style={{ background: "var(--klar-surface-3)" }} />
        <div className="w-20 h-4 rounded-full" style={{ background: "var(--klar-surface-3)" }} />
      </div>
      <div className="w-3/4 h-4 rounded" style={{ background: "var(--klar-surface-3)" }} />
      {Array.from({ length: lines - 1 }).map((_, i) => (
        <div key={i} className="h-3 rounded" style={{ background: "var(--klar-surface-3)", width: `${60 + Math.random() * 30}%` }} />
      ))}
      <div className="confidence-bar">
        <div className="confidence-bar-fill" style={{ width: "0%" }} />
      </div>
    </div>
  )
}

export function SkeletonKPI() {
  return (
    <div className="kpi-chip animate-pulse">
      <div className="w-3 h-3 rounded-full" style={{ background: "var(--klar-surface-3)" }} />
      <div className="w-12 h-3 rounded" style={{ background: "var(--klar-surface-3)" }} />
      <div className="w-16 h-3 rounded" style={{ background: "var(--klar-surface-3)" }} />
    </div>
  )
}

export function SkeletonSignal() {
  return (
    <div className="flex items-start gap-3 px-4 py-3 border-b animate-pulse" style={{ borderColor: "var(--klar-border)" }}>
      <div className="w-8 h-8 rounded-full" style={{ background: "var(--klar-surface-3)" }} />
      <div className="flex-1 space-y-2">
        <div className="h-3 rounded" style={{ background: "var(--klar-surface-3)", width: "85%" }} />
        <div className="h-3 rounded" style={{ background: "var(--klar-surface-3)", width: "60%" }} />
        <div className="flex gap-2">
          <div className="w-16 h-2 rounded" style={{ background: "var(--klar-surface-3)" }} />
          <div className="w-12 h-2 rounded" style={{ background: "var(--klar-surface-3)" }} />
        </div>
      </div>
    </div>
  )
}

export function SkeletonPage() {
  return (
    <div className="p-6 max-w-[1600px] mx-auto space-y-6 animate-pulse">
      {/* Header skeleton */}
      <div className="flex items-center gap-3">
        <div className="w-32 h-7 rounded" style={{ background: "var(--klar-surface-3)" }} />
        <div className="flex gap-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonKPI key={i} />
          ))}
        </div>
      </div>

      {/* Cards skeleton */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className="lg:col-span-3 space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <SkeletonCard key={i} lines={3} />
          ))}
        </div>
        <div className="lg:col-span-2">
          <div className="glass-card overflow-hidden">
            <div className="p-3 border-b" style={{ borderColor: "var(--klar-border)" }}>
              <div className="w-24 h-4 rounded" style={{ background: "var(--klar-surface-3)" }} />
            </div>
            {Array.from({ length: 5 }).map((_, i) => (
              <SkeletonSignal key={i} />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
