import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle, ArrowLeft, Bug, CheckCircle2, ChevronRight, Clock, Crosshair,
  Eye, GitBranch, Play, RotateCcw, Search, ShieldCheck, XCircle,
} from 'lucide-react'
import { api } from '../api'
import CausalGraph from './CausalGraph'
import { Button, Confidence, ErrorBanner, Panel, SectionLabel, StatusBadge } from './ui'

const TABS = [
  { id: 'timeline', label: 'Timeline', icon: Clock },
  { id: 'graph', label: 'Causal graph', icon: GitBranch },
  { id: 'autopsy', label: 'Autopsy', icon: Crosshair },
  { id: 'replay', label: 'Replay & recovery', icon: RotateCcw },
]

function stepIcon(status) {
  if (status === 'failed') return <XCircle size={15} className="text-[var(--red)]" />
  if (status === 'warning') return <AlertTriangle size={15} className="text-[var(--amber)]" />
  return <CheckCircle2 size={15} className="text-[var(--green)]" />
}

function pretty(obj) {
  return JSON.stringify(obj ?? {}, null, 2)
}

export function StepInspector({ event, isRoot, onSelect }) {
  if (!event) {
    return (
      <div className="panel flex items-center justify-center text-[12px] text-[var(--muted)] min-h-[360px]">
        Select a step to inspect its recorded context.
      </div>
    )
  }
  return (
    <div className="panel fade-up">
      <header className="px-5 py-4 border-b border-[var(--border)] flex items-start justify-between gap-3">
        <div>
          <div className="text-[11px] uppercase tracking-[.16em] text-[var(--cyan)] font-semibold">
            Step {event.step_id} · {event.event_type}
          </div>
          <h3 className="text-[17px] font-semibold mt-1">{event.tool}()</h3>
        </div>
        <StatusBadge status={event.status === 'failed' ? 'failed' : 'success'} />
      </header>
      <div className="p-5 space-y-4 max-h-[560px] overflow-auto">
        {isRoot && (
          <div className="rounded-lg border border-[var(--amber)]/35 bg-[var(--amber)]/10 px-3 py-2 text-[12px] text-[#fcd34d] flex items-center gap-2">
            <AlertTriangle size={14} /> Root cause candidate — first divergence from the trace
          </div>
        )}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="panel-soft p-3">
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Latency</div>
            <div className="mono text-[15px] mt-1">{(event.duration_ms / 1000).toFixed(2)}s</div>
          </div>
          <div className="panel-soft p-3">
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Cost</div>
            <div className="mono text-[15px] mt-1">${Number(event.cost_usd || 0).toFixed(4)}</div>
            <div className="text-[9px] text-[var(--muted)] mt-0.5">{event.cost_source || 'estimated'}</div>
          </div>
          <div className="panel-soft p-3">
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Side effect</div>
            <div className="text-[13px] mt-1">{event.side_effect ? 'Yes' : 'No'}</div>
          </div>
          <div className="panel-soft p-3">
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Checkpoint</div>
            <div className="text-[13px] mt-1">{event.checkpoint ? 'Saved' : '—'}</div>
          </div>
        </div>

        {event.error && (
          <div className="rounded-lg border border-[var(--red)]/30 bg-[var(--red)]/10 p-3 text-[12px] text-[#fda4af] mono">
            {event.error}
          </div>
        )}

        <div>
          <SectionLabel>Input to this step</SectionLabel>
          <pre className="json-box">{pretty(event.input)}</pre>
        </div>
        <div>
          <SectionLabel>Output from this step</SectionLabel>
          <pre className="json-box">{pretty(event.output)}</pre>
        </div>
        {event.note && (
          <div className="text-[11px] text-[var(--muted)] italic">{event.note}</div>
        )}
        {event.lineage?.length > 0 && (
          <div>
            <SectionLabel>Recorded lineage</SectionLabel>
            {event.lineage.map((l, i) => (
              <div key={i} className="kv"><span className="kv-key">{l.key}</span><span className="kv-val mono">{pretty(l.value)}</span></div>
            ))}
          </div>
        )}
        {event.parent_step && (
          <button className="text-[12px] text-[var(--cyan)] hover:underline flex items-center gap-1" onClick={() => onSelect(event.parent_step)}>
            <ArrowLeft size={12} /> Go to parent step {event.parent_step}
          </button>
        )}
      </div>
    </div>
  )
}

