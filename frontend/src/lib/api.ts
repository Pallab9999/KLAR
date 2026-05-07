const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const DEV_TOKEN = "dev-test-token"

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${DEV_TOKEN}`,
    ...(options.headers as Record<string, string>),
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(error.detail || `API error: ${res.status}`)
  }

  return res.json()
}

export const api = {
  // Organisations
  getOrg: () => apiFetch<any>("/api/v1/orgs/me"),
  getOrgStats: () => apiFetch<any>("/api/v1/orgs/me/stats"),

  // Reports
  getCurrentReport: () => apiFetch<any>("/api/v1/reports/current"),
  getReportHistory: () => apiFetch<any[]>("/api/v1/reports/history"),
  getReport: (id: string) => apiFetch<any>(`/api/v1/reports/${id}`),

  // Bottlenecks
  getBottlenecks: (params?: { severity?: string; department?: string }) => {
    const qs = new URLSearchParams(params as any).toString()
    return apiFetch<any[]>(`/api/v1/reports/bottlenecks/?${qs}`)
  },
  resolveBottleneck: (id: string) => apiFetch<{ status: string; agent_response: string }>(`/api/v1/reports/bottlenecks/${id}/resolve`, { method: "POST" }),

  // Process Graph
  getProcessGraph: (department?: string) => {
    const qs = department ? `?department=${department}` : ""
    return apiFetch<any>(`/api/v1/reports/process-graph/${qs}`)
  },
  updateNodePosition: (nodeId: string, x: number, y: number) =>
    apiFetch(`/api/v1/reports/process-graph/nodes/${nodeId}/position`, {
      method: "PATCH",
      body: JSON.stringify({ x_pos: x, y_pos: y }),
    }),
  simulateProcessGraph: (modifications: Record<string, any>) =>
    apiFetch<any>("/api/v1/reports/process-graph/simulate", {
      method: "POST",
      body: JSON.stringify(modifications),
    }),

  // Signals
  getSignals: (source?: string, limit = 50) => {
    const params = new URLSearchParams({ limit: String(limit) })
    if (source) params.set("source", source)
    return apiFetch<any[]>(`/api/v1/reports/signals/?${params}`)
  },

  // Interviews
  getInterviews: () => apiFetch<any[]>("/api/v1/interviews/"),

  // Integrations
  getIntegrations: () => apiFetch<any[]>("/api/v1/integrations/"),

  // Compliance
  getConsentStatus: () => apiFetch<any>("/api/v1/compliance/consent"),
  getAuditLog: () => apiFetch<any[]>("/api/v1/compliance/audit-log"),
}
