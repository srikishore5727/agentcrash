# Connect a normal multi-file agent

No refund agent. No special demo. This is a startup-style agent with tools spread across files:

```
startup_agent/
├── agent.py
├── tools/
│   ├── discovery.py     (search_docs, read_doc)
│   └── actions.py       (write_summary, send_report)
└── docs/guide.txt
```

## 1. Clone and start AgentCrash

```bash
git clone https://github.com/srikishore5727/agentcrash.git
cd agentcrash
python backend/run.py
```

Browser: `http://localhost:8000`

## 2. In YOUR agent, add three lines

```python
from agentcrash import AgentCrash, instrument

ac = AgentCrash()                       # 1. connect
run_id = ac.start("MyAgent", "task")    # 2. start a run

tools = instrument(my_tools_module, client=ac, pause=True)  # 3. wrap ALL tools in that file
```

Side effects are detected automatically from tool names (`send`, `pay`, `write`, `delete`, `post`, etc.). You don't configure them.

Call `instrument()` once per file that contains tools. Every public function in that file is now:

- recorded with its input and output
- breakpoint-able (`pause=True`)
- gated if it is a side effect (`side_effect_names={...}`)

Then call `ac.finish("success")` at the end.

## 3. Run this example

```bash
cd examples/startup_agent
python agent.py
```

The dashboard refreshes automatically. You will see:

```
search_docs → read_doc → write_summary → send_report
```

Click the run → **Timeline** → each step shows input, output, latency, cost and source.

## 4. Use the debugger

- **Remote debugger** → set tool `read_doc` → run again → agent pauses
- Edit the JSON (`filename`) → **Continue** → it reads a different file
- **Autopsy** → root cause + evidence if something failed
- **Causal graph** → how a value travelled through the files
- **Replay** → restart from a safe checkpoint; `send_report` waits for approval

## 5. Multi-agent / multi-file

`instrument()` works on any module, class or object. Do it once per file:

```python
db_tools = instrument(my_app.db_tools, client=ac)
api_tools = instrument(my_app.api_tools, client=ac, side_effect_names={"charge", "email"})
llm_tools = instrument(my_app.llm_tools, client=ac)
```

All calls land in the same `run_id`, so the dashboard shows one trace from start to finish.

---

**That's the whole integration.** No framework changes, no rewriting the agent, no API key for AgentCrash.
