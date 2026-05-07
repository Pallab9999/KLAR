"use client"

import { useState, useEffect, useRef, useCallback } from "react"
import { useParams, useRouter } from "next/navigation"

// ── EU AI Act Annex III Consent Text ─────────────────────────────────────────
const CONSENT_TEXT = `TRANSPARENCY NOTICE — AI-CONDUCTED INTERVIEW

You are about to participate in an interview conducted by an AI system developed by Klar.

Key information:

1. This interview is conducted entirely by an artificial intelligence system, not a human.

2. The purpose is to understand organizational processes and identify workflow bottlenecks.

3. Your responses will be analyzed to improve organizational efficiency.

4. NO individual performance evaluation will be made based on your responses.

5. Your participation is entirely voluntary. You may decline or stop at any time without consequence.

6. Your employer will NOT be informed if you decline to participate.

7. Audio recordings are processed in real-time and deleted immediately after transcription.

8. You may request deletion of all your data at any time under GDPR Article 17.

This system is classified as high-risk under the EU AI Act (Annex III) and operates under human oversight. A human reviewer is available upon request.`

interface TranscriptEntry {
  role: "user" | "assistant"
  text: string
  timestamp: string
}

interface Extraction {
  processes: { name: string; owner_role: string; avg_delay: string }[]
  blockers: { description: string; estimated_weekly_hours: number }[]
  handoffs: { from: string; to: string; friction: string }[]
}

