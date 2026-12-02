import React from 'react'
import { GitBranch } from 'lucide-react'

const NODE_W = 112
const NODE_H = 52
const Y = 150
const START_X = 60
const GAP = 148

function nodeX(i) { return START_X + i * GAP }

export default function CausalGraph({ graph, onSelectStep }) {
  if (!graph || !graph.nodes?.length) return null

  const nodes = graph.nodes
  const lineage = (graph.edges || []).filter((e) => e.kind === 'lineage')
  const highlighted = new Set(graph.highlight || [])

  return (
    <div>
      <div className="flex flex-wrap items-center gap-5 mb-4 text-[11px] text-[var(--muted)]">
        <span className="flex items-center gap-2"><GitBranch size={14} className="text-[var(--cyan)]" /> Causal lineage — values flowing between steps</span>
        <span className="flex items-center gap-2"><span className="w-5 h-0.5 bg-[var(--green)]" /> consistent</span>
        <span className="flex items-center gap-2"><span className="w-5 h-0.5 bg-[var(--red)]" /> violated contract</span>
        <span className="flex items-center gap-2"><span className="w-3 h-3 rounded border border-[var(--cyan)]" /> highlighted failure path</span>
      </div>

      <div className="overflow-x-auto pb-2">
        <svg viewBox={`0 0 ${nodeX(nodes.length - 1) + NODE_W + 40} 280`} className="w-full min-w-[900px]" style={{ height: 280 }}>
          <defs>
            <marker id="arrow-green" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 Z" fill="#34d399" />
            </marker>
            <marker id="arrow-red" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
              <path d="M0,0 L7,3.5 L0,7 Z" fill="#fb7185" />
            </marker>
          </defs>

          {/* sequence backbone */}
          {nodes.slice(1).map((node, i) => (
            <line
              key={`seq-${i}`}
              x1={nodeX(i) + NODE_W} y1={Y + NODE_H / 2}
              x2={nodeX(i + 1)} y2={Y + NODE_H / 2}
              stroke="#24334d" strokeWidth="2"
            />
          ))}

          {/* lineage arcs */}
          {lineage.map((edge, i) => {
            const x1 = nodeX(edge.from - 1) + NODE_W / 2
            const x2 = nodeX(edge.to - 1) + NODE_W / 2
            const lift = 46 + (i % 3) * 22
            const mid = (x1 + x2) / 2
            const color = edge.violated ? '#fb7185' : '#34d399'
            return (
              <g key={`lin-${i}`}>
                <path
                  d={`M ${x1} ${Y} Q ${mid} ${Y - lift * 2} ${x2} ${Y}`}
                  fill="none" stroke={color} strokeWidth={edge.violated ? 2.4 : 1.4}
                  strokeDasharray={edge.violated ? '6 4' : 'none'}
                  markerEnd={edge.violated ? 'url(#arrow-red)' : 'url(#arrow-green)'}
                  opacity={edge.violated ? 1 : 0.65}
                />
                {edge.violated && (
                  <text x={mid} y={Y - lift * 2 + 12} textAnchor="middle" fill="#fda4af" fontSize="10" fontFamily="monospace">
                    {edge.label}
                  </text>
                )}
              </g>
            )
          })}

          {/* nodes */}
          {nodes.map((node, i) => {
            const x = nodeX(i)
            const isHi = highlighted.has(node.step)
            const stroke = node.failed ? '#fb7185' : node.diverged ? '#fbbf24' : isHi ? '#22d3ee' : '#24334d'
            const fill = node.failed ? '#2a101c' : node.diverged ? '#2a2110' : '#0f1728'
            return (
              <g key={node.step} onClick={() => onSelectStep?.(node.step)} style={{ cursor: 'pointer' }}>
                {isHi && <rect x={x - 4} y={Y - 4} width={NODE_W + 8} height={NODE_H + 8} rx="12" fill="none" stroke="#22d3ee" strokeOpacity=".35" strokeWidth="2" />}
                <rect x={x} y={Y} width={NODE_W} height={NODE_H} rx="10" fill={fill} stroke={stroke} strokeWidth={node.failed || node.diverged ? 2 : 1.2} />
                <text x={x + 10} y={Y + 18} fill={stroke} fontSize="10" fontFamily="monospace">STEP {node.step}</text>
                <text x={x + 10} y={Y + 36} fill="#e6edf7" fontSize="11" fontWeight="600">
                  {node.tool.length > 16 ? `${node.tool.slice(0, 15)}…` : node.tool}
                </text>
                {node.checkpoint && <circle cx={x + NODE_W - 10} cy={Y + 12} r="3.5" fill="#34d399" />}
                {node.side_effect && <circle cx={x + NODE_W - 10} cy={Y + NODE_H - 12} r="3.5" fill="#a78bfa" />}
              </g>
            )
          })}

          <text x="20" y="246" fill="#8a9bb5" fontSize="11">
            {graph.root_step
              ? `First divergence: step ${graph.root_step}  →  visible failure: step ${graph.failure_step}`
              : `Run completed ${nodes.length} steps · no divergence detected`}
          </text>
        </svg>
      </div>
    </div>
  )
}
