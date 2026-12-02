# AgentCrash — Complete Beginner to Expert Guide

**Read this from top to bottom. No prior AI or agent knowledge needed. Only basic Python/C helps.**

By the end of this guide you will be able to:

- Explain what an AI agent is and why it is hard to debug
- Run AgentCrash and three real sample agents
- Use every feature: timeline, step inspector, breakpoints, step-over, variable watching, data patching, root-cause diagnosis, causal graph, replay, idempotency approval, loop detection and kill switch
- Connect **your own** agent to the platform in three different ways
- Fix a real bug, verify the fix, and explain the whole story to judges
- Troubleshoot common problems

---

## Table of contents

1. [First, understand the problem](#1-first-understand-the-problem)
2. [What is an AI agent?](#2-what-is-an-ai-agent)
3. [What AgentCrash is](#3-what-agentcrash-is)
4. [Setup in 2 minutes](#4-setup-in-2-minutes)
5. [Dashboard tour](#5-dashboard-tour)
6. [Your first debug session](#6-your-first-debug-session)
7. [The three sample agents](#7-the-three-sample-agents)
8. [Debugger like GDB — breakpoints and data patching](#8-debugger-like-gdb--breakpoints-and-data-patching)
9. [Every feature and when to use it](#9-every-feature-and-when-to-use-it)
10. [Connect your own agent](#10-connect-your-own-agent)
11. [The complete fix workflow](#11-the-complete-fix-workflow)
12. [Hackathon demo script](#12-hackathon-demo-script)
13. [Judge questions and answers](#13-judge-questions-and-answers)
14. [Troubleshooting](#14-troubleshooting)
15. [Glossary](#15-glossary)
16. [Why we are unique](#16-why-we-are-unique)
17. [Contributing](#17-contributing)
18. [Pre-hackathon checklist](#18-pre-hackathon-checklist)

---

## 1. First, understand the problem

Imagine a normal C program:

```c
main() -> A() -> B() -> crash
```

When it crashes you get a **stack trace**, a **line number**, and you can open GDB, stop at a breakpoint, print variables, and see exactly where things went wrong.

Now imagine an AI agent doing this:

```
1. search customer
2. search order
3. read refund policy
4. call refund API
5. verify refund
6. generate email
7. send email   -> ERROR: INVALID_CURRENCY
```

The log only says `send email failed`. But the real mistake happened at **step 6**: the agent quietly converted `₹5,000` to `$5,000`. By step 7 it was too late — the email API rejected it.

**This is the real problem:** agents take many autonomous actions, and the step where the error appears is often **not** the step that caused it. Normal logs show the crash, not the chain that caused the crash.

AgentCrash solves this.

---

## 2. What is an AI agent?

You already know chatbots: you ask a question, it answers.

An **agent** is different. It can:

- Decide what to do next
- Call **tools** (functions) — search a database, call an API, read a file, send an email
- Look at the result and decide the next step
- Repeat this many times until it finishes the task

Simple definition:

> **Agent = chatbot brain + tools + a loop of actions.**

Think of it like a junior employee. You give it a goal ("process this refund") and it performs a sequence of small tasks by itself.

Because it acts on the real world (sends emails, charges money, edits files), when it makes a mistake we need to know **exactly which action caused it** — just like debugging a C program.

---

## 3. What AgentCrash is

> **AgentCrash = GDB + flight recorder + recovery for AI agents.**

| GDB for C programs | AgentCrash for agents |
|---|---|
| Breakpoints | Breakpoints on step number or tool name |
| `print variable` | Watch variables panel |
| Step into / step over | Step over button |
| Stack trace | Execution timeline |
| Core dump | Recorded trace in SQLite |
| Fix and re-run | Replay from checkpoint |
| — | Root-cause detection with evidence |
| — | Causal graph showing how a bad value spread |
| — | Kill switch for runaway agents |

### Our three pillars

| Pillar | Question it answers | Features |
|---|---|---|
| 🔍 **Understand** | What happened? | Trace recording, timeline, step inspector, live events, watch variables |
| 🧠 **Diagnose** | Why did it happen? | Contracts C1–C5, root cause, evidence chain, causal graph, autopsy |
| 🔁 **Recover** | Can we safely fix it? | Breakpoints, data patching, checkpoint replay, idempotency gate, kill switch |

**Important honesty rule:** the recorded trace is **fact**. The diagnosis is a **hypothesis supported by evidence**. We never claim an AI guessed the root cause with magic confidence.

---

## 4. Setup in 2 minutes

### Requirements

- Python 3.10 or newer
- `fastapi` and `uvicorn` (already installed in this environment)
- A browser
- Internet? **No.** Everything runs locally.

### Start

Windows:

```bat
start.bat
```

macOS / Linux:

```bash
python backend/run.py
```

Then open **http://localhost:8000**.

You will see the dashboard with four seeded runs so it never looks empty.

### If the browser shows nothing

Check the terminal. It should say:

```
AgentCrash 2.0  ->  http://localhost:8000
Uvicorn running on http://127.0.0.1:8000
```

Health check: open `http://localhost:8000/api/health` — it should return `{"ok": true, ...}`.

---

## 5. Dashboard tour

### Left sidebar

| Item | What it does |
|---|---|
| **Overview** | Home screen: stats, recent runs, contract rules |
| **Agent lab** | Run a real agent with injectable faults and breakpoints |
| **Live monitor** | Watch a runaway agent and use the kill switch |
| **Contract engine** | See the deterministic rules that detect problems |
| **Recent traces** | Click any run to open its debugger |

### Overview screen

- **Active agents** — agents currently executing
- **Successful runs** — finished correctly
- **Failed runs** — crashed, trace available
- **Critical errors** — contract violations found
- **Est. cost** — total estimated agent spend (still $0 infrastructure cost)
- **Recent runs table** — click a row to open full debug view
- **Run activity chart** — tool calls per run
- **Contract engine panel** — the rules we use

### Agent Lab screen (most important)

Left side:

1. **Agent to run** — choose one of three agents
2. **Scenario controls** — customer ID, order ID, amount, currency, email, delay, bug toggle
3. **Debugger** — breakpoints, active breakpoints, watch variables
4. **Use with your own agent** — copy-paste snippets in Python, curl, JavaScript

Right side:

1. Run header — run ID, status, task, steps, cost
2. Live banner — "Agent executing"
3. **Breakpoint hit card** — appears when paused; edit JSON and continue
4. **Diagnosis card** — appears after failure
5. **Live execution timeline** — steps appear as they happen
6. **Step inspector** — click a step to see its input, output, latency, side effects, checkpoints

### Run detail screen (click any run)

Tabs:

| Tab | What you see |
|---|---|
| **Timeline** | Every step with status; click to inspect input/output |
| **Causal graph** | Value flow between steps; red arc = broken contract |
| **Autopsy** | Cause of failure, evidence chain, confidence, replay button |
| **Replay & recovery** | Original vs replay diff, approval button |

---

## 6. Your first debug session

Do this exactly once before reading further.

1. Open **Agent lab**
2. Make sure **Refund + email agent** is selected and **Inject currency bug** is checked
3. Click **Run live agent**
4. Watch the timeline fill: `understand_request → search_customer → search_order → get_policy → refund_api → verify_refund → generate_email → send_email`
5. The last step turns red: the agent failed
6. Read the **Diagnosis** card:

   > **In-step context transformation: currency INR → USD**
   > Origin: step 7 · Visible failure: step 8 · Confidence: 94%

7. Click **Open full autopsy** and read the evidence chain
8. Click **Causal graph** tab — see the red dashed arc
9. Go back to **Autopsy**, click **Replay from step 7**
10. A new run appears with status **Awaiting approval** — this is the idempotency gate
11. Click **Approve & resume**
12. See the diff: `USD → INR`, `$5,000 → ₹5,000`, `FAILED → SUCCESS`

You just did the complete debug loop: **run → observe → diagnose → verify evidence → fix → replay → recover**.

---

## 7. The three sample agents

All three live in `backend/app/agent_runtime.py`. They use real Python functions decorated with `@traced`.

### Agent 1 — Refund + email agent (`refund`)

**Task:** find customer, check order, issue refund, email customer.

**Steps:**

| Step | Tool | What happens |
|---|---|---|
| 1 | `understand_request` | Agent decides the task is a refund |
| 2 | `search_customer` | Finds customer 1827 |
| 3 | `search_order` | Finds order 9281, amount 5000, currency INR |
| 4 | `get_policy` | Refund is allowed |
| 5 | `refund_api` | Refund succeeds, returns INR |
| 6 | `verify_refund` | Checkpoint saved |
| 7 | `generate_email` | **BUG:** receives INR, emits USD |
| 8 | `send_email` | **FAILS:** currency mismatch |

The bug (simplified):

```python
@traced
def generate_email(amount, currency):
    if inject_bug and currency == "INR":
        currency = "USD"          # silent mistake
    return {"currency": currency,
            "body": f"Your refund of ${amount:,} has been processed."}
```

**What the platform detects:** Contract C1 — the step received `currency=INR` but emitted `currency=USD`, and the generated text contains `$`. Confidence 94%.

**Turn the bug off** and the same agent succeeds with zero findings.

---

### Agent 2 — Runaway search agent (`loop`)

**Task:** find customer 1827 and answer a question.

**Bug:** it calls `search_customer("1827")` again and again with the **same input** and never uses the result. This wastes tokens and money — a very common real agent failure.

**What the platform detects:** Contract C2 — after 4 identical calls it emits `Loop detected` with HIGH risk while the agent is still running.

**How to stop it:** click **Stop agent**. The run is terminated and reports:

> Excessive repeated actions. Last safe checkpoint: step N.

Open the trace from the live monitor to see the loop in the timeline.

---

### Agent 3 — Stale cache agent (`stale`)

**Task:** check refund eligibility and process a refund.

**Steps:**

| Step | Tool | What happens |
|---|---|---|
| 1 | `understand_request` | Plan |
| 2 | `read_cache` | Reads amount 5000 from a **45-day-old** cache |
| 3 | `get_live_policy` | Live policy says max refund is 3000 |
| 4 | `calculate_refund` | Uses stale amount 5000 anyway |
| 5 | `refund_api_limited` | **FAILS:** POLICY_LIMIT_EXCEEDED |

**What the platform detects:** Contract C5 — a value from a source older than 30 days was consumed later without a refresh. Root cause is step 4, not the failing step 5.

This is a different class of bug from Agent 1: not a wrong value being created, but an **old value being trusted**.

---

## 8. Debugger like GDB — breakpoints and data patching

This is our standout feature. Let's do a real debugging session.

![Breakpoint hit](screenshots/agentcrash-breakpoint.png)

### Example: prevent the email failure without changing the agent code

1. Go to **Agent lab**, choose **Refund + email agent**, bug ON
2. In the **Debugger** panel, set **Breakpoint steps** to `8` and click **Set**
3. Click **Run live agent**
4. The agent runs steps 1–7. Before step 8 (`send_email`), it **pauses**
5. A purple **Breakpoint hit** card appears showing:

   ```
   Paused before step 8 — send_email()
   {"to": "asha@example.com",
    "body": "Your refund of $5,000 has been processed.",
    "currency": "USD"}
   ```

6. Edit the JSON in the box. Change `"currency": "USD"` to `"currency": "INR"` and the body to `Your refund of ₹5,000 has been processed.`
7. Click **Continue**
8. The email is sent successfully. Final status: **success**
9. The diagnosis still reports step 7 as the real bug — because the platform recorded that the original step corrupted the value. **You fixed the symptom at the breakpoint; the root cause is still visible.**

### What each debugger button means

| Control | GDB equivalent | What it does |
|---|---|---|
| Breakpoint steps | `break 8` | Pause before that step number |
| Breakpoint tools | `break send_email` | Pause before that tool name |
| **Continue** | `continue` | Resume with the (possibly edited) input |
| **Step over** | `next` | Resume, then pause again at the very next step |
| **Stop** | `kill` | Terminate the agent at the last safe checkpoint |
| Watch variables | `print x` | Show all values the agent has seen so far |

### Why this matters for judges

Most "AI observability" tools only show you what already happened. AgentCrash lets you **stop a running agent, change its data, and change the outcome** — that is real debugging, not just dashboards.

---

## 9. Every feature and when to use it

| Feature | Use it when | Where |
|---|---|---|
| **Event recording** | Always — every tool call, input, output, error, timestamp is saved before the next step | Automatic |
| **Timeline** | You want to see the sequence of actions | Run detail → Timeline |
| **Step inspector** | You need exact input/output/latency of one step | Click any timeline step |
| **Watch variables** | You want to know what values the agent currently holds | Agent lab → Debugger |
| **Breakpoints** | You want to stop before a specific step/tool | Agent lab → Debugger |
| **Step over** | You want to advance one step at a time | Pause card |
| **Data patching** | You want to test a fix live by editing input | Pause card JSON box |
| **Contract C1** | A value changed between steps or inside a step | Analyzer |
| **Contract C2** | Same tool + same input repeated 4+ times | Analyzer |
| **Contract C3** | More than 30 calls or $0.75 cost | Analyzer |
| **Contract C4** | Side effects must be gated before replay | Recovery engine |
| **Contract C5** | Stale value used without refresh | Analyzer |
| **Unexplained failure** | No contract fired — points at failing step and asks for a domain rule | Analyzer fallback |
| **Root cause** | You want the earliest verifiable cause, not the final error | Autopsy |
| **Evidence chain** | You need to prove the diagnosis | Autopsy |
| **Causal graph** | You want to see how a bad value propagated | Causal graph tab |
| **Replay** | You want to re-run from a safe checkpoint with a fix | Autopsy / Lab |
| **Idempotency gate** | Side effects must not be duplicated | Paused replay |
| **Kill switch** | Agent is looping or spending too much | Live monitor / Lab |
| **Ingest API** | Your agent is not Python or runs elsewhere | `/api/ingest/*` |
| **CLI** | You want terminal access to traces | `agentcrash runs / analyze` |

### Important limits (be honest in the demo)

- Replay is deterministic for the recorded path, not magic time travel
- Only replay-safe steps are automatic; email/payment needs approval
- Root cause is a hypothesis with evidence, not an oracle
- Published LLM root-cause accuracy is only 8–33%, which is why we use deterministic contracts

---

## 10. Connect your own agent

### Path A — Python agent in the same process

Install:

```bash
pip install -e ./sdk
```

Code:

```python
from agentcrash import RunRecorder, traced

@traced
def search_customer(customer_id):
    return {"customer_id": customer_id, "tier": "gold"}

with RunRecorder("MyAgent", "Handle refund") as rec:
    customer = search_customer("1827")   # automatically recorded
    rec.step("send_email", {"to": "a@b.com"}, {"status": "SENT"},
             side_effect=True, checkpoint=True)
    rec.finish("success")
```

Explanation for a beginner:

- `@traced` is a **decorator**: it wraps your function and writes a trace event before and after the call
- `RunRecorder` creates one run and numbers the steps
- `side_effect=True` marks actions that touch the outside world
- `checkpoint=True` marks a step you are willing to replay from

### Path B — Python agent in another process / any framework

```python
from agentcrash import AgentCrash

ac = AgentCrash()                       # talks to localhost:8000
ac.start("LangGraphAgent", "handle refund")

@ac.traced
def my_tool(x):
    return {"value": x * 2}

my_tool(21)
ac.finish("success")
print(ac.analysis()["root_cause"])
```

Works with LangGraph, CrewAI, OpenAI Agents SDK, or a plain Python loop.

### Path C — Any language, no SDK

Three HTTP calls:

**1. Start**

```
POST /api/ingest/start
{"agent_name": "MyAgent", "task": "do work"}
→ {"run_id": "run_4730"}
```

**2. Record each step**

```
POST /api/ingest/event
{
  "run_id": "run_4730",
  "step_id": 1,
  "tool": "search",
  "input": {"q": "refund"},
  "output": {"results": 8},
  "status": "success",
  "duration_ms": 120
}
```

**3. Finish**

```
POST /api/ingest/finish
{"run_id": "run_4730", "status": "success"}
```

Refresh the dashboard — the run is there, analysed.

Or send the whole trace at once with `POST /api/ingest/run`.

Runnable examples:

```bash
python examples/simple_agent.py --bug
python examples/simple_agent.py --clean
node examples/external_agent.js
```

Full protocol: `docs/INTEGRATIONS.md`.

---

## 11. The complete fix workflow

When a real agent fails, follow this exact loop:

1. **Reproduce** — run it again with the same input (Agent lab or your SDK)
2. **Observe** — open the timeline; find the first non-success step
3. **Inspect** — click that step; read input, output and note
4. **Verify** — click Autopsy; read the evidence chain, not just the summary
5. **Understand spread** — open causal graph; see where the bad value went
6. **Set a breakpoint** — stop just before the suspicious step
7. **Patch data live** — edit the JSON, continue, see if the failure disappears
8. **Make the real fix** — change your agent code (e.g., keep currency from the API)
9. **Replay** — run from the safe checkpoint with the corrected value
10. **Approve** — let the side effect happen with an idempotency key
11. **Verify recovery** — original FAILED vs replay SUCCESS
12. **Add a contract** — if this bug class can recur, add a rule in `analyzer.py`
13. **Re-run clean** — confirm zero findings
14. **Save as regression** — keep the failing trace as a test case

This is exactly how a professional debugging session works, but for an AI agent.

---

## 12. Hackathon demo script

**Talk track (3 minutes):**

> "An AI agent performs eight real actions and then fails. The log says `INVALID_CURRENCY`. What happened in those eight actions? Let's find out."

1. **Agent lab → Run live agent** (bug ON). Watch steps appear.
2. "It completed successfully until step 7. Here's the problem." Point at `generate_email`.
3. **Diagnosis card**: "Our contract C1 compared what the step received with what it emitted. INR became USD, with 94% evidence confidence."
4. **Open full autopsy** → evidence chain. "Notice: evidence first, interpretation second."
5. **Causal graph** → red arc. "Here is how the bad value reached step 8."
6. **Replay from step 7** → paused at idempotency gate. "We don't blindly resend emails."
7. **Approve & resume** → SUCCESS. "Recovered, with no duplicate side effect."
8. **Bonus wow:** set breakpoint at step 8, patch currency to INR live, continue → success without code changes.
9. **Loop demo** → Start loop → Stop agent → terminated at last safe checkpoint.

**Closing question:**

> "If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure?"

---

## 13. Judge questions and answers

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash. We show the causal chain that caused it, with evidence and replay. |
| Why not LangSmith? | They are excellent at tracing and evals. We focus on root-cause localisation, interactive breakpoints, safe replay and runtime intervention. |
| Is the AI diagnosis reliable? | The trace is factual. Deterministic contracts produce findings. Any AI layer is a labelled hypothesis, never ground truth. Published LLM attribution accuracy is only 8–33%. |
| Can you replay any agent? | No. Only replay-safe steps. Side effects need approval and idempotency keys. |
| What if the root cause is wrong? | Evidence is shown separately. You can inspect raw steps and add domain contracts. Confidence is from rule strength, not a guess. |
| Does it cost anything? | $0. SQLite, static frontend, no external API, no account. Works offline. |
| Does it work with our framework? | Yes — via `@ac.traced` (Python) or the 3-endpoint HTTP ingest (any language). |
| How do you prevent duplicate emails/payments? | Side-effect tools are flagged; replay pauses at an idempotency gate until approved. |
| Is this really debugging? | Yes: breakpoints, step-over, variable inspection and live data patching are implemented, not just visualised. |

---

## 14. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Browser shows nothing | Server not running | Run `python backend/run.py`; check terminal |
| `/api/health` returns 404 | You used `/health` instead | Use `/api/health` |
| No events in lab | Previous agent still running | Wait or click Stop agent |
| Agent never reaches breakpoint | Breakpoint step number higher than real steps | Check timeline step count; refund has 8 steps |
| Patch JSON error | Invalid JSON in pause card | Use valid JSON with double quotes |
| Patched step flagged as violation | Expected — a manual patch is a real divergence | Use Replay for structured fixes; the flag is honest |
| Wrong root cause | Domain-specific bug no contract covers | Inspect raw steps; add a contract in `analyzer.py` |
| Loop not stopping | Delay too long | Click Stop agent; the kill switch works at any time |
| Old runs clutter dashboard | Test data | Click Reset on Overview |

---

## 15. Glossary

| Term | Meaning |
|---|---|
| **Agent** | A program that uses tools in a loop to achieve a goal |
| **Tool** | A function the agent can call (search, API, email) |
| **Trace** | The full record of every step in a run |
| **Event** | One recorded step |
| **Timeline** | Steps shown in order |
| **Root cause** | The earliest step that made failure inevitable |
| **Visible failure** | The step where the error appeared |
| **Lineage** | Where a value came from and where it went |
| **Contract** | A deterministic rule that checks a trace |
| **Checkpoint** | A safe step you can replay from |
| **Replay** | Re-running from a checkpoint with corrected data |
| **Idempotency** | Doing the same action twice has the same effect (no duplicate email) |
| **Side effect** | An action that changes the outside world |
| **Breakpoint** | A pause point before a step |
| **Patch** | Editing data at a breakpoint before the step runs |

---

## 16. Why we are unique

1. **Real-time instrumented agent** — not a canned trace; tools execute live
2. **GDB-style debugger for agents** — breakpoints, step-over, watch variables, live data patching
3. **Deterministic root cause** — C1–C5 contracts, evidence over LLM guesses
4. **Causal lineage graph** — see how a bad value spread
5. **Safe recovery** — checkpoint replay with idempotency gates
6. **Runtime intervention** — loop detection and kill switch
7. **Framework-agnostic** — in-process SDK, remote client, plain HTTP ingest
8. **Truly open and free** — MIT licensed, SQLite, offline, $0

Positioning sentence to remember:

> **"We built infrastructure that makes autonomous AI systems debuggable, not just another AI dashboard."**

---

## 17. Contributing

Four easy places to contribute:

1. **New contract rules** in `backend/app/analyzer.py`
2. **New sample agents** in `backend/app/agent_runtime.py`
3. **Framework adapters** (LangGraph, CrewAI, OpenAI Agents SDK, OTLP)
4. **Recovery strategies** in `backend/app/recovery.py`

Frontend components are in `frontend/src/components/`.

Run checks before submitting:

```bash
python scripts/smoke_test.py
cd frontend && npm run build
```

See `CONTRIBUTING.md`.

---

## 18. Pre-hackathon checklist

- [ ] `python backend/run.py` starts cleanly
- [ ] `http://localhost:8000` shows the dashboard
- [ ] Agent lab runs the refund agent with bug ON — fails at step 8, diagnosis step 7
- [ ] Breakpoint at step 8 + currency patch → agent succeeds
- [ ] Agent 2 (loop) detected and stoppable
- [ ] Agent 3 (stale) diagnosed at step 4, not step 5
- [ ] Replay → paused → approve → SUCCESS shown
- [ ] `python examples/simple_agent.py --bug` works
- [ ] `node examples/external_agent.js` works
- [ ] `python scripts/smoke_test.py` passes all checks
- [ ] Reset demo data before presenting
- [ ] Practise the 3-minute script once

---

**Final reminder:** You are not presenting a dashboard. You are presenting a debugger that works on a new kind of software — software that acts on its own. That is the story judges will remember.
