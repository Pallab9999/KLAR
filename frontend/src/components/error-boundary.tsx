"use client"

import { Component, type ReactNode } from "react"

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback || (
          <div className="flex items-center justify-center min-h-[400px]">
            <div className="glass-card p-8 text-center max-w-md">
              <div className="text-4xl mb-3">⚠️</div>
              <h2 className="text-lg font-semibold mb-2" style={{ color: "var(--klar-text)" }}>
                Something went wrong
              </h2>
              <p className="text-sm mb-4" style={{ color: "var(--klar-text-muted)" }}>
                {this.state.error?.message || "An unexpected error occurred."}
              </p>
              <button
                onClick={() => this.setState({ hasError: false, error: null })}
                className="text-sm font-medium px-4 py-2 rounded-lg transition-all"
                style={{ background: "var(--klar-accent)", color: "white" }}
              >
                Try Again
              </button>
            </div>
          </div>
        )
      )
    }

    return this.props.children
  }
}
