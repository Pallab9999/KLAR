"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState("")
  const [sent, setSent] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleLogin = async () => {
    if (!email.trim()) return
    setLoading(true)
    // In production: call Stytch magic link API
    // For dev mode, just redirect
    setTimeout(() => {
      setSent(true)
      setLoading(false)
    }, 1000)
  }

  const handleDevLogin = () => {
    // Dev mode bypass — skip magic link
    router.push("/dashboard")
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4" style={{ background: "var(--klar-bg)" }}>
      {/* Background gradient */}
      <div className="fixed inset-0 pointer-events-none" style={{
        background: "radial-gradient(ellipse 80% 60% at 50% 20%, rgba(99,102,241,0.08), transparent)",
      }} />

      <div className="w-full max-w-[400px] relative z-10">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-2xl flex items-center justify-center text-white font-bold text-xl" style={{ background: "linear-gradient(135deg, var(--klar-accent), #a855f7)" }}>
              K
            </div>
          </div>
          <h1 className="text-2xl font-bold" style={{ color: "var(--klar-text)" }}>Welcome to Klar</h1>
          <p className="text-sm mt-2" style={{ color: "var(--klar-text-muted)" }}>
            Organizational intelligence for European SMEs
          </p>
        </div>

        <div className="gradient-border">
          <div className="glass-card-elevated p-6 space-y-5">
            {!sent ? (
              <>
                <div>
                  <label className="text-xs font-medium mb-1.5 block" style={{ color: "var(--klar-text-secondary)" }}>
                    Work Email
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleLogin()}
                    placeholder="you@company.eu"
                    className="w-full text-sm px-4 py-3 rounded-xl border outline-none transition-all focus:border-indigo-500"
                    style={{ background: "var(--klar-surface-2)", borderColor: "var(--klar-border)", color: "var(--klar-text)" }}
                  />
                </div>

                <button
                  onClick={handleLogin}
                  disabled={!email.trim() || loading}
                  className="w-full text-sm font-semibold py-3 rounded-xl transition-all"
                  style={{
                    background: email.trim() ? "var(--klar-accent)" : "var(--klar-surface-3)",
                    color: email.trim() ? "white" : "var(--klar-text-muted)",
                    opacity: loading ? 0.7 : 1,
                  }}
                >
                  {loading ? "Sending..." : "Send Magic Link"}
                </button>

                <div className="flex items-center gap-3 text-xs" style={{ color: "var(--klar-text-muted)" }}>
                  <div className="flex-1 h-px" style={{ background: "var(--klar-border)" }} />
                  <span>OR</span>
                  <div className="flex-1 h-px" style={{ background: "var(--klar-border)" }} />
                </div>

                <button className="w-full text-sm font-medium py-3 rounded-xl border transition-all hover:border-indigo-500" style={{ background: "var(--klar-surface-2)", borderColor: "var(--klar-border)", color: "var(--klar-text-secondary)" }}>
                  🔐 Sign in with SSO
                </button>
              </>
            ) : (
              <div className="text-center py-4 space-y-3">
                <div className="text-4xl">📧</div>
                <h2 className="text-lg font-semibold" style={{ color: "var(--klar-text)" }}>Check your inbox</h2>
                <p className="text-sm" style={{ color: "var(--klar-text-muted)" }}>
                  We sent a magic link to <span className="font-medium" style={{ color: "var(--klar-text)" }}>{email}</span>
                </p>
                <button onClick={() => setSent(false)} className="text-xs" style={{ color: "var(--klar-accent-light)" }}>
                  Use a different email
                </button>
              </div>
            )}

            {/* Dev mode shortcut */}
            <div className="pt-3 border-t" style={{ borderColor: "var(--klar-border)" }}>
              <button
                onClick={handleDevLogin}
                className="w-full text-xs font-medium py-2 rounded-lg transition-all"
                style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-muted)" }}
              >
                🛠 Dev Mode — Skip Auth
              </button>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-6 text-center space-y-2">
          <div className="flex items-center justify-center gap-4 text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
            <span>🇪🇺 EU-hosted</span>
            <span>·</span>
            <span>🔒 GDPR compliant</span>
            <span>·</span>
            <span>🤖 EU AI Act</span>
          </div>
          <p className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
            © 2026 Klar Intelligence · Privacy Policy · Terms of Service
          </p>
        </div>
      </div>
    </div>
  )
}
