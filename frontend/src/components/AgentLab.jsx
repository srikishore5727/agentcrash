import React, { useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, ArrowRight, Bug, CheckCircle2, Clipboard, Code2,
  Cpu, FlaskConical, Play, RotateCcw, Square, XCircle,
} from 'lucide-react'
import { api } from '../api'
import { StepInspector } from './RunDetail'
import { Button, Confidence, ErrorBanner, Panel, SectionLabel, StatusBadge } from './ui'

const SNIPPETS = {
  python: `from agentcrash import AgentCrash

ac = AgentCrash()                      # localhost:8000
run_id = ac.start("MyAgent", "do the task")

@ac.traced
def my_tool(value):
    return {"value": value * 2}       # dicts become trace output

try:
    my_tool(21)
    ac.finish("success")
except Exception as exc:
    ac.finish("failed", error=str(exc))

# open http://localhost:8000 -> your run is already there`,
  curl: `# 1. start a run
curl -s -X POST localhost:8000/api/ingest/start \\
  -H 'Content-Type: application/json' \\
  -d '{"agent_name":"MyAgent","task":"do the task"}'

# 2. record steps from ANY language
curl -s -X POST localhost:8000/api/ingest/event \\
  -H 'Content-Type: application/json' \\
  -d '{"run_id":"run_XXXX","step_id":1,"tool":"search",
       "input":{"q":"refund"},"output":{"results":8},"duration_ms":120}'

# 3. finish -> automatic root-cause analysis
curl -s -X POST localhost:8000/api/ingest/finish \\
  -H 'Content-Type: application/json' \\
  -d '{"run_id":"run_XXXX","status":"failed","error":"INVALID_CURRENCY"}'

# or send the whole trace in one call: POST /api/ingest/run`,
  javascript: `const base = "http://localhost:8000/api/ingest";
const json = { "Content-Type": "application/json" };

const { run_id } = await (await fetch(base + "/start", {
  method: "POST", headers: json,
  body: JSON.stringify({ agent_name: "MyAgent" })
})).json();

await fetch(base + "/event", {
  method: "POST", headers: json,
  body: JSON.stringify({ run_id, step_id: 1, tool: "search",
    input: { q: "refund" }, output: { results: 8 } })
});

await fetch(base + "/finish", {
  method: "POST", headers: json,
  body: JSON.stringify({ run_id, status: "success" })
});`,
}

function Field({ label, value, onChange, type = 'text', placeholder }) {
  return (
    <label className="block">
      <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">{label}</span>
      <input
        type={type}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] outline-none focus:border-[var(--cyan)]/60"
      />
    </label>
  )
}

function stepIcon(status) {
  if (status === 'failed') return <XCircle size={14} className="text-[var(--red)]" />
  return <CheckCircle2 size={14} className="text-[var(--green)]" />
}

