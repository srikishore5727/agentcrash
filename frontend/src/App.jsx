import React, { useCallback, useEffect, useState } from 'react'
import { Bug, CheckCircle2, ChevronRight, PlugZap, Terminal, X } from 'lucide-react'
import { api } from './api'
import Overview, { isRealRun } from './components/Overview'
import ConnectAgent from './components/ConnectAgent'
import RemoteDebugger from './components/RemoteDebugger'
import RunDetail from './components/RunDetail'
import { StatusBadge } from './components/ui'

function Brand() {
  return (
    <div className="flex items-center gap-3 px-5 py-5 border-b border-[var(--border)]">
      <div className="w-9 h-9 rounded-xl bg-[var(--cyan)]/15 border border-[var(--cyan)]/35 flex items-center justify-center">
        <Bug size={19} className="text-[var(--cyan)]" />
      </div>
      <div>
        <div className="text-[15px] font-bold tracking-tight">AgentCrash</div>
        <div className="text-[9px] uppercase tracking-[.18em] text-[var(--muted)]">debug agents like gdb</div>
      </div>
    </div>
  )
}

function NavItem({ icon: Icon, label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-[12px] font-medium transition ${active ? 'bg-[var(--cyan)]/10 text-[var(--cyan)] border border-[var(--cyan)]/25' : 'text-[var(--muted)] hover:bg-white/[.04] hover:text-[var(--text)] border border-transparent'}`}
    >
      <Icon size={15} />
      <span className="flex-1 text-left">{label}</span>
    </button>
  )
}

export default function App() {
  const [overview, setOverview] = useState(null)
  const [view, setView] = useState('overview')
  const [runId, setRunId] = useState(null)
  const [toast, setToast] = useState('')
  const [pausedSessions, setPausedSessions] = useState([])

  const refresh = useCallback(async () => {
    try { setOverview(await api.get('/overview')) }
    catch { /* server may still be starting */ }
  }, [])

  useEffect(() => {
    refresh()
    const id = setInterval(refresh, 3000)
    return () => clearInterval(id)
  }, [refresh])

  useEffect(() => {
    const loadSessions = () =>
      api.get('/debug/sessions').then(setPausedSessions).catch(() => {})
    loadSessions()
    const id = setInterval(loadSessions, 1000)
    return () => clearInterval(id)
  }, [])

  const notify = useCallback((message) => {
    setToast(message)
    setTimeout(() => setToast(''), 4200)
  }, [])

  const openRun = (id) => { setRunId(id); setView('run') }
  const realRuns = (overview?.recent_runs || [])
    .filter((r) => isRealRun(r) && r.kind !== 'replay')
    .slice(0, 6)

  const clearAllTraces = async () => {
    if (!window.confirm('Delete ALL traces? This cannot be undone.')) return
    try {
      await api.delete('/runs')
      await refresh()
      notify('All traces deleted')
    } catch (e) { notify(e.message) }
  }

  const deleteTrace = async (run) => {
    if (!window.confirm(`Delete trace ${run.run_id}?`)) return
    try {
      await api.delete(`/runs/${run.run_id}`)
      await refresh()
      if (runId === run.run_id) setView('overview')
      notify(`Trace ${run.run_id} deleted`)
    } catch (e) { notify(e.message) }
  }

  return (
    <div className="flex h-full min-h-screen">
      <aside className="w-[236px] shrink-0 border-r border-[var(--border)] bg-[#080d17] flex flex-col sticky top-0 h-screen">
        <Brand />
        <nav className="p-3 space-y-1">
          <NavItem icon={Terminal} label="Runs" active={view === 'overview'} onClick={() => setView('overview')} />
          <NavItem icon={Bug} label="Remote debugger" active={view === 'debug'} onClick={() => setView('debug')} />
          <NavItem icon={PlugZap} label="Connect agent" active={view === 'connect'} onClick={() => setView('connect')} />
        </nav>

        <div className="px-3 mt-4">
          <div className="text-[10px] uppercase tracking-[.18em] text-[var(--muted)] font-semibold px-3 mb-2">Your traces</div>
          {realRuns.length === 0 ? (
            <div className="px-3 py-2 text-[11px] text-[var(--muted)] leading-snug">
              No agents connected yet.
            </div>
          ) : realRuns.map((run) => (
            <button key={run.run_id} onClick={() => openRun(run.run_id)}
              className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition ${runId === run.run_id && view === 'run' ? 'bg-white/[.07]' : 'hover:bg-white/[.03]'}`}>
              <span className={`dot ${run.status === 'success' ? 'dot-green' : run.status === 'failed' ? 'dot-red' : 'dot-cyan'}`} />
              <span className="flex-1 min-w-0">
                <span className="block text-[11px] truncate">{run.agent_name}</span>
                <span className="block mono text-[9px] text-[var(--muted)]">{run.run_id}</span>
              </span>
              <ChevronRight size={12} className="text-[var(--muted)]" />
            </button>
          ))}
        </div>

        <div className="mt-auto p-4 border-t border-[var(--border)] text-[10px] text-[var(--muted)] leading-relaxed">
          Local-first · MIT licensed · no cloud, no API key
        </div>
      </aside>

      <main className="flex-1 min-w-0 overflow-auto">
        {pausedSessions[0] && (
          <div className="mx-6 mt-5 rounded-lg border border-[var(--violet)]/45 bg-[var(--violet)]/[.09] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-[13px] font-semibold text-[#c4b5fd]">
                ⏸ Agent paused at step {pausedSessions[0].step} — {pausedSessions[0].tool}()
              </div>
              <div className="text-[11px] text-[var(--muted)] mt-1 mono">
                run {pausedSessions[0].run_id} · open its Timeline to edit data and continue
              </div>
            </div>
            <button
              className="btn btn-primary"
              onClick={() => openRun(pausedSessions[0].run_id)}
            >
              Open debugger
            </button>
          </div>
        )}
        <div className="max-w-[1360px] mx-auto px-6 py-7">
          {view === 'overview' && (
            <Overview
              data={overview}
              onOpenRun={openRun}
              onConnect={() => setView('connect')}
              onClearAll={clearAllTraces}
              onDelete={deleteTrace}
            />
          )}
          {view === 'connect' && <ConnectAgent notify={notify} />}
          {view === 'debug' && <RemoteDebugger notify={notify} />}
          {view === 'run' && runId && (
            <RunDetail runId={runId} onBack={() => setView('overview')} onOpenRun={openRun} notify={notify} />
          )}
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
