# AgentCrash Builder's Playbook

**For a beginner who built this project but is still confused.**
No AI knowledge needed. Only basic Python/C understanding. Read each part once.

---

## Part 0 — The one sentence

> An **agent** is a program that calls tools in a loop.
> **AgentCrash** watches those tool calls, tells you which one caused a problem, and lets you fix and replay it — live.

You do **not** need to understand how the AI "thinks". You only watch:

```
input went in  →  tool ran  →  output came out
```

That is enough to debug almost any agent.

---

## Part 1 — What a real agent looks like

A chatbot answers. An agent *does*.

```
You: "Process refund 9281 and email Asha."

Agent loop:
  search_customer("1827")     → customer found
  search_order("9281")        → order found, ₹5,000
  get_policy("9281")          → refund allowed
  refund_api(5000, "INR")     → refund done
  verify_refund(...)          → verified
  generate_email(5000, INR)   → text written     ← BUG HIDES HERE
  send_email(...)             → ERROR            ← ERROR SHOWS HERE
```

**This is the whole problem.** The error appears at step 7. The mistake happened at step 6. Logs only show step 7.

---

## Part 2 — Build your first real agent (20 lines)

File: `examples/refund_agent.py` (already created for you). Run it:

```bash
python examples/refund_agent.py --bug
```

Output:

```
Run: run_4723   fault=ON
Agent failed: INVALID_CURRENCY: expected INR, got USD
Diagnosis: In-step context transformation: currency INR → USD
Confidence: 94%
```

### The code, line by line

```python
from agentcrash import AgentCrash          # 1. bring in our tool

ac = AgentCrash()                          # 2. connect to localhost:8000
run_id = ac.start("RefundAgent", "task")   # 3. start a recording

@ac.traced                                  # 4. WATCH this function
def generate_email(amount, currency):
    return {"currency": currency,
            "body": f"Refund {currency} {amount}"}

generate_email(5000, "INR")                 # 5. agent action

ac.finish("success")                        # 6. stop and analyse
print(ac.analysis()["root_cause"])          # 7. ask "what went wrong?"
```

| Line | C analogy | Why it is there |
|---|---|---|
| `@ac.traced` | A wrapper function | Records input, output, time, error |
| `ac.start()` | `fopen()` for a log | Creates one run with an ID |
| `ac.finish()` | `fclose()` | Finalises and runs the analyzer |
| `ac.analysis()` | `printf()` of results | Gives you the diagnosis |

**That's it.** No AI model needed. The agent can be plain `if/else` code.

---

## Part 3 — Where to add our code in YOUR existing agent

Say you have a 1,000-line agent. You do **not** touch the 970 lines of thinking code. You touch only these four places:

| Place | What to add | Why |
|---|---|---|
| Top-level `run()` | `with RunRecorder(...)` or `ac.start()` | One run = one investigation |
| Tool functions | `@traced` above each tool | Record every action |
| External actions | `side_effect=True` | Stop email/payment replay |
| Safe stages | `checkpoint=True` |Give replay a restart point |

### Before

```python
def send_email(to, body):
    smtp.send(to, body)

def agent_loop(task):
    ...
    send_email("a@b.com", text)
```

### After

```python
from agentcrash import traced, RunRecorder

@traced(side_effect=True)      # ← ONLY new line on the function
def send_email(to, body):
    smtp.send(to, body)

def agent_loop(task):
    ...
    send_email("a@b.com", text)   # unchanged

with RunRecorder("MyAgent", task) as rec:   # ← wrap once
    agent_loop(task)
    rec.finish("success")
```

### For many tools, wrap them all in one line

```python
for name, fn in TOOLS.items():
    TOOLS[name] = traced(fn, tool=name,
                          side_effect=name in {"send_email", "charge_card"})
```

---

## Part 4 — How it works in real time

```
Agent calls tool
      │
      ▼
@traced wrapper writes: step number, tool name, input, start time
      │
      ▼
Tool runs for real (API / DB / file / email)
      │
      ▼
Wrapper writes: output or error, duration
      │
      ▼
Saved to SQLite BEFORE the next step starts
      │
      ▼
Dashboard shows the new step (Agent Lab auto-refreshes)
      │
      ▼
Contracts C1–C5 check the trace → finding appears if something is wrong
```

**Even if the agent crashes hard, the last good step is already saved.** That is the "flight recorder" part.

---

## Part 5 — The two demo agents (both are real files)

### Agent 1 — Refund & email agent

