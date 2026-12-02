import React from 'react'
import {
  Activity, AlertTriangle, ArrowRight, DollarSign, GitBranch, Play,
  Radio, RotateCcw, ShieldCheck, Zap,
} from 'lucide-react'
import {
  Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { api } from '../api'
import { Button, Panel, StatCard, StatusBadge } from './ui'

const STATUS_COLORS = {
  success: '#34d399', failed: '#fb7185', terminated: '#fbbf24', paused: '#a78bfa', running: '#22d3ee',
}

export default function Overview({ data, onOpenRun, onRunFailure, onStartLoop, onReset, busy, onOpenLive, onOpenLab }) {
  const chartData = (data?.recent_runs || []).slice(0, 6).reverse().map((r) => ({
    name: r.agent_name.replace(/Agent|Bot/g, '').trim() || 'Agent',
    steps: r.steps,
    status: r.status,
    id: r.run_id,
  }))

  return (
    <div className="fade-up space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">
            Flight recorder · Diagnostics · Recovery
          </div>
          <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Mission control</h1>
          <p className="text-[12px] text-[var(--muted)] mt-1">
            Every agent action, recorded. Every failure, explained. Every recovery, verified.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="primary" icon={Play} onClick={onOpenLab}>Agent lab · live</Button>
          <Button icon={Play} onClick={onRunFailure} disabled={busy}>Run failure demo</Button>
          <Button icon={Radio} onClick={onOpenLive}>Live monitor</Button>
          <Button icon={RotateCcw} onClick={onReset} disabled={busy}>Reset</Button>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard label="Active agents" value={data?.active_agents ?? '—'} tone="cyan" icon={Activity} sub="live executions" />
        <StatCard label="Successful runs" value={data?.successful_runs ?? '—'} tone="green" icon={ShieldCheck} sub="all steps verified" />
        <StatCard label="Failed runs" value={data?.failed_runs ?? '—'} tone="red" icon={AlertTriangle} sub="trace available" />
        <StatCard label="Critical errors" value={data?.critical_errors ?? '—'} tone="amber" icon={Zap} sub="contract violations" />
        <StatCard
          label="Agent cost"
          value={`$${data?.total_cost_usd ?? '0.00'}`}
          tone="violet"
          icon={DollarSign}
          sub={`measured $${data?.measured_cost_usd ?? '0.00'} · estimated $${data?.estimated_cost_usd ?? '0.00'}`}
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1.55fr_1fr] gap-5">
        <Panel
          title="Recent runs"
          subtitle="Click a run to open its execution timeline and autopsy"
          right={<span className="badge badge-neutral">{data?.total_runs ?? 0} total</span>}
          bodyClass="p-0"
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="text-[10px] uppercase tracking-wider text-[var(--muted)] border-b border-[var(--border)]">
                  <th className="px-5 py-3 font-medium">Run</th>
                  <th className="px-3 py-3 font-medium">Status</th>
                  <th className="px-3 py-3 font-medium text-right">Steps</th>
                  <th className="px-3 py-3 font-medium text-right">Cost</th>
                  <th className="px-5 py-3 font-medium text-right">Cause</th>
                </tr>
              </thead>
              <tbody>
                {(data?.recent_runs || []).map((run) => (
                  <tr
                    key={run.run_id}
                    onClick={() => onOpenRun(run.run_id)}
                    className="border-b border-[var(--border)]/60 last:border-0 hover:bg-white/[.025] cursor-pointer transition"
                  >
                    <td className="px-5 py-3">
                      <div className="font-medium">{run.agent_name}</div>
                      <div className="mono text-[10px] text-[var(--muted)]">{run.run_id} · {run.kind}</div>
                    </td>
                    <td className="px-3 py-3"><StatusBadge status={run.status} /></td>
                    <td className="px-3 py-3 text-right mono">{run.steps}</td>
                    <td className="px-3 py-3 text-right mono">${Number(run.cost_usd || 0).toFixed(2)}</td>
                    <td className="px-5 py-3 text-right">
                      {run.root_cause_step ? (
                        <span className="mono text-[var(--amber)]">step {run.root_cause_step}</span>
                      ) : <span className="text-[var(--muted)]">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <div className="space-y-5">
          <Panel title="Run activity" subtitle="Tool calls per recent run">
            <div className="h-[176px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 6, right: 4, left: -28, bottom: 0 }}>
                  <XAxis dataKey="name" tick={{ fill: '#8a9bb5', fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: '#8a9bb5', fontSize: 10 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    cursor={{ fill: 'rgba(255,255,255,.03)' }}
                    contentStyle={{ background: '#0c1220', border: '1px solid #1e2b42', borderRadius: 10, fontSize: 12 }}
                    labelStyle={{ color: '#e6edf7' }}
                  />
                  <Bar dataKey="steps" radius={[5, 5, 0, 0]}>
                    {chartData.map((entry) => (
                      <Cell key={entry.id} fill={STATUS_COLORS[entry.status] || '#22d3ee'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="Contract engine" subtitle="Deterministic rules — no LLM guessing" bodyClass="p-0">
            <div className="divide-y divide-[var(--border)]">
              {(data?.contracts || []).map((c) => (
                <div key={c.id} className="px-5 py-3 flex gap-3">
                  <span className="mono text-[11px] text-[var(--cyan)] mt-0.5">{c.id}</span>
                  <div>
                    <div className="text-[12px] font-medium">{c.name}</div>
                    <div className="text-[11px] text-[var(--muted)] mt-0.5 leading-snug">{c.detects}</div>
                  </div>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      </div>

      <div className="panel px-5 py-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <GitBranch size={18} className="text-[var(--cyan)]" />
          <div>
            <div className="text-[13px] font-medium">Watch a runaway agent get stopped</div>
            <div className="text-[11px] text-[var(--muted)]">Live loop detection with a last-safe-checkpoint kill switch.</div>
          </div>
        </div>
        <Button icon={ArrowRight} onClick={onStartLoop}>Start loop demo</Button>
      </div>
    </div>
  )
}
