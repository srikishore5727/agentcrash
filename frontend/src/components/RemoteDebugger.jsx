import React, { useEffect, useState } from 'react'
import { ArrowRight, Bug, Play, Square } from 'lucide-react'
import { api } from '../api'
import { Button, EmptyState, ErrorBanner, Panel, SectionLabel, StatusBadge } from './ui'

export default function RemoteDebugger({ notify }) {
  const [sessions, setSessions] = useState([])
  const [patches, setPatches] = useState({})
  const [steps, setSteps] = useState('')
  const [tools, setTools] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = () => api.get('/debug/sessions').then(setSessions).catch((e) => setError(e.message))
  useEffect(() => {
    load()
    const id = setInterval(load, 1000)
    return () => clearInterval(id)
  }, [])

  useEffect(() => {
    for (const s of sessions) {
      if (patches[s.run_id] === undefined) {
        // Empty patch by default — a full JSON round-trip would corrupt
        // datetime objects in the agent's real inputs.
        setPatches((p) => ({ ...p, [s.run_id]: '{}' }))
      }
    }
  }, [sessions])

  const saveBreakpoints = async () => {
    setBusy(true)
    try {
      await api.post('/debug/breakpoints', {
        steps: steps.split(',').map((x) => Number(x.trim())).filter(Boolean),
        tools: tools.split(',').map((x) => x.trim()).filter(Boolean),
      })
      notify('Breakpoints set for all agents')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const resume = async (runId, stepOver = false, ignoreBreakpoints = false) => {
    setBusy(true)
    try {
      let patch = {}
      try { patch = JSON.parse(patches[runId] || '{}') } catch { throw new Error('Patch must be valid JSON') }
      await api.post('/debug/resume', {
        run_id: runId, patch, step_over: stepOver,
        ignore_breakpoints: ignoreBreakpoints,
      })
      await load()
      notify(ignoreBreakpoints ? 'Running to the end' : stepOver ? 'Stepping to next tool' : 'Agent continued to next breakpoint')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="fade-up space-y-5">
      <div>
        <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">Remote debugger</div>
        <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Debug any agent, like GDB</h1>
        <p className="text-[12px] text-[var(--muted)] mt-1">
          Set breakpoints once. Any external agent that calls our pause hook will stop here — inspect its input, change it, and continue.
        </p>
      </div>

      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 xl:grid-cols-[340px_1fr] gap-5 items-start">
        <Panel title="Breakpoints" subtitle="Applies to every connected agent">
          <div className="space-y-3">
            <label className="block">
              <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Steps</span>
              <input value={steps} onChange={(e) => setSteps(e.target.value)} placeholder="7, 8"
                className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] mono outline-none" />
            </label>
            <label className="block">
              <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Tools</span>
              <input value={tools} onChange={(e) => setTools(e.target.value)} placeholder="send_email"
                className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] mono outline-none" />
            </label>
            <Button variant="primary" className="w-full" icon={Bug} onClick={saveBreakpoints} disabled={busy}>Set breakpoints</Button>
            <div className="panel-soft p-3">
              <SectionLabel>How your agent pauses</SectionLabel>
              <pre className="text-[10.5px] text-[var(--muted)] leading-relaxed">{`@ac.traced(pause=True)
def send_email(body, currency):
    ...

# or directly:
inputs = ac.breakpoint(8, "send_email", inputs)`}</pre>
            </div>
          </div>
        </Panel>

        <Panel title="Paused agents" subtitle="Live sessions waiting for your decision" bodyClass="p-0">
          <div className="p-4 space-y-4">
            {sessions.length === 0 ? (
              <EmptyState icon={Bug} title="No paused agents"
                hint="Set a breakpoint above, then run an agent that uses @ac.traced(pause=True) or calls ac.breakpoint()." />
            ) : sessions.map((session) => (
              <div key={session.run_id} className="panel-soft p-4 fade-up">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="mono text-[13px] font-semibold">{session.run_id}</div>
                    <div className="text-[11px] text-[var(--muted)] mt-1">
                      Paused before step {session.step} — <b>{session.tool}()</b>
                    </div>
                  </div>
                  <StatusBadge status="paused" />
                </div>
                <p className="text-[11px] text-[var(--muted)] mt-3 leading-snug">
                  Original input: {JSON.stringify(session.input)}
                </p>
                <p className="text-[11px] text-[var(--muted)] mt-1 leading-snug">
                  Write only the fields you want to change. Leave {'{}'} to continue unchanged. The tool has not run yet.
                </p>
                <textarea
                  value={patches[session.run_id] || ''}
                  onChange={(e) => setPatches((p) => ({ ...p, [session.run_id]: e.target.value }))}
                  spellCheck={false}
                  className="w-full mt-3 h-36 json-box mono text-[11px] resize-y"
                />
                <div className="flex flex-wrap gap-2 mt-3">
                  <Button variant="primary" icon={Play} onClick={() => resume(session.run_id)} disabled={busy}>Continue</Button>
                  <Button icon={ArrowRight} onClick={() => resume(session.run_id, true)} disabled={busy}>Step over</Button>
                  <Button variant="ghost" icon={Play} onClick={() => resume(session.run_id, false, true)} disabled={busy}>Continue to end</Button>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  )
}