export default function InterviewDetailPage() {
  const params = useParams()
  const router = useRouter()
  const interviewId = params?.id as string

  const [phase, setPhase] = useState<"consent" | "session" | "complete">("consent")
  const [consentChecked, setConsentChecked] = useState(false)
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([])
  const [currentQuestion, setCurrentQuestion] = useState("")
  const [userInput, setUserInput] = useState("")
  const [exchange, setExchange] = useState(0)
  const [maxExchanges] = useState(15)
  const [isThinking, setIsThinking] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const [extractions, setExtractions] = useState<Extraction>({ processes: [], blockers: [], handoffs: [] })
  const [isRecording, setIsRecording] = useState(false)
  const [showInsights, setShowInsights] = useState(false)

  const transcriptEndRef = useRef<HTMLDivElement>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const timerRef = useRef<NodeJS.Timeout | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Auto-scroll transcript
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [transcript])

  // Timer
  useEffect(() => {
    if (phase === "session") {
      timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000)
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
  }, [phase])

  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60)
    const s = secs % 60
    return `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`
  }

  const startSession = useCallback(() => {
    setPhase("session")

    // Try WebSocket connection
    const wsUrl = `ws://localhost:8000/ws/interview/${interviewId}`
    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        switch (data.type) {
          case "question":
            setCurrentQuestion(data.text)
            setExchange(data.exchange)
            setTranscript((prev) => [...prev, { role: "assistant", text: data.text, timestamp: new Date().toISOString() }])
            setIsThinking(false)
            break
          case "transcript":
            if (data.speaker === "user") {
              setTranscript((prev) => [...prev, { role: "user", text: data.text, timestamp: new Date().toISOString() }])
            }
            break
          case "extraction":
            setExtractions((prev) => ({
              processes: [...prev.processes, ...(data.processes || [])],
              blockers: [...prev.blockers, ...(data.blockers || [])],
              handoffs: [...prev.handoffs, ...(data.handoffs || [])],
            }))
            break
          case "complete":
            setPhase("complete")
            break
        }
      }

      ws.onerror = () => {
        // Fallback to demo mode
        simulateDemoMode()
      }

      ws.onclose = () => {
        wsRef.current = null
      }
    } catch {
      simulateDemoMode()
    }
  }, [interviewId])

  const simulateDemoMode = () => {
    const q = "Thank you for joining this interview. I'd like to learn about your day-to-day work processes. Could you start by describing a typical workday for you?"
    setCurrentQuestion(q)
    setTranscript([{ role: "assistant", text: q, timestamp: new Date().toISOString() }])
  }

  const DEMO_RESPONSES = [
    { q: "That's very helpful. Can you tell me about the approval processes you encounter? What needs sign-off and how long does it typically take?", extract: { processes: [{ name: "Daily standup coordination", owner_role: "Team Lead", avg_delay: "0.5 days" }], blockers: [], handoffs: [] } },
    { q: "Interesting. When work needs to move between your team and another department, how does that handoff work? Is there a formal process?", extract: { processes: [], blockers: [{ description: "Waiting for legal review on contracts", estimated_weekly_hours: 3 }], handoffs: [] } },
    { q: "You mentioned waiting for reviews. How often does this create delays, and what do you typically do while waiting?", extract: { processes: [], blockers: [], handoffs: [{ from: "Sales", to: "Legal", friction: "No SLA, informal Slack requests" }] } },
    { q: "Are there any recurring tasks that feel unnecessarily complicated or duplicated across systems?", extract: null },
    { q: "How do you share knowledge or updates with colleagues? Are there informal channels that the official process doesn't capture?", extract: { processes: [{ name: "Informal Slack coordination", owner_role: "Various", avg_delay: "1-2 days" }], blockers: [], handoffs: [] } },
    { q: "If you could change one thing about how work flows through your team, what would it be?", extract: null },
    { q: "Thank you for sharing these insights. They're very valuable for understanding your organization's workflows. Is there anything else you'd like to mention?", extract: null },
  ]

  const sendMessage = () => {
    if (!userInput.trim()) return
    const text = userInput.trim()
    setUserInput("")

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "text", text }))
      setIsThinking(true)
    } else {
      // Demo mode
      setTranscript((prev) => [...prev, { role: "user", text, timestamp: new Date().toISOString() }])
      setIsThinking(true)
      const nextExchange = exchange + 1
      setExchange(nextExchange)

      setTimeout(() => {
        const demoIdx = Math.min(nextExchange - 1, DEMO_RESPONSES.length - 1)
        const demo = DEMO_RESPONSES[demoIdx]
        setCurrentQuestion(demo.q)
        setTranscript((prev) => [...prev, { role: "assistant", text: demo.q, timestamp: new Date().toISOString() }])
        setIsThinking(false)

        if (demo.extract) {
          setExtractions((prev) => ({
            processes: [...prev.processes, ...(demo.extract.processes || [])],
            blockers: [...prev.blockers, ...(demo.extract.blockers || [])],
            handoffs: [...prev.handoffs, ...(demo.extract.handoffs || [])],
          }))
        }

        if (nextExchange >= 7) {
          setTimeout(() => setPhase("complete"), 2000)
        }
      }, 1500 + Math.random() * 1000)
    }

    inputRef.current?.focus()
  }

  const endInterview = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "end" }))
    }
    setPhase("complete")
  }

  const totalInsights = extractions.processes.length + extractions.blockers.length + extractions.handoffs.length

  // ── CONSENT PHASE ──────────────────────────────────────────────────────────
  if (phase === "consent") {
    return (
      <div className="p-6 max-w-[700px] mx-auto space-y-6">
        <button onClick={() => router.push("/interviews")} className="text-xs font-medium flex items-center gap-1" style={{ color: "var(--klar-text-muted)" }}>
          ← Back to Interviews
        </button>

        <div className="gradient-border">
          <div className="glass-card-elevated p-6 space-y-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center text-lg" style={{ background: "var(--klar-accent-glow)" }}>
                🤖
              </div>
              <div>
                <h1 className="text-lg font-semibold" style={{ color: "var(--klar-text)" }}>AI Interview — Consent Required</h1>
                <p className="text-xs" style={{ color: "var(--klar-text-muted)" }}>EU AI Act Annex III · Transparency Notice</p>
              </div>
            </div>

            <div className="rounded-lg p-4 text-xs leading-relaxed whitespace-pre-line overflow-y-auto" style={{ background: "var(--klar-surface-2)", color: "var(--klar-text-secondary)", maxHeight: "350px" }}>
              {CONSENT_TEXT}
            </div>

            <label className="flex items-start gap-3 cursor-pointer group">
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
                className="mt-1 w-4 h-4 rounded accent-indigo-500"
              />
              <span className="text-sm" style={{ color: "var(--klar-text)" }}>
                I have read and understood the transparency notice. I voluntarily consent to participate in this AI-conducted interview.
              </span>
            </label>

            <div className="flex gap-3">
              <button
                onClick={startSession}
                disabled={!consentChecked}
                className="flex-1 text-sm font-semibold py-3 rounded-lg transition-all"
                style={{
                  background: consentChecked ? "var(--klar-accent)" : "var(--klar-surface-3)",
                  color: consentChecked ? "white" : "var(--klar-text-muted)",
                  opacity: consentChecked ? 1 : 0.5,
                  cursor: consentChecked ? "pointer" : "not-allowed",
                }}
              >
                Begin Interview
              </button>
              <button
                onClick={() => router.push("/interviews")}
                className="px-6 text-sm font-medium py-3 rounded-lg"
                style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}
              >
                Decline
              </button>
            </div>

            <p className="text-[10px] text-center" style={{ color: "var(--klar-text-muted)" }}>
              Your employer will not be informed if you decline. Consent version 1.0
            </p>
          </div>
        </div>
      </div>
    )
  }

  // ── SESSION PHASE ──────────────────────────────────────────────────────────
  if (phase === "session") {
    return (
      <div className="h-full flex flex-col">
        {/* Top bar */}
        <div className="flex items-center justify-between px-6 py-3 border-b" style={{ borderColor: "var(--klar-border)", background: "var(--klar-surface)" }}>
          <div className="flex items-center gap-3">
            <div className="live-dot" />
            <span className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>AI Interview</span>
            <span className="text-xs font-mono px-2 py-0.5 rounded" style={{ background: "var(--klar-surface-2)", color: "var(--klar-text-secondary)" }}>
              {formatTime(elapsed)}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs" style={{ color: "var(--klar-text-muted)" }}>
              Exchange {exchange}/{maxExchanges}
            </span>
            {/* Progress bar */}
            <div className="w-24 h-1.5 rounded-full overflow-hidden" style={{ background: "var(--klar-surface-3)" }}>
              <div className="h-full rounded-full transition-all duration-500" style={{ width: `${(exchange / maxExchanges) * 100}%`, background: "linear-gradient(90deg, var(--klar-accent), var(--klar-accent-light))" }} />
            </div>
            <button onClick={() => setShowInsights(!showInsights)} className="text-xs font-medium px-3 py-1.5 rounded-lg relative" style={{ background: showInsights ? "var(--klar-accent-glow)" : "var(--klar-surface-2)", color: showInsights ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
              💡 Insights
              {totalInsights > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full text-[10px] font-bold flex items-center justify-center" style={{ background: "var(--klar-accent)", color: "white" }}>
                  {totalInsights}
                </span>
              )}
            </button>
            <button onClick={endInterview} className="text-xs font-medium px-3 py-1.5 rounded-lg" style={{ background: "var(--klar-critical-bg)", color: "var(--klar-critical)" }}>
              End Interview
            </button>
          </div>
        </div>

        <div className="flex-1 flex overflow-hidden">
          {/* Chat / Transcript */}
          <div className="flex-1 flex flex-col">
            {/* Waveform visualization */}
            <div className="px-6 py-3 border-b flex items-center gap-4" style={{ borderColor: "var(--klar-border)" }}>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsRecording(!isRecording)}
                  className="w-8 h-8 rounded-full flex items-center justify-center transition-all"
                  style={{
                    background: isRecording ? "var(--klar-critical)" : "var(--klar-surface-3)",
                    boxShadow: isRecording ? "0 0 16px rgba(239,68,68,0.3)" : "none",
                  }}
                >
                  {isRecording ? "⏸" : "🎤"}
                </button>
                <span className="text-[10px] font-medium" style={{ color: "var(--klar-text-muted)" }}>
                  {isRecording ? "Recording..." : "Click to record"}
                </span>
              </div>
              {/* Waveform bars */}
              <div className="flex items-center gap-[2px] flex-1 h-8">
                {Array.from({ length: 60 }).map((_, i) => {
                  const height = isRecording
                    ? 4 + Math.random() * 24
                    : isThinking
                      ? 4 + Math.sin(Date.now() / 200 + i * 0.3) * 8
                      : 4
                  return (
                    <div key={i} className="rounded-full transition-all duration-100" style={{
                      width: "2px",
                      height: `${height}px`,
                      background: isRecording ? "var(--klar-critical)" : "var(--klar-accent)",
                      opacity: isRecording ? 0.8 : 0.3,
                    }} />
                  )
                })}
              </div>
            </div>

            {/* Transcript */}
            <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
              {transcript.map((entry, i) => (
                <div key={i} className={`flex ${entry.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-[75%] rounded-2xl px-4 py-3 ${entry.role === "user" ? "rounded-br-sm" : "rounded-bl-sm"}`} style={{
                    background: entry.role === "user" ? "var(--klar-accent)" : "var(--klar-surface-2)",
                    color: entry.role === "user" ? "white" : "var(--klar-text)",
                  }}>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[10px] font-semibold opacity-70">{entry.role === "user" ? "You" : "Klar AI"}</span>
                    </div>
                    <p className="text-sm leading-relaxed">{entry.text}</p>
                  </div>
                </div>
              ))}

              {isThinking && (
                <div className="flex justify-start">
                  <div className="rounded-2xl rounded-bl-sm px-4 py-3" style={{ background: "var(--klar-surface-2)" }}>
                    <div className="flex items-center gap-1">
                      <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: "var(--klar-accent)", animationDelay: "0ms" }} />
                      <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: "var(--klar-accent)", animationDelay: "150ms" }} />
                      <div className="w-2 h-2 rounded-full animate-bounce" style={{ background: "var(--klar-accent)", animationDelay: "300ms" }} />
                    </div>
                  </div>
                </div>
              )}

              <div ref={transcriptEndRef} />
            </div>

            {/* Input */}
            <div className="px-6 py-4 border-t" style={{ borderColor: "var(--klar-border)" }}>
              <div className="flex items-center gap-3">
                <input
                  ref={inputRef}
                  type="text"
                  value={userInput}
                  onChange={(e) => setUserInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && sendMessage()}
                  placeholder="Type your response..."
                  className="flex-1 text-sm px-4 py-3 rounded-xl outline-none border transition-all focus:border-indigo-500"
                  style={{ background: "var(--klar-surface-2)", borderColor: "var(--klar-border)", color: "var(--klar-text)" }}
                  disabled={isThinking}
                />
                <button
                  onClick={sendMessage}
                  disabled={!userInput.trim() || isThinking}
                  className="px-5 py-3 rounded-xl text-sm font-semibold transition-all"
                  style={{
                    background: userInput.trim() && !isThinking ? "var(--klar-accent)" : "var(--klar-surface-3)",
                    color: userInput.trim() && !isThinking ? "white" : "var(--klar-text-muted)",
                  }}
                >
                  Send
                </button>
              </div>
            </div>
          </div>

          {/* Insights panel */}
          {showInsights && (
            <div className="w-[320px] border-l overflow-y-auto" style={{ borderColor: "var(--klar-border)", background: "var(--klar-surface)" }}>
              <div className="p-4 border-b" style={{ borderColor: "var(--klar-border)" }}>
                <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text)" }}>Real-time Insights</h3>
                <p className="text-[10px] mt-0.5" style={{ color: "var(--klar-text-muted)" }}>Extracted during conversation</p>
              </div>

              <div className="p-4 space-y-4">
                {extractions.processes.length > 0 && (
                  <div>
                    <h4 className="text-[11px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--klar-accent-light)" }}>Processes</h4>
                    {extractions.processes.map((p, i) => (
                      <div key={i} className="mb-2 p-2.5 rounded-lg text-xs" style={{ background: "var(--klar-surface-2)" }}>
                        <div className="font-medium" style={{ color: "var(--klar-text)" }}>{p.name}</div>
                        <div style={{ color: "var(--klar-text-muted)" }}>{p.owner_role} · {p.avg_delay}</div>
                      </div>
                    ))}
                  </div>
                )}

                {extractions.blockers.length > 0 && (
                  <div>
                    <h4 className="text-[11px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--klar-critical)" }}>Blockers</h4>
                    {extractions.blockers.map((b, i) => (
                      <div key={i} className="mb-2 p-2.5 rounded-lg text-xs" style={{ background: "var(--klar-critical-bg)" }}>
                        <div className="font-medium" style={{ color: "var(--klar-text)" }}>{b.description}</div>
                        <div style={{ color: "var(--klar-text-muted)" }}>~{b.estimated_weekly_hours}h/week lost</div>
                      </div>
                    ))}
                  </div>
                )}

                {extractions.handoffs.length > 0 && (
                  <div>
                    <h4 className="text-[11px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--klar-high)" }}>Handoffs</h4>
                    {extractions.handoffs.map((h, i) => (
                      <div key={i} className="mb-2 p-2.5 rounded-lg text-xs" style={{ background: "var(--klar-high-bg)" }}>
                        <div className="font-medium" style={{ color: "var(--klar-text)" }}>{h.from} → {h.to}</div>
                        <div style={{ color: "var(--klar-text-muted)" }}>{h.friction}</div>
                      </div>
                    ))}
                  </div>
                )}

                {totalInsights === 0 && (
                  <p className="text-xs text-center py-8" style={{ color: "var(--klar-text-muted)" }}>
                    Insights will appear here as you share about your work processes.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    )
  }

  // ── COMPLETE PHASE ─────────────────────────────────────────────────────────
  return (
    <div className="p-6 max-w-[700px] mx-auto space-y-6">
      <div className="glass-card-elevated p-8 text-center space-y-5">
        <div className="text-5xl mb-2">✅</div>
        <h1 className="text-xl font-semibold" style={{ color: "var(--klar-text)" }}>Interview Complete</h1>
        <p className="text-sm" style={{ color: "var(--klar-text-secondary)" }}>
          Thank you for your time. Your insights will help improve organizational processes.
        </p>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-3 mt-4">
          <div className="p-3 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
            <div className="text-lg font-bold" style={{ color: "var(--klar-text)" }}>{formatTime(elapsed)}</div>
            <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>Duration</div>
          </div>
          <div className="p-3 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
            <div className="text-lg font-bold" style={{ color: "var(--klar-text)" }}>{exchange}</div>
            <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>Exchanges</div>
          </div>
          <div className="p-3 rounded-lg" style={{ background: "var(--klar-surface-2)" }}>
            <div className="text-lg font-bold" style={{ color: "var(--klar-text)" }}>{totalInsights}</div>
            <div className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>Insights</div>
          </div>
        </div>

        {/* Extracted insights summary */}
        {totalInsights > 0 && (
          <div className="text-left mt-4 space-y-2">
            <h3 className="text-sm font-semibold" style={{ color: "var(--klar-text-secondary)" }}>Key Findings</h3>
            {extractions.processes.map((p, i) => (
              <div key={`p-${i}`} className="text-xs px-3 py-2 rounded-lg" style={{ background: "var(--klar-accent-glow)", color: "var(--klar-accent-light)" }}>
                📋 Process: {p.name} ({p.owner_role})
              </div>
            ))}
            {extractions.blockers.map((b, i) => (
              <div key={`b-${i}`} className="text-xs px-3 py-2 rounded-lg" style={{ background: "var(--klar-critical-bg)", color: "var(--klar-critical)" }}>
                ⚠️ Blocker: {b.description}
              </div>
            ))}
            {extractions.handoffs.map((h, i) => (
              <div key={`h-${i}`} className="text-xs px-3 py-2 rounded-lg" style={{ background: "var(--klar-high-bg)", color: "var(--klar-high)" }}>
                🔄 Handoff: {h.from} → {h.to}
              </div>
            ))}
          </div>
        )}

        <div className="flex gap-3 mt-4">
          <button onClick={() => router.push("/interviews")} className="flex-1 text-sm font-medium py-3 rounded-lg" style={{ background: "var(--klar-accent)", color: "white" }}>
            Back to Interviews
          </button>
          <button onClick={() => router.push("/mirror-map")} className="flex-1 text-sm font-medium py-3 rounded-lg" style={{ background: "var(--klar-surface-3)", color: "var(--klar-text-secondary)" }}>
            View Mirror Map
          </button>
        </div>

        <p className="text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
          Audio recordings have been automatically deleted. Your data is protected under GDPR Article 17.
        </p>
      </div>
    </div>
  )
}
