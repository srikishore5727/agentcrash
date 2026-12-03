import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity, Bug, CheckCircle2, ChevronRight, Clock, FileText, FlaskConical,
  GitBranch, LayoutDashboard, Radio, RotateCcw, ShieldCheck, Terminal, X,
} from 'lucide-react'
import { api } from './api'
import Overview from './components/Overview'
import AgentLab from './components/AgentLab'
import RemoteDebugger from './components/RemoteDebugger'
import RunDetail from './components/RunDetail'
import LiveMonitor from './components/LiveMonitor'
import { Panel, StatusBadge } from './components/ui'

function Brand() {
  return (
    <div className="flex items-center gap-3 px-5 py-5 border-b border-[var(--border)]">
      <div className="w-9 h-9 rounded-xl bg-[var(--cyan)]/15 border border-[var(--cyan)]/35 flex items-center justify-center">
        <Bug size={19} className="text-[var(--cyan)]" />
      </div>
      <div>
        <div className="text-[15px] font-bold tracking-tight">AgentCrash</div>
        <div className="text-[9px] uppercase tracking-[.18em] text-[var(--muted)]">v3.0 · open source</div>
      </div>
    </div>
  )
}

function NavItem({ icon: Icon, label, active, onClick, badge }) {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-[12px] font-medium transition ${active ? 'bg-[var(--cyan)]/10 text-[var(--cyan)] border border-[var(--cyan)]/25' : 'text-[var(--muted)] hover:bg-white/[.04] hover:text-[var(--text)] border border-transparent'}`}
    >
      <Icon size={15} />
      <span className="flex-1 text-left">{label}</span>
      {badge != null && <span className="mono text-[10px] opacity-70">{badge}</span>}
    </button>
  )
}

function ContractsView({ contracts }) {
  return (
    <div className="fade-up space-y-5">
      <div>
        <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">Verified, not guessed</div>
        <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Contract engine</h1>
        <p className="text-[12px] text-[var(--muted)] mt-1">
          Deterministic rules turn a recorded trace into evidence. AI interpretation is optional and never treated as ground truth.
        </p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {(contracts || []).map((c) => (
          <Panel key={c.id} title={`${c.id} · ${c.name}`} subtitle={c.detects}>
            <p className="text-[12px] leading-relaxed text-[var(--muted)]">{c.rule}</p>
            <div className="mt-4 flex items-center gap-2 text-[11px] text-[var(--cyan)]">
              <ShieldCheck size={13} /> emits <span className="mono">{c.kind}</span>
            </div>
          </Panel>
        ))}
      </div>
      <Panel title="Evidence vs interpretation">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="panel-soft p-4">
            <div className="text-[12px] font-semibold text-[var(--green)] flex items-center gap-2"><CheckCircle2 size={14} /> Factual trace</div>
            <p className="text-[12px] text-[var(--muted)] mt-2 leading-relaxed">
              Tool names, inputs, outputs, timestamps, errors and value lineage are recorded before each step advances. They are not opinions.
            </p>
          </div>
          <div className="panel-soft p-4">
            <div className="text-[12px] font-semibold text-[var(--amber)] flex items-center gap-2"><FileText size={14} /> Diagnosis</div>
            <p className="text-[12px] text-[var(--muted)] mt-2 leading-relaxed">
              Root cause is a hypothesis verified by contracts and shown with an evidence chain and confidence. It is deliberately separate from the trace.
            </p>
          </div>
        </div>
      </Panel>
    </div>
  )
}

export default function App() {
  const [overview, setOverview] = useState(null)
  const [view, setView] = useState('overview')
  const [runId, setRunId] = useState(null)
  const [busy, setBusy] = useState(false)
  const [toast, setToast] = useState('')

  const refresh = useCallback(async () => {
    try { setOverview(await api.get('/overview')) }
    catch { /* server may still be starting */ }
  }, [])

  useEffect(() => {
    refresh()
    // External agents (VS Code, Rust, JS, any framework) write events
    // straight to SQLite; poll so their runs appear live in the dashboard.
    const id = setInterval(refresh, 3000)
    return () => clearInterval(id)
  }, [refresh])

  const notify = useCallback((message) => {
    setToast(message)
    setTimeout(() => setToast(''), 4200)
  }, [])

  const runFailure = async () => {
    setBusy(true)
    try {
      const result = await api.post('/demo/failure')
      await refresh()
      setRunId(result.run_id)
      setView('run')
      notify(`New failure recorded: ${result.run_id}`)
    } catch (e) { notify(e.message) }
    finally { setBusy(false) }
  }

  const startLoop = async () => {
    setBusy(true)
    try {
      await api.post('/demo/loop/start')
      await refresh()
      setView('live')
      notify('Live agent started')
    } catch (e) { notify(e.message) }
    finally { setBusy(false) }
  }

  const reset = async () => {
    setBusy(true)
    try {
      await api.post('/demo/reset')
      await refresh()
      setView('overview')
      setRunId(null)
      notify('Demo data reset')
    } catch (e) { notify(e.message) }
    finally { setBusy(false) }
  }

  const openRun = (id) => { setRunId(id); setView('run') }

  return (
    <div className="flex h-full min-h-screen">
      <aside className="w-[236px] shrink-0 border-r border-[var(--border)] bg-[#080d17] flex flex-col sticky top-0 h-screen">
        <Brand />
        <nav className="p-3 space-y-1">
          <NavItem icon={LayoutDashboard} label="Overview" active={view === 'overview'} onClick={() => setView('overview')} />
          <NavItem icon={FlaskConical} label="Agent lab" active={view === 'lab'} onClick={() => setView('lab')} />
          <NavItem icon={Bug} label="Remote debugger" active={view === 'debug'} onClick={() => setView('debug')} />
          <NavItem icon={Radio} label="Live monitor" active={view === 'live'} onClick={() => setView('live')} badge={overview?.active_agents || 0} />
          <NavItem icon={GitBranch} label="Contract engine" active={view === 'contracts'} onClick={() => setView('contracts')} />
        </nav>

        <div className="px-3 mt-4">
          <div className="text-[10px] uppercase tracking-[.18em] text-[var(--muted)] font-semibold px-3 mb-2">Recent traces</div>
          <div className="space-y-1 max-h-[42vh] overflow-auto">
            {(overview?.recent_runs || []).slice(0, 7).map((run) => (
              <button
                key={run.run_id}
                onClick={() => openRun(run.run_id)}
                className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition ${runId === run.run_id && view === 'run' ? 'bg-white/[.07]' : 'hover:bg-white/[.03]'}`}
              >
                <span className={`dot ${run.status === 'success' ? 'dot-green' : run.status === 'failed' ? 'dot-red' : run.status === 'running' ? 'dot-cyan' : 'dot-amber'}`} />
                <span className="flex-1 min-w-0">
                  <span className="block text-[11px] truncate">{run.agent_name}</span>
                  <span className="block mono text-[9px] text-[var(--muted)]">{run.run_id}</span>
                </span>
                <ChevronRight size={12} className="text-[var(--muted)]" />
              </button>
            ))}
          </div>
        </div>

        <div className="mt-auto p-4 border-t border-[var(--border)]">
          <div className="panel-soft p-3">
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Positioning</div>
            <div className="text-[11px] mt-1 leading-snug">AI agent debugging & recovery — not another observability dashboard.</div>
            <div className="text-[10px] text-[var(--cyan)] mt-2 mono">$0 infra · 100% local</div>
          </div>
        </div>
      </aside>

      <main className="flex-1 min-w-0 overflow-auto">
        <div className="max-w-[1440px] mx-auto px-6 py-7">
          {view === 'overview' && (
            <Overview
              data={overview}
              onOpenRun={openRun}
              onRunFailure={runFailure}
              onStartLoop={startLoop}
              onReset={reset}
              busy={busy}
              onOpenLive={() => setView('live')}
              onOpenLab={() => setView('lab')}
            />
          )}
          {view === 'run' && runId && (
            <RunDetail runId={runId} onBack={() => setView('overview')} onOpenRun={openRun} notify={notify} />
          )}
          {view === 'lab' && <AgentLab onOpenRun={openRun} notify={notify} />}
          {view === 'debug' && <RemoteDebugger notify={notify} />}
          {view === 'live' && <LiveMonitor onOpenRun={openRun} notify={notify} />}
          {view === 'contracts' && <ContractsView contracts={overview?.contracts} />}
          <footer className="mt-10 pt-5 border-t border-[var(--border)] flex flex-wrap items-center justify-between gap-3 text-[10px] text-[var(--muted)]">
            <span className="flex items-center gap-2"><Terminal size={12} /> AgentCrash · Debug AI agents like you debug software.</span>
            <span className="flex items-center gap-3"><Clock size={12} /> flight recorder <Activity size={12} /> root cause <RotateCcw size={12} /> recovery</span>
          </footer>
        </div>
      </main>

      {toast && (
        <div className="fixed bottom-6 right-6 z-50 panel px-4 py-3 text-[12px] flex items-center gap-3 max-w-[420px] fade-up">
          <CheckCircle2 size={16} className="text-[var(--green)] shrink-0" />
          <span className="flex-1">{toast}</span>
          <button onClick={() => setToast('')} className="text-[var(--muted)] hover:text-[var(--text)]"><X size={14} /></button>
        </div>
      )}
    </div>
  )
}