Solves: process a refund, email the customer.
Bug: `generate_email` silently changes `INR` → `USD`.

```bash
python examples/refund_agent.py --bug     # shows the bug
python examples/refund_agent.py --clean   # same agent, no bug
```

Expected finding:

```
[CRITICAL] In-step context transformation: currency INR → USD
Evidence: step 5 received "INR", step 5 emitted "USD", body has "$"
```

### Agent 2 — Travel booking agent

Solves: search flight → check price → book → email ticket.
Bug: it repeats `search_flights` 6 times with the same input, wasting API calls.

```bash
python examples/travel_agent.py --loop    # shows waste
python examples/travel_agent.py --clean   # clean run
```

Expected finding:

```
[CRITICAL] Loop detected: search_flights repeated 6 times
```

**Important edge case:** Agent 2 *succeeds* at its task but still wastes money. Our tool catches problems even when there is no crash.

### Bonus built-in agents (Agent Lab, zero code)

| Agent | Problem | Detection |
|---|---|---|
| Refund + email | currency bug | C1 lineage |
| Runaway search | repeated calls | C2 loop + kill switch |
| Stale cache | 45-day-old value used | C5 stale data |

---

## Part 6 — Full demo script with all edge cases

### Setup
```bash
python backend/run.py
```
Open **http://localhost:8000** → **Agent lab**.

### Scene 1 — The silent bug (Agent 1)

1. Select **Refund + email agent**, bug ON → **Run live agent**
2. Steps appear one by one. Step 8 fails.
3. Diagnosis: `In-step transformation: INR → USD`, step 7, 94%
4. **Open full autopsy** → evidence chain
5. **Causal graph** → red arc from step 7 to 8
6. Say: *"The email failed at step 8. The mistake was at step 7. Logs only show the crash."*

### Scene 2 — The wasted-money bug (Agent 2)

1. Overview → **Run failure demo** OR run `python examples/travel_agent.py --loop`
2. Open the run → Timeline shows repeated identical `search_flights` calls
3. Diagnosis: `Loop detected`
4. Say: *"The task succeeded, but it wasted 6 API calls. We catch silent waste too."*

### Scene 3 — Stop a runaway agent (kill switch)

1. Agent lab → **Runaway search agent** → **Run live agent**
2. Wait for `LOOP DETECTED` + HIGH risk
3. **Stop agent** → terminated at last safe checkpoint
4. Say: *"We can intervene while the agent is alive, not just after it dies."*

### Scene 4 — Fix without changing code (breakpoint + data patch)

1. Debugger panel → **Breakpoint steps = 8** → **Set**
2. Run the refund agent → pause before `send_email()`
3. Edit JSON: `"currency": "INR"` → **Continue**
4. Agent succeeds. Root cause still reported at step 7.
5. Say: *"This is GDB for agents. Stop, inspect, change data, continue."*

### Scene 5 — Replay safely

1. Run the refund agent again (no breakpoint) → fails
2. **Replay from step 7** → **Awaiting approval** at the email gate
3. **Approve & resume** → `FAILED → SUCCESS`
4. Say: *"We never duplicate emails or charges. Side effects wait for approval."*

### Closing line

> "If an agent performs 50 actions and fails at action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure?"

---

## Part 7 — Every feature, in plain words

| Feature | What it does | Builder's problem it solves |
|---|---|---|
| Trace recorder | Saves every call | "I can't see what happened" |
| Timeline | Ordered list of steps | "Where did it go wrong?" |
| Step inspector | Input/output of one step | "What did the tool actually see?" |
| Watch variables | Current values | "What does the agent know right now?" |
| Breakpoints | Pause before a step | "I want to stop and look" |
| Step over | Advance one step | "Let me go slowly" |
| Data patching | Edit input while paused | "Test a fix instantly" |
| C1 lineage | Value changed unexpectedly | Silent corruption |
| C2 loop | Same call repeated | Wasted cost |
| C3 runaway | Too many calls / cost | Budget protection |
| C4 side effects | Gate emails/payments | No duplicates |
| C5 stale data | Old value used | Wrong decisions |
| Root cause | Earliest wrong step | Not just the final error |
| Evidence chain | Proof for diagnosis | Trust |
| Causal graph | Spread of bad value | Understanding impact |
| Replay | Re-run from checkpoint | Fast verification |
| Kill switch | Stop live agent | Safety |
| SDK + HTTP | Works with any agent | No lock-in |

---

