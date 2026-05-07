"use client"

import { useState, useRef, useEffect } from "react"

export function ChatCopilot() {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState("")
  const [messages, setMessages] = useState<{ role: "user" | "ai"; content: string }[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim() || isLoading) return

    const userQuery = query
    setQuery("")
    setMessages((prev) => [...prev, { role: "user", content: userQuery }])
    setIsLoading(true)

    try {
      setMessages((prev) => [...prev, { role: "ai", content: "" }])
      
      const res = await fetch(`/api/v1/reports/chat/stream?query=${encodeURIComponent(userQuery)}`, {
        headers: {
          "Authorization": `Bearer dev-test-token`
        }
      })
      
      if (!res.body) throw new Error("No response body")
      
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        const chunk = decoder.decode(value)
        setMessages((prev) => {
          const newMessages = [...prev]
          newMessages[newMessages.length - 1].content += chunk
          return newMessages
        })
      }
    } catch (error) {
      setMessages((prev) => {
        const newMessages = [...prev]
        newMessages[newMessages.length - 1].content = "Sorry, I encountered an error connecting to the KLAR brain."
        return newMessages
      })
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <>
      {/* Floating Action Button */}
      <button
        onClick={() => setOpen(true)}
        className="fixed bottom-6 right-6 w-14 h-14 rounded-full shadow-2xl flex items-center justify-center transition-transform hover:scale-105 z-50"
        style={{ background: "var(--klar-accent-glow)", border: "1px solid var(--klar-accent-light)" }}
      >
        <span className="text-2xl">✨</span>
      </button>

      {/* Chat Window */}
      {open && (
        <div 
          className="fixed bottom-24 right-6 w-[400px] h-[600px] rounded-2xl shadow-2xl flex flex-col overflow-hidden z-50 border"
          style={{ background: "var(--klar-surface)", borderColor: "var(--klar-border)" }}
        >
          {/* Header */}
          <div className="p-4 border-b flex justify-between items-center" style={{ borderColor: "var(--klar-border)", background: "var(--klar-surface-2)" }}>
            <div className="flex items-center gap-2">
              <span className="text-xl">✨</span>
              <h3 className="font-semibold text-white">KLAR Copilot</h3>
            </div>
            <button onClick={() => setOpen(false)} className="text-white/50 hover:text-white">✕</button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center text-white/50 mt-10 text-sm">
                Ask me anything about your organization's workflows, bottlenecks, or recent signals.
              </div>
            )}
            
            {messages.map((msg, i) => (
              <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                <div 
                  className={`max-w-[85%] rounded-xl px-4 py-2 text-sm leading-relaxed whitespace-pre-wrap ${
                    msg.role === "user" 
                      ? "text-white" 
                      : "text-white/90"
                  }`}
                  style={{ 
                    background: msg.role === "user" ? "var(--klar-accent-glow)" : "var(--klar-surface-3)",
                    border: msg.role === "ai" ? "1px solid var(--klar-border)" : "none"
                  }}
                >
                  {msg.content}
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t" style={{ borderColor: "var(--klar-border)", background: "var(--klar-surface-2)" }}>
            <form onSubmit={handleSubmit} className="flex gap-2">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask KLAR..."
                className="flex-1 bg-transparent text-sm text-white placeholder-white/40 focus:outline-none px-2"
                disabled={isLoading}
              />
              <button 
                type="submit" 
                disabled={!query.trim() || isLoading}
                className="w-8 h-8 rounded-full flex items-center justify-center transition-colors disabled:opacity-50"
                style={{ background: "var(--klar-accent-glow)" }}
              >
                ↑
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  )
}