function Autopsy({ analysis, onFind, onReplay, busy, canReplay }) {
  const run = analysis.run
  const cause = analysis.root_cause
  const finding = analysis.findings?.[0]

  return (
    <div className="space-y-5 fade-up">
      <div className="panel scanline relative overflow-hidden">
        <div className="absolute top-0 right-0 px-5 py-3 text-[10px] tracking-[.2em] text-[var(--muted)]">POST-MORTEM REPORT</div>
        <div className="p-6 pt-12">
          <div className="text-[11px] uppercase tracking-[.2em] text-[var(--cyan)] font-semibold">Agent autopsy</div>
          <h2 className="text-[24px] font-semibold mt-2">{run.agent_name} <span className="text-[var(--muted)] mono text-[16px]">{run.run_id}</span></h2>
          <div className="flex flex-wrap gap-5 mt-4 text-[12px] text-[var(--muted)]">
            <span>Status: <StatusBadge status={run.status} /></span>
            <span>Steps: <b className="text-[var(--text)] mono">{run.steps}</b></span>
            <span>Cost: <b className="text-[var(--text)] mono">${Number(run.cost_usd || 0).toFixed(2)}</b></span>
          </div>

          <div className="mt-6 rounded-xl border border-[var(--amber)]/30 bg-[var(--amber)]/[.07] p-5">
            <div className="text-[10px] uppercase tracking-[.18em] text-[var(--amber)] font-semibold">Cause of failure</div>
            <div className="text-[19px] font-semibold mt-2">{cause?.summary || 'No failure recorded'}</div>
            <div className="mt-4 flex flex-wrap items-center gap-8">
              <div>
                <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Origin</div>
                <div className="mono text-[14px] mt-1 text-[var(--amber)]">step {cause?.step ?? '—'}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Visible failure</div>
                <div className="mono text-[14px] mt-1 text-[var(--red)]">step {analysis.causal_graph?.failure_step ?? '—'}</div>
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Evidence confidence</div>
                <div className="mt-2"><Confidence value={cause?.confidence} /></div>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mt-6">
            <Button variant="primary" icon={Search} onClick={onFind} disabled={busy}>Re-analyse trace</Button>
            {canReplay && (
              <Button variant="success" icon={RotateCcw} onClick={onReplay} disabled={busy || !cause?.step}>
                Replay from step {cause?.step ?? '—'}
              </Button>
            )}
          </div>
        </div>
      </div>

      {finding && (
        <Panel title="Evidence chain" subtitle="Factual trace data supporting the diagnosis">
          <div className="space-y-3">
            {finding.evidence?.map((ev, i) => (
              <div key={i} className={`flex gap-4 items-start rounded-lg px-4 py-3 border ${ev.ok ? 'border-[var(--green)]/25 bg-[var(--green)]/[.05]' : 'border-[var(--red)]/25 bg-[var(--red)]/[.05]'}`}>
                <span className={`mono text-[11px] mt-0.5 ${ev.ok ? 'text-[var(--green)]' : 'text-[var(--red)]'}`}>#{ev.step}</span>
                <div className="flex-1">
                  <div className="text-[12px] font-medium">{ev.label}</div>
                  <div className="mono text-[11px] text-[var(--muted)] mt-1">{ev.key}: {pretty(ev.value)}</div>
                </div>
                {ev.ok ? <CheckCircle2 size={15} className="text-[var(--green)]" /> : <XCircle size={15} className="text-[var(--red)]" />}
              </div>
            ))}
          </div>
          <p className="text-[11px] text-[var(--muted)] mt-5 leading-relaxed border-t border-[var(--border)] pt-4">
            {analysis.evidence_note}
          </p>
        </Panel>
      )}
    </div>
  )
}

