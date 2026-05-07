"use client"

import { useCallback, useEffect, useMemo, useState } from "react"
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  type Node,
  type Edge,
  type NodeProps,
  Handle,
  Position,
  MarkerType,
  BackgroundVariant,
} from "@xyflow/react"
import "@xyflow/react/dist/style.css"
import { api } from "@/lib/api"
import { formatCurrency, formatDelay } from "@/lib/utils"

// ── Fallback data ────────────────────────────────────────────────────────────
const FALLBACK_NODES = [
  { id: "10000000-0000-0000-0000-000000000001", name: "Lead Qualification", department: "Sales", node_type: "process", owner_role: "Sales Rep", avg_delay_days: 0.5, annual_cost_eur: 12000, confidence: 0.82, x_pos: 50, y_pos: 100 },
  { id: "10000000-0000-0000-0000-000000000002", name: "Proposal Creation", department: "Sales", node_type: "process", owner_role: "Account Executive", avg_delay_days: 2.3, annual_cost_eur: 64000, confidence: 0.75, x_pos: 300, y_pos: 100 },
  { id: "10000000-0000-0000-0000-000000000003", name: "Legal Review", department: "Legal", node_type: "process", owner_role: "Legal Counsel", avg_delay_days: 4.1, annual_cost_eur: 98000, confidence: 0.68, x_pos: 550, y_pos: 100 },
  { id: "10000000-0000-0000-0000-000000000004", name: "Supplier Approval", department: "Procurement", node_type: "decision", owner_role: "Procurement Lead", avg_delay_days: 3.2, annual_cost_eur: 78000, confidence: 0.71, x_pos: 300, y_pos: 300 },
  { id: "10000000-0000-0000-0000-000000000005", name: "Client Onboarding", department: "Operations", node_type: "process", owner_role: "Onboarding Mgr", avg_delay_days: 1.8, annual_cost_eur: 42000, confidence: 0.79, x_pos: 800, y_pos: 100 },
  { id: "10000000-0000-0000-0000-000000000006", name: "Invoice Processing", department: "Finance", node_type: "process", owner_role: "Finance Analyst", avg_delay_days: 1.2, annual_cost_eur: 28000, confidence: 0.85, x_pos: 800, y_pos: 300 },
  { id: "10000000-0000-0000-0000-000000000007", name: "Support Escalation", department: "Support", node_type: "handoff", owner_role: "Support Lead", avg_delay_days: 0.8, annual_cost_eur: 19000, confidence: 0.88, x_pos: 550, y_pos: 300 },
  { id: "10000000-0000-0000-0000-000000000008", name: "Product Feedback Loop", department: "Product", node_type: "process", owner_role: "Product Manager", avg_delay_days: 5.5, annual_cost_eur: 115000, confidence: 0.55, x_pos: 550, y_pos: 500 },
]

const FALLBACK_EDGES = [
  { id: "e1", source_id: "10000000-0000-0000-0000-000000000001", target_id: "10000000-0000-0000-0000-000000000002", label: "Qualified → Proposal", friction_score: 0.3, avg_delay_days: 0.5 },
  { id: "e2", source_id: "10000000-0000-0000-0000-000000000002", target_id: "10000000-0000-0000-0000-000000000003", label: "Proposal → Legal", friction_score: 0.72, avg_delay_days: 1.8 },
  { id: "e3", source_id: "10000000-0000-0000-0000-000000000003", target_id: "10000000-0000-0000-0000-000000000005", label: "Approved → Onboarding", friction_score: 0.65, avg_delay_days: 2.1 },
  { id: "e4", source_id: "10000000-0000-0000-0000-000000000004", target_id: "10000000-0000-0000-0000-000000000002", label: "Supplier OK → Proposal", friction_score: 0.58, avg_delay_days: 1.5 },
  { id: "e5", source_id: "10000000-0000-0000-0000-000000000005", target_id: "10000000-0000-0000-0000-000000000006", label: "Onboarded → Invoice", friction_score: 0.2, avg_delay_days: 0.3 },
  { id: "e6", source_id: "10000000-0000-0000-0000-000000000005", target_id: "10000000-0000-0000-0000-000000000007", label: "Issue → Escalation", friction_score: 0.45, avg_delay_days: 0.5 },
  { id: "e7", source_id: "10000000-0000-0000-0000-000000000007", target_id: "10000000-0000-0000-0000-000000000008", label: "Escalation → Feedback", friction_score: 0.52, avg_delay_days: 1.2 },
]

