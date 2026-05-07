"use client"

import { useEffect, useState, useRef, useCallback } from "react"

interface LiveSignal {
  id: string
  source: string
  signal_type: string
  content_preview: string
  occurred_at: string
  channel?: string
  status?: string
}

export function useSignalStream() {
  const [signals, setSignals] = useState<LiveSignal[]>([])
  const [connected, setConnected] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)
  const sourceRef = useRef<EventSource | null>(null)

  const connect = useCallback(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
    const source = new EventSource(`${apiUrl}/api/v1/signals/stream`)
    sourceRef.current = source

    source.addEventListener("connected", () => {
      setConnected(true)
    })

    source.addEventListener("signal", (e) => {
      const signal = JSON.parse(e.data) as LiveSignal
      setSignals((prev) => [signal, ...prev].slice(0, 50))
      setUnreadCount((c) => c + 1)
    })

    source.addEventListener("heartbeat", () => {
      // Keep-alive, no action needed
    })

    source.onerror = () => {
      setConnected(false)
      source.close()
      // Reconnect after 5s
      setTimeout(connect, 5000)
    }
  }, [])

  useEffect(() => {
    connect()
    return () => {
      sourceRef.current?.close()
    }
  }, [connect])

  const markRead = useCallback(() => setUnreadCount(0), [])

  return { signals, connected, unreadCount, markRead }
}
