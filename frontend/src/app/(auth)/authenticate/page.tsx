"use client"

import { Suspense, useEffect, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"

function AuthenticateContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [status, setStatus] = useState<"verifying" | "success" | "error">("verifying")

  useEffect(() => {
    const token = searchParams.get("token")

    if (!token) {
      setStatus("error")
      return
    }

    // In production: exchange token with Stytch
    // For dev mode, just simulate success
    setTimeout(() => {
      setStatus("success")
      setTimeout(() => router.push("/dashboard"), 1000)
    }, 1500)
  }, [searchParams, router])

  return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--klar-bg)" }}>
      <div className="text-center space-y-4">
        {status === "verifying" && (
          <>
            <div className="w-12 h-12 border-2 border-t-transparent rounded-full animate-spin mx-auto" style={{ borderColor: "var(--klar-accent)", borderTopColor: "transparent" }} />
            <p className="text-sm" style={{ color: "var(--klar-text-secondary)" }}>Verifying your login...</p>
          </>
        )}
        {status === "success" && (
          <>
            <div className="text-4xl">✅</div>
            <p className="text-sm font-medium" style={{ color: "var(--klar-text)" }}>Login successful! Redirecting...</p>
          </>
        )}
        {status === "error" && (
          <>
            <div className="text-4xl">❌</div>
            <p className="text-sm" style={{ color: "var(--klar-critical)" }}>Authentication failed</p>
            <button onClick={() => router.push("/login")} className="text-xs font-medium px-4 py-2 rounded-lg" style={{ background: "var(--klar-accent)", color: "white" }}>
              Try Again
            </button>
          </>
        )}
      </div>
    </div>
  )
}

export default function AuthenticatePage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--klar-bg)" }}>
        <div className="w-12 h-12 border-2 border-t-transparent rounded-full animate-spin" style={{ borderColor: "var(--klar-accent)", borderTopColor: "transparent" }} />
      </div>
    }>
      <AuthenticateContent />
    </Suspense>
  )
}