// ── Department colors ────────────────────────────────────────────────────────
const DEPT_COLORS: Record<string, string> = {
  Sales: "#6366f1", Legal: "#ef4444", Procurement: "#f59e0b",
  Operations: "#10b981", Finance: "#3b82f6", Support: "#8b5cf6",
  Product: "#ec4899", Engineering: "#14b8a6",
}

// ── Custom Process Node ──────────────────────────────────────────────────────
function ProcessNodeComponent({ data }: NodeProps) {
  const d = data as any
  const deptColor = DEPT_COLORS[d.department] || "#6b7280"
  const isCritical = d.avg_delay_days > 4
  const isHigh = d.avg_delay_days > 2

  return (
    <div
      className="rounded-xl px-4 py-3 min-w-[160px] max-w-[200px] transition-shadow duration-200 hover:shadow-lg"
      style={{
        background: "var(--klar-surface)",
        border: `1.5px solid ${isCritical ? "var(--klar-critical)" : isHigh ? "var(--klar-high)" : "var(--klar-border)"}`,
        boxShadow: isCritical ? "0 0 16px rgba(239,68,68,0.15)" : isHigh ? "0 0 12px rgba(245,158,11,0.1)" : "none",
      }}
    >
      <Handle type="target" position={Position.Left} style={{ background: deptColor, border: "none", width: 8, height: 8 }} />
      <Handle type="source" position={Position.Right} style={{ background: deptColor, border: "none", width: 8, height: 8 }} />

      <div className="flex items-center gap-1.5 mb-1">
        <div className="w-2 h-2 rounded-full" style={{ background: deptColor }} />
        <span className="text-[10px] font-semibold uppercase tracking-wider" style={{ color: deptColor }}>{d.department}</span>
      </div>
      <div className="text-sm font-semibold mb-1" style={{ color: "var(--klar-text)" }}>{d.label}</div>
      <div className="flex items-center gap-2 text-[10px]" style={{ color: "var(--klar-text-muted)" }}>
        <span>{formatDelay(d.avg_delay_days)}</span>
        <span>·</span>
        <span>{formatCurrency(d.annual_cost_eur)}/yr</span>
      </div>
      <div className="mt-1.5 confidence-bar">
        <div className="confidence-bar-fill" style={{ width: `${(d.confidence || 0) * 100}%` }} />
      </div>
    </div>
  )
}

const nodeTypes = { processNode: ProcessNodeComponent }