export default function AgentLab({ onOpenRun, notify }) {
  const [form, setForm] = useState({
    customer_id: '1827', order_id: '9281', amount: '5000',
    currency: 'INR', to: 'asha@example.com', inject_bug: true,
    delay: '0.55', scenario: 'refund',
  })
  const [scenarios, setScenarios] = useState({})
  const [status, setStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [lang, setLang] = useState('python')
  const [bpSteps, setBpSteps] = useState('7')
  const [bpTools, setBpTools] = useState('')
  const [patchText, setPatchText] = useState('{}')

  const load = () => api.get('/lab/status').then(setStatus).catch((e) => setError(e.message))
  useEffect(() => {
    load()
    api.get('/scenarios').then(setScenarios).catch(() => {})
  }, []) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!status?.running) return undefined
    const id = setInterval(load, 400)
    return () => clearInterval(id)
  }, [status?.running])
  useEffect(() => {
    if (status?.debugger?.paused && status.debugger.pending) {
      setPatchText(JSON.stringify(status.debugger.pending.input, null, 2))
    }
  }, [status?.debugger?.paused, status?.debugger?.pending?.step])

  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }))

  const saveBreakpoints = async (clear = false) => {
    setBusy(true)
    try {
      const steps = bpSteps.split(',').map((s) => Number(s.trim())).filter(Boolean)
      const tools = bpTools.split(',').map((s) => s.trim()).filter(Boolean)
      await api.post('/debug/breakpoints', { steps, tools, clear })
      await load()
      notify(clear ? 'Breakpoints cleared' : `Breakpoints set: steps ${steps.join(', ') || '—'}, tools ${tools.join(', ') || '—'}`)
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const resume = async (stepOver = false) => {
    setBusy(true)
    try {
      let patch = {}
      try { patch = JSON.parse(patchText || '{}') } catch { throw new Error('Patch must be valid JSON') }
      await api.post('/debug/resume', { patch, step_over: stepOver })
      await load()
      notify(stepOver ? 'Stepped to the next breakpoint' : 'Agent continued with patched input')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const start = async () => {
    setBusy(true); setError(''); setSelected(null)
    try {
      await api.post('/lab/start', {
        ...form,
        amount: Number(form.amount) || 5000,
        delay: Number(form.delay) || 0.55,
        scenario: form.scenario,
      })
      await load()
      notify('Live agent started — watch each tool call appear in real time')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const stop = async () => {
    setBusy(true)
    try { await api.post('/lab/stop'); await load(); notify('Agent stopped by operator') }
    catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const replay = async () => {
    if (!status?.run_id) return
    setBusy(true)
    try {
      const scenario = status.scenario || form.scenario
      if (scenario === 'loop') {
        notify('Loops are handled by the kill switch — replay a safe checkpoint from the trace instead')
        return
      }
      const fixes = scenario === 'stale' ? { amount: 3000 } : { currency: 'INR' }
      const result = await api.post(`/runs/${status.run_id}/replay`, {
        from_step: status.analysis?.root_cause?.step || 7,
        fixes,
        side_effect_policy: 'require_approval',
      })
      notify(`Replay ${result.run_id} created — approve the side effect to finish recovery`)
      onOpenRun(status.run_id)
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }

  const copy = async () => {
    try { await navigator.clipboard.writeText(SNIPPETS[lang]); notify('Snippet copied') }
    catch { notify('Copy unavailable — select the text manually') }
  }

  const run = status?.run
  const events = status?.events || []
  const analysis = status?.analysis
  const root = analysis?.root_cause?.step
  const selectedEvent = events.find((e) => e.step_id === selected)

  return (
    <div className="fade-up space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">Live agent lab</div>
          <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Run it. Break it. Debug it.</h1>
          <p className="text-[12px] text-[var(--muted)] mt-1">
            A real agent executes instrumented Python tools in real time. Inject the currency fault, watch the trace land step by step, then diagnose and replay it.
          </p>
        </div>
        <div className="flex gap-2">
          {run?.status === 'running' ? (
            <Button variant="danger" icon={Square} onClick={stop} disabled={busy}>Stop agent</Button>
          ) : (
            <Button variant="primary" icon={Play} onClick={start} disabled={busy}>Run live agent</Button>
          )}
        </div>
      </div>

      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 xl:grid-cols-[340px_1fr] gap-5 items-start">
        <div className="space-y-5">
          <Panel title="Scenario controls" subtitle="These values are passed into real tool calls">
            <div className="space-y-3">
              <label className="block">
                <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Agent to run</span>
                <select
                  value={form.scenario}
                  onChange={(e) => setForm((f) => ({ ...f, scenario: e.target.value }))}
                  className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] outline-none focus:border-[var(--cyan)]/60"
                >
                  {Object.entries(scenarios).map(([key, meta]) => (
                    <option key={key} value={key}>{meta.label}</option>
                  ))}
                </select>
                <span className="block text-[10px] text-[var(--muted)] mt-1.5 leading-snug">
                  {scenarios[form.scenario]?.description || 'Instrumented tools with an injectable fault'}
                </span>
              </label>
              <Field label="Customer ID" value={form.customer_id} onChange={set('customer_id')} />
              <Field label="Order ID" value={form.order_id} onChange={set('order_id')} />
              <div className="grid grid-cols-2 gap-3">
                <Field label="Amount" value={form.amount} onChange={set('amount')} type="number" />
                <label className="block">
                  <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Currency</span>
                  <select
                    value={form.currency}
                    onChange={(e) => setForm((f) => ({ ...f, currency: e.target.value }))}
                    className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] outline-none"
                  >
                    {['INR', 'USD', 'EUR', 'GBP'].map((c) => <option key={c}>{c}</option>)}
                  </select>
                </label>
              </div>
              <Field label="Email to" value={form.to} onChange={set('to')} />
              <Field label="Step delay (seconds)" value={form.delay} onChange={set('delay')} type="number" placeholder="0.55" />

              <label className="flex items-start gap-3 panel-soft p-3 cursor-pointer">
                <input
                  type="checkbox" checked={form.inject_bug}
                  onChange={(e) => setForm((f) => ({ ...f, inject_bug: e.target.checked }))}
                  className="mt-0.5 accent-[var(--amber)]"
                />
                <span>
                  <span className="block text-[12px] font-medium">Inject currency bug</span>
                  <span className="block text-[11px] text-[var(--muted)] mt-1 leading-snug">
                    generate_email silently converts INR → USD. Turn off for a clean run.
                  </span>
                </span>
              </label>

              <div className="pt-1 text-[10px] text-[var(--muted)] mono">
                runtime=SDK · breakpoints=live · framework=none
              </div>
            </div>
          </Panel>

          <Panel title="Debugger" subtitle="Pause before a step, inspect variables, patch data, continue">
            <div className="space-y-3">
              <label className="block">
                <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Breakpoint steps</span>
                <input
                  value={bpSteps}
                  onChange={(e) => setBpSteps(e.target.value)}
                  placeholder="7, 8"
                  className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] outline-none focus:border-[var(--cyan)]/60 mono"
                />
              </label>
              <label className="block">
                <span className="block text-[10px] uppercase tracking-wider text-[var(--muted)] mb-1.5">Breakpoint tools</span>
                <input
                  value={bpTools}
                  onChange={(e) => setBpTools(e.target.value)}
                  placeholder="send_email, generate_email"
                  className="w-full bg-[#070c16] border border-[var(--border)] rounded-lg px-3 py-2 text-[12px] outline-none focus:border-[var(--cyan)]/60 mono"
                />
              </label>
              <div className="flex gap-2">
                <Button className="flex-1" icon={Bug} onClick={() => saveBreakpoints(false)} disabled={busy}>Set</Button>
                <Button className="flex-1" icon={XCircle} onClick={() => saveBreakpoints(true)} disabled={busy}>Clear</Button>
              </div>
              <div className="panel-soft p-3">
                <SectionLabel>Active breakpoints</SectionLabel>
                <div className="text-[11px] mono text-[var(--muted)]">
                  steps: {status?.debugger?.breakpoint_steps?.join(', ') || 'none'}
                </div>
                <div className="text-[11px] mono text-[var(--muted)] mt-1">
                  tools: {status?.debugger?.breakpoint_tools?.join(', ') || 'none'}
                </div>
              </div>
              <div className="panel-soft p-3 max-h-[160px] overflow-auto">
                <SectionLabel>Watch variables</SectionLabel>
                {Object.entries(status?.debugger?.variables || {}).length === 0 ? (
                  <div className="text-[11px] text-[var(--muted)]">No variables captured yet.</div>
                ) : Object.entries(status.debugger.variables).map(([key, value]) => (
                  <div key={key} className="kv">
                    <span className="kv-key mono">{key}</span>
                    <span className="kv-val mono truncate max-w-[150px]">{JSON.stringify(value)}</span>
                  </div>
                ))}
              </div>
              <div className="text-[10px] text-[var(--muted)] leading-snug">
                Tip: set a breakpoint, then edit the JSON in the pause card to change a value before the tool runs.
              </div>
            </div>
          </Panel>

          <Panel title="Use with your own agent" subtitle="Three ways to connect — no server changes" bodyClass="p-0">
            <div className="px-5 pt-4">
              <div className="flex gap-1">
                {['python', 'curl', 'javascript'].map((k) => (
                  <button key={k} className={`tab ${lang === k ? 'tab-active' : ''}`} onClick={() => setLang(k)}>{k}</button>
                ))}
              </div>
            </div>
            <div className="p-4">
              <pre className="json-box mono text-[10.5px] leading-relaxed max-h-[260px]">{SNIPPETS[lang]}</pre>
              <Button className="mt-3 w-full" icon={Clipboard} onClick={copy}>Copy snippet</Button>
            </div>
          </Panel>
        </div>

        <div className="space-y-5">
          {run ? (
            <>
              <div className="panel px-5 py-4 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <span className="mono text-[13px] font-semibold">{run.run_id}</span>
                    <StatusBadge status={run.status} />
                    {run.status === 'running' && <span className="dot dot-cyan pulse" />}
                  </div>
                  <div className="text-[11px] text-[var(--muted)] mt-1">{run.task}</div>
                </div>
                <div className="flex flex-wrap gap-5 text-[12px]">
                  <div><span className="text-[var(--muted)]">Steps </span><b className="mono">{run.steps}</b></div>
                  <div><span className="text-[var(--muted)]">Cost </span><b className="mono">${Number(run.cost_usd || 0).toFixed(2)}</b></div>
                  <div><span className="text-[var(--muted)]">Source </span><b className="mono">{run.scenario}</b></div>
                </div>
              </div>

              {run.status === 'running' && (
                <div className="rounded-lg border border-[var(--cyan)]/30 bg-[var(--cyan)]/[.07] px-4 py-3 text-[12px] text-[#67e8f9] flex items-center gap-2">
                  <Activity size={15} className="pulse" /> Agent executing — events stream into the trace live
                </div>
              )}

              {status?.debugger?.paused && status.debugger.pending && (
                <div className="rounded-xl border border-[var(--violet)]/45 bg-[var(--violet)]/[.08] p-5 fade-up">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-[10px] uppercase tracking-[.18em] text-[var(--violet)] font-semibold">Breakpoint hit</div>
                      <div className="text-[16px] font-semibold mt-1">
                        Paused before step {status.debugger.pending.step} — {status.debugger.pending.tool}()
                      </div>
                    </div>
                    <span className="badge badge-violet">PAUSED</span>
                  </div>
                  <p className="text-[11px] text-[var(--muted)] mt-2">
                    Edit the JSON below to change this step's input, then continue. This is live data manipulation — the agent has not executed this step yet.
                  </p>
                  <textarea
                    value={patchText}
                    onChange={(e) => setPatchText(e.target.value)}
                    spellCheck={false}
                    className="w-full mt-3 h-32 json-box mono text-[11px] resize-y"
                  />
                  <div className="flex flex-wrap gap-2 mt-3">
                    <Button variant="primary" icon={Play} onClick={() => resume(false)} disabled={busy}>Continue</Button>
                    <Button icon={ArrowRight} onClick={() => resume(true)} disabled={busy}>Step over</Button>
                    <Button variant="danger" icon={Square} onClick={stop} disabled={busy}>Stop</Button>
                  </div>
                </div>
              )}

              {analysis && root && run.status !== 'running' && (
                <div className="rounded-xl border border-[var(--amber)]/35 bg-[var(--amber)]/[.07] p-5">
                  <div className="text-[10px] uppercase tracking-[.18em] text-[var(--amber)] font-semibold">Diagnosis</div>
                  <div className="text-[16px] font-semibold mt-2">{analysis.root_cause.summary}</div>
                  <div className="flex flex-wrap items-center gap-8 mt-4">
                    <div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Origin</div>
                      <div className="mono text-[13px] text-[var(--amber)] mt-1">step {root}</div>
                    </div>
                    <div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Visible failure</div>
                      <div className="mono text-[13px] text-[var(--red)] mt-1">step {analysis.causal_graph?.failure_step ?? '—'}</div>
                    </div>
                    <div>
                      <div className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Confidence</div>
                      <div className="mt-2"><Confidence value={analysis.root_cause.confidence} /></div>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2 mt-5">
                    <Button variant="success" icon={RotateCcw} onClick={replay} disabled={busy}>Replay from step {root}</Button>
                    <Button icon={ArrowRight} onClick={() => onOpenRun(run.run_id)}>Open full autopsy</Button>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 lg:grid-cols-[0.9fr_1.1fr] gap-5">
                <Panel title="Live execution timeline" subtitle={`${events.length} events recorded`} bodyClass="p-0">
                  <div className="p-3 max-h-[480px] overflow-auto">
                    {events.map((event) => (
                      <button
                        key={event.step_id}
                        onClick={() => setSelected(event.step_id)}
                        className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left transition ${selected === event.step_id ? 'bg-white/[.06]' : 'hover:bg-white/[.03]'}`}
                      >
                        <span className={`w-6 h-6 rounded-lg flex items-center justify-center ${event.status === 'failed' ? 'bg-[var(--red)]/15' : 'bg-white/[.04]'}`}>
                          {stepIcon(event.status)}
                        </span>
                        <span className="flex-1 min-w-0">
                          <span className="block text-[12px] truncate">{event.tool}</span>
                          <span className="block mono text-[10px] text-[var(--muted)]">step {event.step_id} · {(event.duration_ms / 1000).toFixed(2)}s</span>
                        </span>
                        {event.checkpoint && <span className="badge badge-neutral !text-[9px]">CP</span>}
                      </button>
                    ))}
                    {events.length === 0 && (
                      <div className="text-[12px] text-[var(--muted)] text-center py-10">No events yet — run the agent.</div>
                    )}
                  </div>
                </Panel>
                <StepInspector event={selectedEvent} isRoot={selected === root} onSelect={setSelected} />
              </div>
            </>
          ) : (
            <Panel>
              <div className="flex flex-col items-center justify-center py-20 text-center">
                <FlaskConical size={30} className="text-[var(--cyan)] mb-4" />
                <p className="font-medium">No live run yet</p>
                <p className="text-[12px] text-[var(--muted)] mt-1 max-w-md">
                  Configure the scenario on the left and click <b>Run live agent</b>. Every tool call will appear here as it happens.
                </p>
                <div className="mt-5"><Button variant="primary" icon={Play} onClick={start} disabled={busy}>Run live agent</Button></div>
              </div>
            </Panel>
          )}
        </div>
      </div>
    </div>
  )
}
