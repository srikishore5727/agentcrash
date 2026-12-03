# AgentCrash — Final Showcase Guide

**Read this only. It covers everything you need for tomorrow.**

---

## PART 1 — What is AgentCrash? (explain like you are 15)

A **chatbot** answers. An **agent** does work.

```
You: "Process this refund and email the customer."

Agent:
  search order → check policy → call payment API → write email → send email
```

Each action is a **tool call**. Agents can do many actions before they fail.

A normal log says:

```
ERROR: send_email failed
```

But the real mistake might have happened three steps earlier — the agent quietly changed `₹5,000` into `$5,000`. The email API only rejected it at the end.

**AgentCrash is a debugger for AI agents.** Like GDB for C programs:

| GDB | AgentCrash |
|---|---|
| `break 5` | Breakpoint on step 5 or a tool name |
| `print x` | Watch variables / step inspector |
| `next` | Step over |
| `continue` | Continue with patched data |
| backtrace | Execution timeline |
| re-run after fix | Replay from a checkpoint |

**One line to say:**

> "Logs show the crash. AgentCrash shows the chain that caused the crash — and lets you fix it live."

---

## PART 2 — Start the product

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Open **http://localhost:8000**

The sidebar has only three items:

- **Runs** — only agents you connect
- **Remote debugger** — breakpoints and live control
- **Connect agent** — copy-paste code

Nothing fake. No demo buttons. No cost card.

---

## PART 3 — Demo with the two agents I created

They are here:

```
C:\Users\sriki\agentcrash\demo_agents\
├── buggy_agent\main.py
├── clean_agent\main.py
└── core\              (shared tools in multiple files)
```

Real workflow: find order → check stock → calculate total → format confirmation → charge card → email customer.

### Step 1 — Run the broken agent

```bash
cd C:\Users\sriki\agentcrash\demo_agents\buggy_agent
python main.py
```

Output:

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

**Say:** "The log only tells me the payment failed. It does not tell me why."

### Step 2 — Show the diagnosis

Browser → **Runs** → `OrderAgent-BUGGY` → **Autopsy**

```
Cause: In-step context transformation: currency INR → USD
Origin: step 5 (format_confirmation)
Visible failure: step 6 (charge_card)
Confidence: 94%
```

Evidence chain:

- step 5 received `currency: "INR"`
- step 5 emitted `currency: "USD"`
- generated text contained `$`

**Say:** "The error appeared at step 6. The mistake happened at step 5. That is the whole problem we solve."

### Step 3 — Causal graph

Click **Causal graph**. Point at the red arc from step 5 to step 6.

**Say:** "This shows how the bad value travelled."

### Step 4 — Breakpoint + live patch (wow moment)

Sidebar → **Remote debugger** → Tool name: `format_confirmation` → **Set breakpoints**

Run the buggy agent again. It pauses. The browser shows:

```json
{"amount": 5000, "currency": "INR", "buggy": true}
```

Change only `"buggy": false` (or set currency to INR) → **Continue**.

Verified output:

```
🔧 format_confirmation
🔧 charge_card
🔧 send_email
✅ Agent finished successfully.
```

**Say:** "We stopped a live agent, changed its data, and continued — without editing code."

### Step 5 — Step over

Set the breakpoint again → run → click **Step over**. It advances one tool and pauses again.

### Step 6 — Replay

Open the original failed run → **Replay from step 5** → replay pauses before `charge_card` (side effect) → **Approve & resume** → compare FAILED vs SUCCESS.

**Say:** "We never replay destructive actions blindly."

### Step 7 — No false alarms

```bash
cd ..\clean_agent
python main.py
```

Open the clean run: all green, **zero findings**.

**Say:** "Same agent, no bug, no invented problems."

---

## PART 4 — If a judge says: "Create an agent and connect it now"

Do this. It takes 2 minutes.

### 1. Install SDK

```bash
pip install -e C:\Users\sriki\agentcrash\sdk
```

### 2. In the agent's main file

```python
from agentcrash import AgentCrash, instrument

ac = AgentCrash()                       # connect
run_id = ac.start("MyAgent", "task")    # start a run
```

### 3. Wrap every tools file (one line per file)

```python
from my_agent.tools import search, actions

t_search = instrument(search, client=ac, pause=True)
t_actions = instrument(actions, client=ac, pause=True)
```