// ── Mirror Map Page ──────────────────────────────────────────────────────────
export default function MirrorMapPage() {
  const [showDelays, setShowDelays] = useState(true)
  const [deptFilter, setDeptFilter] = useState<string | null>(null)
  const [simulating, setSimulating] = useState(false)

  // Build initial nodes/edges from fallback
  const initialNodes: Node[] = useMemo(() => {
    const source = FALLBACK_NODES
    return source
      .filter((n) => !deptFilter || n.department === deptFilter)
      .map((n) => ({
        id: n.id,
        type: "processNode",
        position: { x: n.x_pos || 0, y: n.y_pos || 0 },
        data: { label: n.name, department: n.department, avg_delay_days: n.avg_delay_days, annual_cost_eur: n.annual_cost_eur, confidence: n.confidence, node_type: n.node_type, owner_role: n.owner_role },
      }))
  }, [deptFilter])

  const initialEdges: Edge[] = useMemo(() => {
    return FALLBACK_EDGES.map((e) => ({
      id: e.id,
      source: e.source_id,
      target: e.target_id,
      label: showDelays ? `${formatDelay(e.avg_delay_days)}` : e.label,
      animated: e.friction_score > 0.6,
      style: { stroke: e.friction_score > 0.6 ? "#ef4444" : e.friction_score > 0.4 ? "#f59e0b" : "#353648", strokeWidth: e.friction_score > 0.6 ? 2.5 : 1.5 },
      labelStyle: { fill: "var(--klar-text-muted)", fontSize: 10, fontWeight: 500 },
      labelBgStyle: { fill: "var(--klar-surface)", stroke: "var(--klar-border)", strokeWidth: 1, rx: 4 },
      labelBgPadding: [6, 3] as [number, number],
      markerEnd: { type: MarkerType.ArrowClosed, color: e.friction_score > 0.6 ? "#ef4444" : "#353648", width: 16, height: 16 },
    }))
  }, [showDelays])

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)

  useEffect(() => { setNodes(initialNodes) }, [initialNodes])
  useEffect(() => { setEdges(initialEdges) }, [initialEdges])

  // Fetch from API
  useEffect(() => {
    async function load() {
      try {
        const graph = await api.getProcessGraph(deptFilter || undefined)
        if (graph.nodes?.length) {
          setNodes(graph.nodes.map((n: any) => ({
            id: n.id, type: "processNode",
            position: { x: n.x_pos || Math.random() * 800, y: n.y_pos || Math.random() * 600 },
            data: { label: n.name, department: n.department, avg_delay_days: n.avg_delay_days, annual_cost_eur: n.annual_cost_eur, confidence: n.confidence, node_type: n.node_type, owner_role: n.owner_role },
          })))
          setEdges(graph.edges.map((e: any) => ({
            id: e.id, source: e.source_id, target: e.target_id,
            label: showDelays ? `${formatDelay(e.avg_delay_days || 0)}` : e.label,
            animated: (e.friction_score || 0) > 0.6,
            style: { stroke: (e.friction_score || 0) > 0.6 ? "#ef4444" : "#353648", strokeWidth: 1.5 },
            markerEnd: { type: MarkerType.ArrowClosed, color: "#353648", width: 16, height: 16 },
          })))
        }
      } catch (e) {
        console.log("Using fallback graph data")
      }
    }
    load()
  }, [deptFilter])

  const handleSimulate = async () => {
    setSimulating(true)
    try {
      // In a full implementation, we'd open a modal to let the user pick which node to modify.
      // For now we'll simulate a random 50% delay reduction on the first node.
      if (nodes.length === 0) return
      
      const targetNode = nodes[0].id
      const mods = {
        [targetNode]: { delay_multiplier: 0.5 }
      }
      
      const res = await api.simulateProcessGraph(mods)
      alert(`Simulation Complete (1000 iterations)\n\nBaseline Cost: €${res.baseline_cost.toLocaleString()}\nSimulated Cost: €${res.simulated_cost.toLocaleString()}\n\nSavings: €${(res.baseline_cost - res.simulated_cost).toLocaleString()}`)
    } catch (e: any) {
      alert(`Simulation failed: ${e.message}`)
    } finally {
      setSimulating(false)
    }
  }

  const departments = [...new Set(FALLBACK_NODES.map((n) => n.department))]

  return (
    <div className="h-full flex flex-col">
      {/* Controls bar */}
      <div className="flex items-center gap-3 px-6 py-3 border-b" style={{ borderColor: "var(--klar-border)", background: "var(--klar-surface)" }}>
        <h1 className="text-lg font-semibold" style={{ color: "var(--klar-text)" }}>Mirror Map</h1>
        <div className="flex-1" />

        {/* Department filter */}
        <div className="flex items-center gap-1.5">
          <button onClick={() => setDeptFilter(null)} className="text-[11px] font-medium px-2.5 py-1 rounded-md" style={{ background: !deptFilter ? "var(--klar-accent-glow)" : "transparent", color: !deptFilter ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
            All
          </button>
          {departments.map((dept) => (
            <button key={dept} onClick={() => setDeptFilter(deptFilter === dept ? null : dept)} className="text-[11px] font-medium px-2.5 py-1 rounded-md" style={{ background: deptFilter === dept ? "var(--klar-accent-glow)" : "transparent", color: deptFilter === dept ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
              {dept}
            </button>
          ))}
        </div>

        {/* Show delays toggle */}
        <button onClick={() => setShowDelays(!showDelays)} className="text-[11px] font-medium px-3 py-1.5 rounded-md" style={{ background: showDelays ? "var(--klar-accent-glow)" : "var(--klar-surface-2)", color: showDelays ? "var(--klar-accent-light)" : "var(--klar-text-muted)" }}>
          {showDelays ? "⏱ Delays" : "📝 Labels"}
        </button>

        {/* Simulate button */}
        <button 
          onClick={handleSimulate} 
          disabled={simulating}
          className="text-[11px] font-medium px-4 py-1.5 rounded-md transition-colors disabled:opacity-50 flex items-center gap-2" 
          style={{ background: "var(--klar-high)", color: "black" }}
        >
          <span>🎲</span>
          {simulating ? "Simulating..." : "Simulate"}
        </button>
      </div>

      {/* React Flow canvas */}
      <div className="flex-1">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.3 }}
          minZoom={0.3}
          maxZoom={2}
          defaultEdgeOptions={{ type: "smoothstep" }}
        >
          <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="var(--klar-border)" />
          <Controls />
          <MiniMap nodeColor={(n) => DEPT_COLORS[(n.data as any)?.department] || "#6b7280"} />
        </ReactFlow>
      </div>
    </div>
  )
}