function ReplayPanel({ analysis, events, replayEvents, replays, onApprove, busy }) {
  const root = analysis.root_cause?.step
  return (
    <div className="space-y-5 fade-up">
      <Panel title="Recovery workflow" subtitle="Verified from the last safe checkpoint — side effects are gated">
        {replays.length === 0 ? (
          <div className="text-center py-10 text-[12px] text-[var(--muted)]">
            No replay yet. Open the <b className="text-[var(--text)]">Autopsy</b> tab and click
            <b className="text-[var(--cyan)]"> Replay from step {root}</b>.
          </div>
        ) : (
          <div className="space-y-4">
            {replays.map((replay) => {
              const replayEventList = replayEvents[replay.run_id] || []
              const origRoot = events.find((e) => e.step_id === root)
              const replayRoot = replayEventList.find((e) => e.step_id === root && e.note === 'corrected context')
              const origFinal = events.find((e) => e.step_id === root + 1)
              const replayFinal = replayEventList.find((e) => e.step_id === root + 1 && e.note !== 'replayed from checkpoint')
              return (
                <div key={replay.run_id} className="panel-soft p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                    <div>
                      <div className="mono text-[13px] font-semibold">{replay.run_id}</div>
                      <div className="text-[11px] text-[var(--muted)] mt-1">Replayed from step {replay.from_step} · {replay.kind}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={replay.status} />
                      {replay.status === 'paused' && (
                        <Button variant="success" icon={ShieldCheck} onClick={() => onApprove(replay.run_id)} disabled={busy}>
                          Approve & resume
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-[12px]">
                      <thead>
                        <tr className="text-[10px] uppercase tracking-wider text-[var(--muted)] border-b border-[var(--border)]">
                          <th className="py-2 text-left font-medium">Check</th>
                          <th className="py-2 text-left font-medium">Original run</th>
                          <th className="py-2 text-left font-medium">Replay</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr className="border-b border-[var(--border)]/60">
                          <td className="py-2.5 text-[var(--muted)]">Currency at step {root}</td>
                          <td className="py-2.5 mono text-[var(--red)]">{origRoot?.input?.currency ?? '—'}</td>
                          <td className="py-2.5 mono text-[var(--green)]">{replayRoot?.input?.currency ?? '—'}</td>
                        </tr>
                        <tr className="border-b border-[var(--border)]/60">
                          <td className="py-2.5 text-[var(--muted)]">Email body</td>
                          <td className="py-2.5 mono text-[var(--red)]">{(origRoot?.output?.body || origFinal?.input?.body || '—').slice(0, 48)}</td>
                          <td className="py-2.5 mono text-[var(--green)]">{(replayRoot?.output?.body || '—').slice(0, 48)}</td>
                        </tr>
                        <tr>
                          <td className="py-2.5 text-[var(--muted)]">Downstream result</td>
                          <td className="py-2.5"><span className="text-[var(--red)]">{origFinal?.status === 'failed' ? 'FAILED' : '—'}</span></td>
                          <td className="py-2.5"><span className="text-[var(--green)]">{replayFinal?.status === 'success' ? 'SUCCESS ✓' : 'PENDING APPROVAL'}</span></td>
                        </tr>
                      </tbody>
                    </table>
                  </div>

                  {replay.status === 'success' && (
                    <div className="mt-4 rounded-lg border border-[var(--green)]/30 bg-[var(--green)]/[.07] px-4 py-3 text-[12px] text-[#6ee7b7] flex items-center gap-2">
                      <ShieldCheck size={15} /> Recovery successful — no duplicate side effects, idempotency key reused.
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </Panel>
    </div>
  )
}

export default function RunDetail({ runId, onBack, onOpenRun, notify }) {
  const [analysis, setAnalysis] = useState(null)
  const [events, setEvents] = useState([])
  const [allRuns, setAllRuns] = useState([])
  const [replayEvents, setReplayEvents] = useState({})
  const [refreshKey, setRefreshKey] = useState(0)
  const [tab, setTab] = useState('timeline')
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [bpTool, setBpTool] = useState('')
  const [bpStep, setBpStep] = useState('')
  const [sessions, setSessions] = useState([])
  const [patchText, setPatchText] = useState('{}')
  const patchSessionRef = useRef(null)
  const [bpInfo, setBpInfo] = useState({ breakpoint_steps: [], breakpoint_tools: [] })

  const load = async () => {
    try {
      const [a, e, r] = await Promise.all([
        api.get(`/runs/${runId}/analysis`),
        api.get(`/runs/${runId}/events`),
        api.get('/runs?limit=100'),
      ])
      setAnalysis(a)
      setEvents(e)
      setAllRuns(r)
      setSelected((prev) => prev ?? a.root_cause?.step ?? e[0]?.step_id ?? null)
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => { load() }, [runId]) // eslint-disable-line react-hooks/exhaustive-deps

  const replays = useMemo(
    () => allRuns.filter((r) => r.parent_run_id === runId && r.kind === 'replay'),
    [allRuns, runId],
  )

  const canReplay = Boolean(
    analysis?.run && (analysis.run.status === 'failed' || analysis.run.status === 'terminated')
    && analysis.root_cause?.step
  ) || replays.length > 0

  const loadSessions = () => {
    api.get('/debug/sessions').then(setSessions).catch(() => {})
    api.get('/debug/breakpoints').then(setBpInfo).catch(() => {})
  }
  useEffect(() => {
    if (tab !== 'timeline') return undefined
    loadSessions()
    const id = setInterval(loadSessions, 1000)
    return () => clearInterval(id)
  }, [tab])
  useEffect(() => {
    // Initialise the patch ONCE per paused run. The session list is polled
    // every second; resetting here would erase what the developer is typing.
    const active = sessions[0]
    if (active && patchSessionRef.current !== active.run_id) {
      patchSessionRef.current = active.run_id
      setPatchText('{}')
    }
  }, [sessions, runId])

  const setBreakpoint = async () => {
    setBusy(true)
    try {
      await api.post('/debug/breakpoints', {
        steps: bpStep.split(',').map((s) => Number(s.trim())).filter(Boolean),
        tools: bpTool.split(',').map((s) => s.trim()).filter(Boolean),
      })
      await loadSessions()
      notify('Breakpoint set — rerun your agent to pause')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const continueSession = async (stepOver = false, ignoreBreakpoints = false) => {
    setBusy(true)
    try {
      let patch = {}
      try { patch = JSON.parse(patchText || '{}') } catch { throw new Error('Patch must be valid JSON') }
      const session = sessions[0]
      if (!session) return
      await api.post('/debug/resume', {
        run_id: session.run_id, patch, step_over: stepOver,
        ignore_breakpoints: ignoreBreakpoints,
      })
      await loadSessions()
      notify(ignoreBreakpoints ? 'Running to the end' : stepOver ? 'Stepped to next tool' : 'Agent continued to next breakpoint')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  useEffect(() => {
    if (tab !== 'replay' || replays.length === 0) return
    Promise.all(replays.map(async (r) => [r.run_id, await api.get(`/runs/${r.run_id}/events`)]))
      .then((pairs) => setReplayEvents(Object.fromEntries(pairs)))
      .catch(() => {})
  }, [tab, replays.length, runId, refreshKey]) // eslint-disable-line react-hooks/exhaustive-deps

  const findRootCause = async () => {
    setBusy(true); setError('')
    try { await api.post(`/runs/${runId}/analyze`); await load(); notify('Analysis refreshed from recorded evidence — no new guess was made') }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  const doReplay = async () => {
    setBusy(true); setError('')
    try {
      const fixes = { currency: 'INR' }
      const result = await api.post(`/runs/${runId}/replay`, {
        from_step: analysis.root_cause.step,
        fixes,
        side_effect_policy: 'require_approval',
      })
      await load()
      setRefreshKey((k) => k + 1)
      setTab('replay')
      notify(result.status === 'paused'
        ? `Replay ${result.run_id} paused at idempotency gate`
        : `Replay ${result.run_id} recovered successfully`)
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  const approve = async (replayId) => {
    setBusy(true); setError('')
    try {
      await api.post(`/runs/${replayId}/approve`)
      await load()
      setRefreshKey((k) => k + 1)
      notify('Side effect approved — email delivered, recovery verified')
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  if (!analysis) return <div className="text-[12px] text-[var(--muted)] p-8">Loading trace…</div>
  const run = analysis.run
  const root = analysis.root_cause?.step
  const selectedEvent = events.find((e) => e.step_id === selected)

  return (
    <div className="fade-up space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <button className="flex items-center gap-2 text-[12px] text-[var(--muted)] hover:text-[var(--text)]" onClick={onBack}>
          <ArrowLeft size={14} /> All runs
        </button>
        <div className="flex flex-wrap gap-2">
          <Button icon={Eye} onClick={() => setTab('graph')}>View causal graph</Button>
          <Button variant="success" icon={RotateCcw} onClick={doReplay} disabled={busy || !canReplay}>Replay</Button>
        </div>
      </div>

      <div className="panel px-5 py-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-[20px] font-semibold">{run.agent_name}</h1>
            <StatusBadge status={run.status} />
          </div>
          <p className="text-[12px] text-[var(--muted)] mt-1">{run.task}</p>
        </div>
        <div className="flex flex-wrap gap-6 text-[12px]">
          <div><span className="text-[var(--muted)]">Run </span><b className="mono">{run.run_id}</b></div>
          <div><span className="text-[var(--muted)]">Steps </span><b className="mono">{run.steps}</b></div>
          <div><span className="text-[var(--muted)]">Cost </span><b className="mono">${Number(run.cost_usd || 0).toFixed(2)}</b></div>
          <div><span className="text-[var(--muted)]">Cause </span><b className="mono text-[var(--amber)]">{root ? `step ${root}` : '—'}</b></div>
        </div>
      </div>

      <ErrorBanner message={error} />

      {run.status === 'paused' && (
        <div className="rounded-lg border border-[var(--violet)]/40 bg-[var(--violet)]/[.08] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[13px] font-semibold text-[#c4b5fd]">This run is paused, not failed</div>
            <div className="text-[11px] text-[var(--muted)] mt-1">
              {run.kind === 'replay'
                ? 'This is a replay waiting for approval before a side effect (email/payment). Open "Replay & recovery" to approve it.'
                : 'This run is waiting at a breakpoint. Use the controls below to inspect and continue it.'}
            </div>
          </div>
          <Button variant="primary" icon={Play} onClick={() => setTab(run.kind === 'replay' ? 'replay' : 'timeline')}>
            {run.kind === 'replay' ? 'Go to Replay & recovery' : 'Inspect this run'}
          </Button>
        </div>
      )}

      <div className="flex gap-1 border-b border-[var(--border)] pb-px overflow-x-auto">
        {TABS.filter((t) => t.id !== 'replay' || canReplay).map((t) => {
          const Icon = t.icon
          return (
            <button key={t.id} className={`tab flex items-center gap-2 ${tab === t.id ? 'tab-active' : ''}`} onClick={() => setTab(t.id)}>
              <Icon size={14} /> {t.label}
            </button>
          )
        })}
      </div>

      {tab === 'timeline' && (
        <div className="space-y-5 fade-up">
          <Panel title="Debug controls" subtitle="Set a breakpoint, then continue or step from right here">
            <div className="flex flex-wrap items-end gap-3">
              <label className="min-w-[180px]">
                <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Tool name</span>
                <input value={bpTool} onChange={(e) => setBpTool(e.target.value)} placeholder="format_confirmation"
                  className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] mono outline-none" />
              </label>
              <label className="min-w-[120px]">
                <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Step</span>
                <input value={bpStep} onChange={(e) => setBpStep(e.target.value)} placeholder="7"
                  className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] mono outline-none" />
              </label>
              <Button icon={Bug} onClick={setBreakpoint} disabled={busy}>Set breakpoint</Button>
              <Button icon={XCircle} onClick={async () => {
                await api.post('/debug/breakpoints', { clear: true })
                await loadSessions()
                notify('Breakpoints cleared')
              }} disabled={busy}>Clear breakpoints</Button>
            </div>
            <div className="text-[10px] text-[var(--muted)] mono mt-3">
              Active: steps [{bpInfo.breakpoint_steps?.join(', ') || 'none'}] · tools [{bpInfo.breakpoint_tools?.join(', ') || 'none'}]
            </div>
            {sessions[0] ? (
              <div className="mt-4 rounded-lg border border-[var(--violet)]/40 bg-[var(--violet)]/[.08] p-4">
                <div className="text-[13px] font-semibold text-[#c4b5fd]">
                  Paused run {sessions[0].run_id}: step {sessions[0].step} — {sessions[0].tool}()
                </div>
                <p className="text-[11px] text-[var(--muted)] mt-1">
                  Original input: <code className="mono">{JSON.stringify(sessions[0].input)}</code>
                </p>
                <p className="text-[11px] text-[var(--muted)] mt-1">
                  Continue runs until the next breakpoint (you have one on <b>{sessions[0].tool}</b>). Step over pauses after one tool. Continue to end ignores breakpoints.
                </p>
                <textarea value={patchText} onChange={(e) => setPatchText(e.target.value)} spellCheck={false}
                  className="w-full mt-3 h-32 json-box mono text-[11px] resize-y" />
                <div className="flex flex-wrap gap-2 mt-3">
                  <Button variant="primary" icon={Play} onClick={() => continueSession(false)} disabled={busy}>Continue</Button>
                  <Button icon={ChevronRight} onClick={() => continueSession(true)} disabled={busy}>Step over</Button>
                  <Button variant="ghost" icon={Play} onClick={() => continueSession(false, true)} disabled={busy}>Continue to end</Button>
                </div>
              </div>
            ) : (
              <p className="text-[11px] text-[var(--muted)] mt-3">
                No paused session. Set a breakpoint above and rerun your agent to pause it.
              </p>
            )}
          </Panel>

          <div className="grid grid-cols-1 lg:grid-cols-[0.9fr_1.1fr] gap-5">
          <Panel title="Execution timeline" subtitle={`${events.length} recorded events`} bodyClass="p-0">
            <div className="p-3 max-h-[560px] overflow-auto">
              {events.map((event) => {
                const isRoot = event.step_id === root
                const isFailed = event.status === 'failed'
                return (
                  <button
                    key={event.step_id}
                    onClick={() => setSelected(event.step_id)}
                    className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition ${selected === event.step_id ? 'bg-white/[.06]' : 'hover:bg-white/[.03]'}`}
                  >
                    <span className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${isFailed ? 'bg-[var(--red)]/15' : isRoot ? 'bg-[var(--amber)]/15' : 'bg-white/[.04]'}`}>
                      {stepIcon(isFailed ? 'failed' : isRoot ? 'warning' : event.status)}
                    </span>
                    <span className="flex-1 min-w-0">
                      <span className="block text-[12px] font-medium truncate">{event.tool}()</span>
                      <span className="block mono text-[10px] text-[var(--muted)]">step {event.step_id} · {(event.duration_ms / 1000).toFixed(2)}s</span>
                    </span>
                    {isRoot && <span className="badge badge-warning !text-[9px]">ROOT</span>}
                    <ChevronRight size={14} className="text-[var(--muted)]" />
                  </button>
                )
              })}
            </div>
          </Panel>
          <StepInspector event={selectedEvent} isRoot={selected === root} onSelect={setSelected} />
          </div>
        </div>
      )}

      {tab === 'graph' && (
        <Panel title="Causal lineage graph" subtitle="Follow the corrupted value from its origin to the visible failure">
          <CausalGraph graph={analysis.causal_graph} onSelectStep={(s) => { setSelected(s); setTab('timeline') }} />
        </Panel>
      )}

      {tab === 'autopsy' && <Autopsy analysis={analysis} onFind={findRootCause} onReplay={doReplay} busy={busy} canReplay={canReplay} />}
      {tab === 'replay' && (
        <ReplayPanel analysis={analysis} events={events} replays={replays} replayEvents={replayEvents} onApprove={approve} busy={busy} />
      )}
    </div>
  )
}