All public functions in each file become traced and breakpoint-able. Side effects are detected automatically from names like `send`, `pay`, `charge`, `write`, `delete`, `post`.

Use the wrapped objects in the agent loop:

```python
result = t_search.search_db("...")
t_actions.send_email("user@example.com", "done")
```

**Rule:** every tool call that must appear in the trace goes through `t_search` / `t_actions`.

### 4. Record model calls (if any)

```python
from agentcrash import price_usage

ac.event(
    "llm_call",
    {"model": MODEL},
    {"content": message.content or ""},
    cost_usd=price_usage(MODEL, usage.prompt_tokens, usage.completion_tokens),
    cost_source="measured",
)
```

### 5. Finish

```python
try:
    run_agent()
    ac.finish("success")
except Exception as e:
    ac.finish("failed", error=str(e))
```

### 6. Run the agent

The dashboard refreshes every 3 seconds. Click **Runs** → the new run.

That is the complete integration. No framework changes. No API key. No rewrite.

---

## PART 5 — All features, where to click

| What you want | Where | What happens |
|---|---|---|
| See all steps | Runs → click run → Timeline | Full flow from start to end |
| Inspect one step | Click step | Input, output, error, latency, cost |
| Pause before a tool | Remote debugger → set tool name → Run again | Agent stops before that tool |
| Change data live | Pause card → edit JSON → Continue | Agent uses your edited input |
| Advance one step | Pause card → Step over | Moves one step, pauses again |
| Find real cause | Autopsy tab | Earliest step + evidence + confidence |
| See propagation | Causal graph tab | Red arc shows bad value path |
| Fix from checkpoint | Replay from step N | Safe prefix + approval for side effects |
| Detect loops | Contract C2 | Repeated identical tool calls flagged |
| Detect stale data | Contract C5 | Old cache value consumed |
| Detect runaway | Contract C3 | 30+ calls or high cost |
| Non-Python agents | 3 HTTP calls | Any language works |

---

## PART 5B — Common confusions (read this slowly)

### "Why did Replay make another run in the sidebar?"

Because **replay never changes the original run**. It creates a **new copy** with `[replay]` in its name.

```
OrderAgent-BUGGY        ← original failed run (kept as proof)
OrderAgent-BUGGY [replay] ← new recovery run
```

That is on purpose: you can always compare the broken original with the fixed replay. It is not a bug.

### "Why does the replay say AWAITING APPROVAL and show 'No failure recorded'?"

Because the replay is **paused before a side effect** (email or payment), not failed. It is waiting for you to say "yes, go ahead".

Click the purple banner → **Replay & recovery** → **Approve & resume**. Then it finishes and shows SUCCESS.

Autopsy shows "No failure recorded" because this replay run has not failed — it is just paused.

### "What does 'Re-analyse trace / verified from recorded evidence' mean?"

That button does **not** ask an AI to guess again. It simply re-checks the facts we already recorded:

- what each tool received
- what it returned
- which values changed

It then refreshes the finding. We renamed the button from "Find root cause" to "Re-analyse trace" so it is not misleading.

### What the four tabs mean (kid version)

| Tab | Kid explanation |
|---|---|
| **Timeline** | The video of what the agent did, step by step |
| **Causal graph** | The map showing how a wrong value travelled from one step to another |
| **Autopsy** | The doctor's report: what actually killed the agent and the proof |
| **Replay & recovery** | The "try again from a safe point" button, with a safety lock on emails/payments |

### "How do I actually add a breakpoint?"

1. Click **Remote debugger** in the sidebar
2. Type a tool name (e.g. `format_confirmation`) or a step number
3. Click **Set breakpoints**
4. Run your agent again
5. It pauses. Edit the input JSON, then click **Continue** or **Step over**

You do not add breakpoints in the agent code. You add them in our dashboard.

### "Will this really work with a 1,000-line agent in many files?"

Yes. You do not wrap 1,000 lines. You wrap **files that contain tools**:

```python
t_search = instrument(search_tools_file, client=ac, pause=True)
t_actions = instrument(action_tools_file, client=ac, pause=True)
```

One `instrument()` call per file. Every public function in that file becomes traced and breakpoint-able. For a whole package, use `instrument_tree(package, client=ac)`.

The agent's brain, prompts and framework stay untouched.

