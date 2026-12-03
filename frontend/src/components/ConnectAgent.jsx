import React, { useState } from 'react'
import { CheckCircle2, Clipboard, FlaskConical, PlugZap } from 'lucide-react'
import { Button, Panel, SectionLabel } from './ui'

const PYTHON = `from agentcrash import AgentCrash

ac = AgentCrash()                    # localhost:8000
ac.start("MyAgent", "my task")

@ac.traced(pause=True)               # breakpoint-able tool
def send_email(body, currency):
    return {"status": "SENT"}

send_email("Refund ₹5,000", "INR")
ac.finish("success")`

const HTTP = `# Works from Rust, Go, Java, JavaScript — anything
POST /api/ingest/start   {"agent_name":"MyAgent"}         -> run_id
POST /api/ingest/event   {"run_id":...,"step_id":1,
                          "tool":"send_email","input":{...},"output":{...}}
POST /api/ingest/finish  {"run_id":...,"status":"failed"}

# Breakpoint before a tool:
POST /api/debug/pause    {"run_id":...,"step":1,
                          "tool":"send_email","input":{...}}`

export default function ConnectAgent({ notify }) {
  const [tab, setTab] = useState('python')

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(tab === 'python' ? PYTHON : HTTP)
      notify('Snippet copied')
    } catch { notify('Select the text and copy manually') }
  }

  return (
    <div className="fade-up space-y-5 max-w-[1100px]">
      <div>
        <div className="text-[11px] uppercase tracking-[.18em] text-[var(--cyan)] font-semibold">Connect your agent</div>
        <h1 className="text-[26px] font-semibold mt-2 tracking-tight">Three lines. No rewrite.</h1>
        <p className="text-[12px] text-[var(--muted)] mt-1">
          Your agent stays yours. AgentCrash only wraps the tool calls that touch the outside world.
        </p>
      </div>

      <Panel title="1 · Add the SDK to your tools" subtitle="Python agents">
        <pre className="json-box mono text-[11px] leading-relaxed">{PYTHON}</pre>
        <Button className="mt-3" icon={Clipboard} onClick={copy}>Copy Python snippet</Button>
      </Panel>

      <Panel title="2 · Not Python? Use three HTTP calls" subtitle="Rust, Go, Java, JavaScript, any framework">
        <pre className="json-box mono text-[11px] leading-relaxed">{HTTP}</pre>
        <div className="flex gap-2 mt-3">
          <Button className={tab === 'http' ? 'tab-active' : ''} onClick={() => { setTab('http'); copy() }} icon={Clipboard}>Copy HTTP snippet</Button>
        </div>
      </Panel>

      <Panel title="3 · Debug it" subtitle="After your agent runs">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {[
            ['Remote debugger', 'Set a breakpoint, then edit the paused input and continue'],
            ['Run detail', 'Timeline → Autopsy → Causal graph → Replay'],
            ['No setup', 'The dashboard refreshes every 3 seconds'],
          ].map(([title, text]) => (
            <div key={title} className="panel-soft p-4">
              <div className="text-[12px] font-medium flex items-center gap-2"><CheckCircle2 size={14} className="text-[var(--green)]" />{title}</div>
              <div className="text-[11px] text-[var(--muted)] mt-2 leading-snug">{text}</div>
            </div>
          ))}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button variant="ghost" icon={PlugZap} onClick={() => notify('Run your agent — its run will appear on the Runs screen')}>Run your agent</Button>
          <Button icon={FlaskConical} onClick={() => notify('Open Remote debugger from the sidebar to set a breakpoint')}>Set a breakpoint</Button>
        </div>
      </Panel>

      <div className="panel-soft p-4 text-[11px] text-[var(--muted)] leading-relaxed">
        Full examples: <span className="mono text-[var(--cyan)]">examples/debug_me_agent.py</span> ·
        <span className="mono text-[var(--cyan)]"> examples/rust_agent/</span> ·
        <span className="mono text-[var(--cyan)]"> docs/DEBUG_YOUR_AGENT.md</span>
      </div>
    </div>
  )
}
