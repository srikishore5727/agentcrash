# Connect YOUR multi-file agent to AgentCrash

No demo agents. No refund example. This is the exact procedure for your own real agent.

All traces are currently cleared — the dashboard is empty until your agent runs.

---

## STEP 1 — Start AgentCrash

In the cloned repo:

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Browser: `http://localhost:8000` → **Runs** → "No agents connected yet".

---

## STEP 2 — Install the SDK in your agent's environment

Your agent can live anywhere. Point pip at our `sdk` folder:

```bash
pip install -e C:\Users\sriki\agentcrash\sdk
```

Or, from your agent's `main.py`:

```python
import sys
sys.path.insert(0, r"C:\Users\sriki\agentcrash\sdk")
```

---

## STEP 3 — Start a run in your agent's entry file

In the file where your agent loop begins (`main.py`, `run.py`, etc.):

```python
from agentcrash import AgentCrash, instrument

ac = AgentCrash()                          # talks to localhost:8000
run_id = ac.start("MyAgent", "their task") # one run = one full investigation
print("AgentCrash run:", run_id)
```

---

## STEP 4 — Wrap every tools file (one line per file)

Suppose your agent has:

```
my_agent/
├── main.py
├── tools/
│   ├── search.py     → search_db, fetch_url
│   └── actions.py    → send_email, write_db
```

In `main.py`:

```python
from my_agent.tools import search, actions

# Wrap ALL public functions in each file.
t_search = instrument(search, client=ac, pause=True)
t_actions = instrument(actions, client=ac, pause=True)
```

You do **not** list side-effect tools. AgentCrash detects them from names like `send`, `email`, `pay`, `charge`, `write`, `save`, `delete`, `post`, `publish`, `commit`. Replay pauses before those automatically. If your names are unusual, you can override with `side_effect_names={"my_tool"}`.

Now use the wrapped versions in your loop:

```python
docs = t_search.search_db("order 9281")
page = t_search.fetch_url("https://example.com")
t_actions.send_email("user@example.com", "Done")
```

Every call is traced. `pause=True` makes it breakpoint-able. Side effects are gated on replay.

**Rule:** any tool call that must appear in the trace has to go through `t_search` / `t_actions`, not the original module.

---

## STEP 5 — Record LLM decisions (if you call a model API)

After each model response:

```python
from agentcrash import price_usage

usage = response.usage
ac.event(
    "llm_call",
    {"model": "gpt-4o-mini", "messages": len(messages)},
    {
        "content": message.content or "",
        "tool_calls": [tc.function.name for tc in (message.tool_calls or [])],
    },
    cost_usd=price_usage(
        "gpt-4o-mini",
        usage.prompt_tokens,
        usage.completion_tokens,
    ),
    cost_source="measured",
)
```

If you don't use an LLM API, skip this step — tool calls alone are enough.

---

## STEP 6 — Finish the run

```python
try:
    run_agent(...)          # your existing loop
    ac.finish("success")
except Exception as exc:
    ac.finish("failed", error=str(exc))
    raise
```

---

## STEP 7 — Run your agent and open the trace

```bash
python -m my_agent.main
```

The dashboard refreshes automatically every 3 seconds. Click **Runs** → your run.

You now see the full flow across all files in one timeline.

---

## STEP 8 — Traceback (find what went wrong)

1. Open the run → **Timeline**
2. Find the first red/failed step
3. Click it → **Step inspector** shows:
   - input, output, error, latency, cost, checkpoint, side effect
4. Click earlier steps to see what data led there

---

## STEP 9 — Breakpoints and live control

1. Sidebar → **Remote debugger**
2. Enter a tool name (e.g. `send_email`) or step number → **Set breakpoints**
3. Run your agent again
4. It pauses before that tool. The browser shows the exact input JSON
5. Edit the JSON to change a value
6. Click:
   - **Continue** — agent continues with patched data
   - **Step over** — advances one step then pauses again

This is GDB-style `break`, `set var`, `continue`, `next`.

---

## STEP 10 — Root cause and evidence

Open the run → **Autopsy**:
- cause of failure
- origin step vs visible failure step
- evidence chain with exact values

Open **Causal graph**:
- red arc = where a value diverged
- shows propagation to the final error

---

## STEP 11 — Replay safely

Autopsy → **Replay from step N**:
- safe prefix replayed offline
- side effects pause at the idempotency gate
- click **Approve & resume**
- compare original FAILED vs replay SUCCESS

---

## Non-Python agents

Same idea, three HTTP calls:

```
POST /api/ingest/start   {"agent_name":"MyAgent","task":"..."}  → run_id
POST /api/ingest/event   {"run_id":..., "step_id":1, "tool":"...", "input":{}, "output":{}}
POST /api/ingest/finish  {"run_id":..., "status":"failed", "error":"..."}
```

Breakpoint before a tool:

```
POST /api/debug/pause
{"run_id":..., "step":1, "tool":"send_email", "input":{...}}
→ returns the input to use (possibly patched by you)
```

---

## What to remember

```
AgentCrash() + start()  →  one run
instrument(file)         →  all tools in that file
event("llm_call")        →  model decisions
finish()                 →  analysis
Remote debugger          →  breakpoints + patch
Autopsy / Causal graph   →  root cause + evidence
Replay                   →  safe fix verification
```

That is the entire product.
