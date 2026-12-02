import React, { useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, ArrowRight, DollarSign, Radio, RefreshCw,
  RotateCcw, Square, Terminal, Zap,
} from 'lucide-react'
import { api } from '../api'
import { Button, EmptyState, ErrorBanner, Panel, SectionLabel, StatCard, StatusBadge } from './ui'

export default function LiveMonitor({ onOpenRun, notify }) {
  const [status, setStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = () => api.get('/demo/loop/status').then(setStatus).catch((e) => setError(e.message))

  useEffect(() => {
    load()
  }, [])

  useEffect(() => {
    if (!status?.running) return undefined
    const id = setInterval(load, 700)
    return () => clearInterval(id)
  }, [status?.running])

  const start = async () => {
    setBusy(true); setError('')
    try {
      await api.post('/demo/loop/start')
      await load()
      notify('Live loop agent started — watching for no-progress cycles')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const stop = async () => {
    setBusy(true); setError('')
    try {
      const result = await api.post('/demo/loop/stop')
      await load()
      notify(`Agent terminated at last safe checkpoint · ${result?.error || ''}`)
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const run = status?.run
  const findings = status?.findings || []
  const loopFinding = findings.find((f) => f.kind === 'loop')
  const recent = (status?.events || []).slice(-8).reverse()

  return (
    <div className="fade-up space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">Runtime intervention</div>
          <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Live monitor</h1>
          <p className="text-[12px] text-[var(--muted)] mt-1">
            Detect runaway loops and stop an agent before it burns through its budget.
          </p>
        </div>
        <div className="flex gap-2">
          <Button icon={RefreshCw} onClick={load}>Refresh</Button>
          {run?.status === 'running' ? (
            <Button variant="danger" icon={Square} onClick={stop} disabled={busy}>Stop agent</Button>
          ) : (
            <Button variant="primary" icon={Radio} onClick={start} disabled={busy}>Start loop demo</Button>
          )}
        </div>
      </div>

      <ErrorBanner message={error} />

      {!run ? (
        <Panel>
          <EmptyState
            icon={Activity}
            title="No live agent"
            hint="Start the loop demo to record a real-time agent execution, detect repeated identical tool calls, and terminate it with a kill switch."
            action={<Button variant="primary" icon={Radio} onClick={start} disabled={busy}>Start loop demo</Button>}
          />
        </Panel>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Status" value={<span className="text-[19px]">{run.status}</span>} tone={run.status === 'running' ? 'cyan' : run.status === 'terminated' ? 'amber' : 'red'} icon={Activity} />
            <StatCard label="Tool calls" value={run.steps} tone="violet" icon={Zap} sub="all recorded" />
            <StatCard label="Est. cost" value={`$${Number(run.cost_usd || 0).toFixed(2)}`} tone="amber" icon={DollarSign} sub="wasted on repeats" />
            <StatCard label="Risk" value={loopFinding ? 'HIGH' : 'LOW'} tone={loopFinding ? 'red' : 'green'} icon={AlertTriangle} sub={loopFinding ? 'loop confirmed' : 'no violations'} />
          </div>

          {loopFinding && (
            <div className="rounded-xl border border-[var(--red)]/35 bg-[var(--red)]/[.08] p-5 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <AlertTriangle className="text-[var(--red)] mt-0.5" size={20} />
                <div>
                  <div className="text-[14px] font-semibold text-[#fda4af]">Loop detected</div>
                  <div className="text-[12px] text-[var(--muted)] mt-1">{loopFinding.detail}</div>
                  <div className="text-[11px] text-[var(--muted)] mt-2 mono">
                    confidence {Math.round((loopFinding.confidence || 0) * 100)}% · deterministic rule C2
                  </div>
                </div>
              </div>
              {run.status === 'running' && <Button variant="danger" icon={Square} onClick={stop} disabled={busy}>Stop agent</Button>}
            </div>
          )}

          {run.status === 'terminated' && (
            <div className="rounded-xl border border-[var(--amber)]/35 bg-[var(--amber)]/[.07] p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-[14px] font-semibold text-[#fcd34d] flex items-center gap-2"><Square size={15} /> Agent terminated</div>
                <div className="text-[12px] text-[var(--muted)] mt-1">{run.error}</div>
              </div>
              <Button icon={ArrowRight} onClick={() => onOpenRun(run.run_id)}>Open trace</Button>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-[1.4fr_1fr] gap-5">
            <Panel title="Live event stream" subtitle={`${run.run_id} · ${run.agent_name}`} bodyClass="p-0">
              <div className="p-3 max-h-[420px] overflow-auto">
                {recent.map((event) => (
                  <div key={event.step_id} className="flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-white/[.03]">
                    <span className="mono text-[10px] text-[var(--cyan)] w-12">#{event.step_id}</span>
                    <Terminal size={13} className="text-[var(--muted)]" />
                    <span className="mono text-[12px] flex-1 truncate">{event.tool}()</span>
                    <span className="mono text-[10px] text-[var(--muted)]">{event.duration_ms}ms</span>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title="Intervention controls" subtitle="What the runtime can do while the agent is alive">
              <div className="space-y-4">
                <div className="panel-soft p-4">
                  <SectionLabel>Current state</SectionLabel>
                  <div className="flex justify-between"><span className="text-[12px] text-[var(--muted)]">Run</span><span className="mono text-[12px]">{run.run_id}</span></div>
                  <div className="flex justify-between mt-2"><span className="text-[12px] text-[var(--muted)]">Status</span><StatusBadge status={run.status} /></div>
                </div>
                <div className="panel-soft p-4">
                  <SectionLabel>Available actions</SectionLabel>
                  <ul className="text-[12px] text-[var(--muted)] space-y-2">
                    <li className="flex gap-2"><RotateCcw size={13} className="text-[var(--cyan)]" /> Retry with a different strategy</li>
                    <li className="flex gap-2"><Square size={13} className="text-[var(--red)]" /> Stop agent at last safe checkpoint</li>
                    <li className="flex gap-2"><ArrowRight size={13} className="text-[var(--green)]" /> Replay the safe prefix offline</li>
                  </ul>
                </div>
              </div>
            </Panel>
          </div>
        </>
      )}
    </div>
  )
}