## Part 8 — Connect ANY agent (three ways)

### A. Python agent, same process
```python
from agentcrash import RunRecorder, traced

@traced
def my_tool(x):
    return {"value": x * 2}

with RunRecorder("MyAgent", "task") as rec:
    my_tool(21)
    rec.finish("success")
```

### B. Python agent, any framework / process
```python
from agentcrash import AgentCrash

ac = AgentCrash()
ac.start("MyAgent", "task")

@ac.traced
def my_tool(x):
    return {"value": x * 2}

my_tool(21)
ac.finish("success")
```

Works with LangGraph, CrewAI, OpenAI Agents SDK, plain loops.

### C. Any other language
```
POST /api/ingest/start   {"agent_name": "MyAgent"}           → run_id
POST /api/ingest/event   {"run_id":...,"step_id":1,"tool":"search",
                          "input":{},"output":{}}
POST /api/ingest/finish  {"run_id":...,"status":"failed"}
```

Full details: `docs/INTEGRATIONS.md`.

---

## Part 9 — Large industry agent (1,000 lines)

| Concern | Answer |
|---|---|
| Do I rewrite my agent? | No. Wrap the tool functions only. |
| Many services? | Each service sends events with the same `run_id`. |
| Framework-specific? | No — we watch inputs/outputs, not the framework. |
| Production safe? | MVP is for dev/staging. See security below. |
| Performance? | One small record per tool call; SQLite is local. |
| Secret data? | Do not record secrets; redaction is on the roadmap. |

---

## Part 10 — Security (be honest)

**Good:** local-only, no cloud, no API key, no telemetry, works offline.

**MVP does not have:** login, encryption, role access, automatic secret redaction.

**Rules:** run on localhost/private network, do not expose port 8000 publicly, use dev/staging first, don't record passwords or customer PII in inputs.

Say this openly in the demo — judges respect honesty.

---

## Part 11 — Why us, not the big products

| | LangSmith / Langfuse / Braintrust | AgentCrash |
|---|---|---|
| Goal | Observability + evals | **Debugging + recovery** |
| Breakpoints | No | **Yes** |
| Live data patching | No | **Yes** |
| Deterministic root cause | No (eval-based) | **C1–C5 contracts** |
| Kill switch | No | **Yes** |
| Idempotent replay | No | **Yes** |
| Cost | SaaS, seats | **$0, local, open source** |
| Framework | SDK-centric | **SDK + HTTP, any language** |

**Three lines to remember:**

1. "We let you stop an agent and change its data — like GDB."
2. "We verify root cause against evidence, not an LLM guess."
3. "We never replay destructive actions without an idempotency gate."

---

## Part 12 — Common doubts, answered

| Doubt | Answer |
|---|---|
| Where do I add code? | Only on tool functions and one top-level `with`/`start()`. |
| Will it work with my custom agent? | Yes — we only watch function calls or HTTP events. |
| Do I need an LLM API key? | No for our tool. Your agent can use any model you like. |
| Is the diagnosis always right? | It is a hypothesis with evidence. You can inspect raw steps. |
| Can I replay payment tools? | Not blindly — approval + idempotency key required. |
| Is it secure? | Local for now; production hardening is on the roadmap. |
| What if no contract fires? | We say so and point at the failing step. No fake answer. |

---

## Part 13 — One-page command card

```bash
# start product
python backend/run.py                       # http://localhost:8000

# demo agents
python examples/refund_agent.py --bug
python examples/refund_agent.py --clean
python examples/travel_agent.py --loop
python examples/travel_agent.py --clean

# verify everything
python scripts/smoke_test.py

# reset dashboard
Overview → Reset
```

Dashboard clicks: **Agent lab → Run live agent → Diagnosis → Autopsy → Causal graph → Replay → Approve → Breakpoint → Stop agent**.

---

## Part 14 — Pre-demo checklist

- [ ] `python backend/run.py` running
- [ ] Browser open at localhost:8000
- [ ] Refund agent fails with step 7 diagnosis
- [ ] Travel agent shows loop finding
- [ ] Breakpoint at step 8 + currency patch succeeds
- [ ] Replay → approve → SUCCESS
- [ ] Kill switch terminates loop agent
- [ ] `python scripts/smoke_test.py` passes
- [ ] Dashboard reset
- [ ] PDF handbook ready to hand out

---

**Final truth to remember:** you are not showing a dashboard. You are showing a **debugger for software that acts on its own**. That is the story.
