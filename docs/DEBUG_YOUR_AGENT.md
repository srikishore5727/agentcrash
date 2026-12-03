# Debug YOUR agent with AgentCrash (the only guide you need)

Forget everything else in this project. This is the product:

> **You already wrote an agent. Add a few lines. Run it. Open a dashboard. Debug it like GDB.**

---

## Step 1 — Install (once)

```bash
pip install -e ./sdk
```

Already in this repo? Skip — the SDK is local.

---

## Step 2 — Add three things to your existing agent

You do **not** rewrite your agent. You wrap the tool functions.

### Before

```python
def search_order(order_id):
    return {"order_id": order_id, "amount": 5000, "currency": "INR"}

def send_email(body, currency):
    print("sending", body)

result = search_order("9281")
send_email("Refund ₹5,000", "INR")
```

### After

```python
from agentcrash import AgentCrash

ac = AgentCrash()                       # 1. connect to localhost:8000
ac.start("MyAgent", "process refund")   # 2. start recording

@ac.traced(pause=True)                  # 3. wrap tool (pause=True = breakpoint able)
def search_order(order_id):
    return {"order_id": order_id, "amount": 5000, "currency": "INR"}

@ac.traced(pause=True, side_effect=True)
def send_email(body, currency):
    print("sending", body)

result = search_order("9281")
send_email("Refund ₹5,000", "INR")
ac.finish("success")
```

That is the **entire integration**. Three additions: `import`, `start/finish`, `@traced`.

---

## Step 3 — Run your agent

```bash
python my_agent.py
```

Terminal shows the run ID.

---

## Step 4 — Open the dashboard

**http://localhost:8000**

The page refreshes every 3 seconds, so your run appears live.

Click your run. You now have four tabs:

| Tab | What it gives you | GDB equivalent |
|---|---|---|
| **Timeline** | Every tool call in order, with input/output | backtrace + step history |
| **Causal graph** | How a bad value moved from step to step | watching a variable propagate |
| **Autopsy** | Root cause + evidence + confidence | `where` + `print` with proof |
| **Replay & recovery** | Re-run from a safe checkpoint | `run` after a fix |

---

## Step 5 — The GDB-style features (this is the product)

### Breakpoints

1. Sidebar → **Remote debugger**
2. Type a step number (e.g. `2`) or a tool name (`send_email`)
3. Click **Set breakpoints**
4. Run your agent again

It **stops before that tool**. The browser shows the paused session.

### Inspect and patch data

In the pause card you see the exact input JSON. Edit it — for example change `"currency": "USD"` to `"INR"` — then click **Continue**.

Your agent continues with the corrected data. No code change. That is `break` + `set var` + `continue`.

### Step over

Click **Step over** → the agent advances one tool and pauses again.

### Root cause

**Autopsy** tab → the earliest step that caused the failure, with evidence. Not just the final error.

### Replay safely

**Replay from step N** → the safe prefix is replayed offline. Before any email/payment, replay pauses for approval. Click **Approve & resume**. No duplicate side effects.

### Kill switch / loops

If your agent loops, C2 flags it. If it runs inside our Agent Lab, **Stop agent** kills it at the last safe checkpoint.

---

## For agents NOT written in Python

Same idea, three HTTP calls:

```
POST /api/ingest/start   → run_id
POST /api/ingest/event   → step_id, tool, input, output
POST /api/ingest/finish  → analysis runs
```

For breakpoints, call one more endpoint before a tool:

```
POST /api/debug/pause
{"run_id": "...", "step": 2, "tool": "send_email", "input": {...}}
→ returns the input to use (possibly patched by the developer)
```

Rust, Go, Java, JavaScript — all work. See `docs/FOREIGN_AGENTS.md`.

---

## The screen is deliberately simple

The sidebar has only three items:

- **Runs** — agents you connected, nothing pre-loaded
- **Remote debugger** — set breakpoints, inspect and patch paused agents
- **Connect agent** — the copy-paste code

There are no demo buttons, no built-in agents and no cost card. Only runs from agents you actually connect appear.

---

## What you do NOT need

You do **not** need:
- the built-in Agent Lab (that is just a sample)
- the cost card (informational only)
- to understand our internals
- an API key, cloud account or internet

The built-in lab exists only for a zero-setup demo and to show breakpoints without writing code. Your real agent is the product.

---

## What developers actually need in this market

Agent builders have 1,000-line agents that fail in production. They need:

1. **Reproduce** a stochastic failure — we record exact inputs/outputs
2. **Locate** the real cause — deterministic contracts, not LLM guessing
3. **Trust** the answer — evidence chain, not a confidence number alone
4. **Inspect live** — breakpoints and variable watching
5. **Change data live** — patch and continue
6. **Fix safely** — replay with idempotency gates
7. **Stay framework-free** — works with any language

That list is exactly AgentCrash.

---

## Multi-file startup agent (the generic case)

`examples/startup_agent/` shows tools spread across several files. One `instrument()` call per file wraps every public tool — no decorators in each file:

```python
read = instrument(discovery, client=ac, pause=True)
act = instrument(actions, client=ac)   # send_report auto-detected as side effect
```

All calls land in one `run_id`, so the dashboard shows the full flow from start to finish.

---

## Real LLM agent example (no framework)

`examples/simple_llm_agent/` is the plain OpenAI tool-calling agent from the tutorial, with AgentCrash added. It runs with a local mock LLM if you have no API key, so you can test everything for free:

```bash
cd examples/simple_llm_agent
python agent.py
```

Then set a breakpoint on `read_file`, run `read notes.txt`, patch the filename in the browser, and Continue.

---

## 30-second explanation to anyone

> "Add `@ac.traced` to your tools, run your agent, open our dashboard. You get a step-by-step trace, the real root cause with evidence, breakpoints where you can change data live, and safe replay. It works with any language through three HTTP calls. Local, free, open source."

---

## Paths

| Thing | Path |
|---|---|
| This guide | `docs/DEBUG_YOUR_AGENT.md` |
| Python SDK | `sdk/agentcrash/client.py` |
| Dashboard | `http://localhost:8000` |
| Non-Python agents | `docs/FOREIGN_AGENTS.md` |
| Full docs | `AgentCrash_Handbook.pdf` |
