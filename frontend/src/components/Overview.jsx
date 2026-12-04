import React from 'react'
import { Activity, ArrowRight, Bug, CheckCircle2, PlugZap, RefreshCw, Trash2, XCircle } from 'lucide-react'
import { api } from '../api'
import { Button, EmptyState, Panel, StatCard, StatusBadge } from './ui'

const DEMO_SCENARIOS = new Set(['seed', 'failure', 'loop', 'live-refund', 'live-loop', 'live-stale'])
export const isRealRun = (run) => run && !DEMO_SCENARIOS.has(run.scenario)

export default function Overview({ data, onOpenRun, onConnect, onClearAll, onDelete }) {
  const runs = (data?.recent_runs || []).filter((r) => isRealRun(r) && r.kind !== 'replay')
  const active = runs.filter((r) => r.status === 'running').length
  const failed = runs.filter((r) => r.status === 'failed').length
  const resolved = runs.filter((r) => r.status === 'success').length
  const diagnosed = runs.filter((r) => r.root_cause_step).length

  return (
    <div className="fade-up space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">
            Connect · Debug · Recover
          </div>
          <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Your agent runs</h1>
          <p className="text-[12px] text-[var(--muted)] mt-1">
            Only agents you connect appear here. New steps arrive automatically every 3 seconds.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="primary" icon={PlugZap} onClick={onConnect}>Connect your agent</Button>
          <Button icon={RefreshCw} onClick={() => api.get('/overview')}>Refresh</Button>
          {runs.length > 0 && (
            <Button variant="danger" icon={Trash2} onClick={onClearAll}>Clear all traces</Button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Active runs" value={active} tone="cyan" icon={Activity} sub="executing now" />
        <StatCard label="Failed runs" value={failed} tone="red" icon={XCircle} sub="trace available" />
        <StatCard label="Resolved runs" value={resolved} tone="green" icon={CheckCircle2} sub="all steps okay" />
        <StatCard label="Diagnosed" value={diagnosed} tone="violet" icon={Bug} sub="root cause identified" />
      </div>

      {runs.length === 0 ? (
        <Panel>
          <EmptyState
            icon={PlugZap}
            title="No agents connected yet"
            hint="Add three lines to your existing agent, run it, and its trace will appear here automatically. Nothing is pre-loaded."
            action={<Button variant="primary" icon={ArrowRight} onClick={onConnect}>See how to connect</Button>}
          />
        </Panel>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-[1.6fr_1fr] gap-5 items-start">
          <Panel title="Connected runs" subtitle="Click a run to debug it" bodyClass="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[12px]">
                <thead>
                  <tr className="text-[10px] uppercase tracking-wider text-[var(--muted)] border-b border-[var(--border)]">
                    <th className="px-5 py-3 font-medium">Run</th>
                    <th className="px-3 py-3 font-medium">Status</th>
                    <th className="px-3 py-3 font-medium text-right">Steps</th>
                    <th className="px-5 py-3 font-medium text-right">Cause</th>
                    <th className="px-2 py-3"></th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((run) => (
                    <tr key={run.run_id} onClick={() => onOpenRun(run.run_id)}
                      className="border-b border-[var(--border)]/60 last:border-0 hover:bg-white/[.025] cursor-pointer transition">
                      <td className="px-5 py-3">
                        <div className="font-medium">{run.agent_name}</div>
                        <div className="mono text-[10px] text-[var(--muted)]">{run.run_id} · {run.scenario}</div>
                      </td>
                      <td className="px-3 py-3"><StatusBadge status={run.status} /></td>
                      <td className="px-3 py-3 text-right mono">{run.steps}</td>
                      <td className="px-5 py-3 text-right">
                        {run.root_cause_step
                          ? <span className="mono text-[var(--amber)]">step {run.root_cause_step}</span>
                          : <span className="text-[var(--muted)]">—</span>}
                      </td>
                      <td className="px-2 py-3 text-right">
                        <button
                          title="Delete this trace"
                          onClick={(e) => { e.stopPropagation(); onDelete(run) }}
                          className="p-1.5 rounded-md text-[var(--muted)] hover:text-[var(--red)] hover:bg-[var(--red)]/10"
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel title="How debugging works" subtitle="Four screens, nothing else">
            <div className="space-y-3">
              {[
                ['1', 'Remote debugger', 'Set a breakpoint on a step or tool'],
                ['2', 'Timeline', 'See every tool call with input and output'],
                ['3', 'Autopsy', 'Root cause with evidence, not a guess'],
                ['4', 'Replay', 'Fix from a safe checkpoint, approve side effects'],
              ].map(([n, title, text]) => (
                <div key={n} className="panel-soft p-3 flex gap-3">
                  <span className="mono text-[var(--cyan)] text-[12px]">{n}</span>
                  <div>
                    <div className="text-[12px] font-medium">{title}</div>
                    <div className="text-[11px] text-[var(--muted)] mt-0.5">{text}</div>
                  </div>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}
    </div>
  )
}