---

## PART 6 — Non-Python agents

```
POST /api/ingest/start   {"agent_name":"MyAgent","task":"..."} → run_id
POST /api/ingest/event   {"run_id":..., "step_id":1, "tool":"...", "input":{}, "output":{}}
POST /api/ingest/finish  {"run_id":..., "status":"failed", "error":"..."}
```

Breakpoint:

```
POST /api/debug/pause
{"run_id":..., "step":1, "tool":"send_email", "input":{}}
```

Works for Rust, Go, Java, JavaScript and any framework.

---

## PART 7 — What to say (memorise)

### Opening

> "An AI agent performs eight real actions and then fails. The log says only `INVALID_CURRENCY`. What happened during those eight actions? That is the problem AgentCrash solves."

### After diagnosis

> "The error appeared at step 6, but the cause was step 5. We prove it with evidence, not an AI guess."

### After breakpoint patch

> "We stopped a live agent, changed its data, and continued — like GDB for AI agents."

### Closing

> "If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure? That's AgentCrash."

### Local-now line

> "As of today it runs locally with zero cost. We are hardening it for production and public hosting next."

---

## PART 8 — Judge Q&A (short answers)

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash; we show the chain and let you fix it live. |
| Why not LangSmith? | They trace and evaluate. We debug, intervene and recover. |
| Is the diagnosis AI-generated? | No. Deterministic contracts + evidence. AI explanation is optional. |
| Can it stop a live agent? | The runtime API has a kill switch; breakpoint-based control is shown live. |
| Can you patch data live? | Yes — edit JSON in the pause card and continue. |
| Duplicate payments/emails? | Replay pauses at side effects with an idempotency key. |
| Our framework? | Python SDK or 3 HTTP calls — any framework/language. |
| Cost? | $0 for AgentCrash. Agent cost is measured or clearly labelled estimated. |
| Secure? | Local-first today; API key, CORS and redaction available; accounts next. |
| Can it replay any agent? | Only replay-safe steps; destructive actions are gated. |
| What if no rule fires? | We say so and point at the failing step. No fake answer. |

---

## PART 9 — If something goes wrong

| Problem | Fix |
|---|---|
| Browser blank | Check `python backend/run.py` is running |
| Agent run not shown | Wait 3 seconds; dashboard auto-refreshes |
| Breakpoint not hit | Check exact tool name; click Set again |
| Patch JSON error | Use valid JSON with double quotes |
| Agent stuck at pause | Click Continue or Stop your agent process |
| Dashboard has old runs | Clear with the command below |
| Forgot what to say | Read the "What to say" section |

Clear traces:

```bash
cd C:\Users\sriki\agentcrash
python -c "import sys; sys.path.insert(0,'backend'); from app import db; db.init_db(); db.clear_all()"
```

---

## PART 10 — Final checklist

- [ ] `python backend/run.py` running
- [ ] Browser at `http://localhost:8000`
- [ ] Runs screen empty before demo
- [ ] Buggy agent fails with `INVALID_CURRENCY`
- [ ] Autopsy shows step 5 root cause
- [ ] Causal graph shows red arc
- [ ] Breakpoint on `format_confirmation` pauses
- [ ] Patch `buggy:false` → agent succeeds
- [ ] Replay → approve → SUCCESS
- [ ] Clean agent → zero findings
- [ ] Problem Statement PDF ready
- [ ] Practise opening and closing lines once

---

## Files you may need

| Thing | Path |
|---|---|
| Repo | `C:\Users\sriki\agentcrash` |
| Problem statement PDF | `AgentCrash_Problem_Statement.pdf` |
| Full handbook | `AgentCrash_Handbook.pdf` |
| Demo PDF | `AgentCrash_LIVE_DEMO.pdf` |
| Two agents | `demo_agents\` |
| Connect-your-agent guide | `docs\CONNECT_MY_AGENT.md` |
| Generic startup example | `examples\startup_agent\` |
| Real LLM agent example | `examples\simple_llm_agent\` |
| GitHub | https://github.com/srikishore5727/agentcrash |

---

## The truth to remember

You are not presenting a dashboard. You are presenting a **debugger for software that acts on its own**.

**Run → Inspect → Diagnose → Pause → Patch → Continue → Replay → Recover.**

That is AgentCrash. You are ready.
