# AgentCrash — Complete Demo & Live Showcase Guide

**Read this PDF from top to bottom.** It explains the problem, why this product is different, and exactly what to click and say — in simple English.

---

## PART 0 — How to use this guide

| Part | What it gives you | When to read |
|---|---|---|
| 1 | The problem — say this before touching the computer | Learn once |
| 2 | What AgentCrash is and why it is different | Learn once |
| 3 | Start the product | Before recording |
| 4 | **The 13-scene showcase** — clicks, outputs, exact words | While recording |
| 5–8 | Feature map, judge answers, fixes, checklist | Keep as backup |

Every scene has three things: **what to click**, **what you will see**, and **what to SAY**. Read the **SAY** lines out loud. That is the whole presentation.

---

## PART 1 — The problem (say this first)

### 1.1 What is an AI agent?

A **chatbot** answers a question. An **agent** does work.

```
You:  "Process order 9281 and email the customer"

Agent: find order → check stock → calculate total
       → write email → charge card → send email
```

Each action is a **tool call**. One request can produce dozens of tool calls.

### 1.2 What goes wrong

In normal software, a crash gives you a stack trace, a line number and variables. You can reproduce it.

An agent usually gives you one line:

```
ERROR: INVALID_CURRENCY
```

But the real mistake happened several steps earlier:

```
1  find_order           ✓  amount=5000, currency=INR
2  check_inventory      ✓
3  calculate_total      ✓
4  format_confirmation  ✓  received INR, emitted USD   ← REAL CAUSE
5  charge_card          ✗  INVALID_CURRENCY            ← VISIBLE ERROR
```

The error appeared at step 5. The mistake was made at step 4. **That gap is the problem.**

### 1.3 The five questions developers actually ask

1. What did the agent see at each step?
2. Which tool call first went wrong?
3. Why did that step go wrong?
4. How did the bad value travel to the final failure?
5. Can we fix it without causing duplicate real-world side effects?

Logs answer none of these.

### 1.4 Why this matters in real life

| Real situation | Real cost |
|---|---|
| Agent writes `$5,000` instead of `₹5,000` | Wrong payment, angry customer |
| Agent loops and calls an API 500 times | Wasted API money |
| Agent sends the same email/payment twice | Duplicate side effect |
| Agent produces a confident wrong answer | Silent failure nobody notices |
| Same input gives a different result | Cannot reproduce, cannot fix |

### 1.5 Why existing tools are not enough

| Tool type | Good at | Missing |
|---|---|---|
| LangSmith, Langfuse, Braintrust | Traces, evaluation, datasets | Post-mortem only; framework-specific; no live breakpoints or data patching |
| Arize Phoenix / AX | OpenTelemetry tracing, local viewing | No GDB-style pause/continue, no evidence-backed root cause |
| Research tools (AgentDebugX, AgentRx) | Root-cause research | CLI/research oriented, not an everyday debugger |
| Plain logs | Cheap and universal | Show the crash, not the chain |

**The missing product:** a simple debugger that works on your own agent, in real time, with breakpoints, evidence and safe recovery.

### The one line to memorise

> "Logs show the crash. AgentCrash shows the chain that caused the crash — and lets you fix it live."

---

## PART 2 — Meet AgentCrash

### 2.1 One-line description

> **AgentCrash is GDB + a flight recorder + a recovery system for AI agents.**

Tagline: **Debug AI agents like you debug software.**

### 2.2 GDB → AgentCrash

| GDB (C programs) | AgentCrash (AI agents) |
|---|---|
| `break 5` | Breakpoint on a step or tool name |
| `print x` | Step inspector / watch variables |
| `next` | Step over |
| `continue` | Continue, optionally with patched data |
| `backtrace` | Execution timeline |
| Re-run after fix | Replay from a safe checkpoint |

### 2.3 Three pillars

| Pillar | Question it answers | Features |
|---|---|---|
| 🔍 **Understand** | What happened? | Trace every tool call, live timeline, step inspector |
| 🧠 **Diagnose** | Why did it happen? | Deterministic contracts C1–C5, root cause, evidence chain, causal graph |
| 🔁 **Recover** | Can we fix it safely? | Breakpoints, live data patching, checkpoint replay, approval gate |

### 2.4 Why it is different — the innovation

| Other tools | AgentCrash |
|---|---|
| Watch a run **after** it ends | **Pause a live agent** while it is running |
| Show a trace; you find the cause yourself | **Deterministic evidence chain** points to the real cause |
| Diagnosis often an LLM guess | **Rules C1–C5**, no guessing, confidence from rule strength |
| Replay is for viewing | Replay is a **safe recovery**: new run + approval before side effects |
| Tied to one framework | **Any agent, any language**: Python SDK or 3 HTTP calls |
| Cloud account often required | **Local-first, open source, $0** |
| No control during execution | **Breakpoint → patch data → continue**, like GDB |

### 2.5 Real-time problems we solve

| Problem | How AgentCrash solves it |
|---|---|
| Error appears late, cause is early | Timeline + Autopsy find the earliest bad step |
| Bad value spreads through steps | Causal graph shows the red path from cause to failure |
| Need a quick experiment | Pause at breakpoint, change one value, continue — no code edit |
| Risk of duplicate payment/email | Replay pauses for approval and uses an idempotency key |
| Runaway loop burns money | Contract C2/C3 detect no-progress and budget overrun |
| Clean agent falsely accused | Zero findings on successful runs — no invented problems |
| Different frameworks/languages | Three HTTP calls: start, event, finish |

### 2.6 Honest notes (good to say out loud)

- The trace is **fact**; the diagnosis is **evidence-backed interpretation**, not magic AI.
- If no rule fires, we say so and point at the failing step.
- Replay **never overwrites** the original failed run.
- The tool runs locally today at **$0**. Production hardening (accounts, audit logs, hosting) is on the roadmap.

---

## PART 3 — Start the product

```powershell
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Open **http://localhost:8000**

The sidebar has only three items:

- **Runs** — agents you connect
- **Remote debugger** — breakpoints and live control
- **Connect agent** — copy-paste integration code

Nothing fake. No demo buttons. No fake cost card.

Clean the screen: click **Clear all traces** and confirm.

![Clean runs screen](screenshots/v-01-runs.png)

---

## PART 4 — The showcase: 13 scenes

Do these in order. Total time: 3–5 minutes.

### Scene 0 — Clean start (10 seconds)

Check: no runs in the sidebar, no breakpoints. If unsure, click **Clear all traces** and **Clear breakpoints**.

### Scene 1 — Opening (15 seconds)

**SAY:**
> "An AI agent can take many actions before it fails. A normal log shows only the final error. Today I will show how AgentCrash finds the real cause, pauses a live agent, changes its data, and safely replays the fix."

### Scene 2 — Run the broken sample agent (20 seconds)

```powershell
cd C:\Users\sriki\agentcrash\demo_agents\buggy_agent
python main.py
```

Terminal shows:

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

**SAY:**
> "This is all a normal log tells us. The payment failed. Why?"

### Scene 3 — Timeline / backtrace (25 seconds)

Browser → **Runs** → `OrderAgent-BUGGY` → **Timeline**.

![Timeline](screenshots/v-02-timeline.png)

**SAY:**
> "AgentCrash recorded the full flow. The first steps worked, then step 5 produced a bad value and step 6 failed."

Click step 5 (`format_confirmation`) to show its input, output, error, time and cost.

**SAY:**
> "This is the backtrace: step 5 received INR and produced USD. Step 6 failed because of it."

### Scene 4 — Autopsy / root cause (25 seconds)

Click **Autopsy**.

![Autopsy](screenshots/v-03-autopsy.png)

You will see:

```
Cause:  In-step context transformation: currency INR → USD
Origin: step 5 (format_confirmation)
Visible failure: step 6 (charge_card)
Confidence: 94%
```

Evidence: step 5 received `INR`, step 5 emitted `USD`, text contained `$`.

**SAY:**
> "The error appeared at step 6, but the cause was step 5. Evidence first, diagnosis second — no AI guessing."

### Scene 5 — Causal graph (15 seconds)

Click **Causal graph**.

![Causal graph](screenshots/v-04-graph.png)

Point at the red arc from step 5 to step 6.

**SAY:**
> "The red arc shows how the wrong currency travelled from the email step to the payment step."

### Scene 6 — Breakpoint + change data (40 seconds) — the wow moment

Back to **Timeline** → **Debug controls**.

1. Tool name: `format_confirmation` → **Set breakpoint**
2. Run the buggy agent again: `python main.py`
3. Purple banner appears → **Open debugger**

![Paused banner](screenshots/v-05-paused-banner.png)

![Paused controls](screenshots/v-06-paused-controls.png)

The pause card shows the real input:

```json
{"amount": 5000, "currency": "INR", "buggy": true}
```

Replace `{}` in the patch box with **only** the field you change:

```json
{"buggy": false}
```

Click **Continue**. Terminal now shows:

```
🔧 format_confirmation
🔧 charge_card
🔧 send_email
✅ Agent finished successfully.
```

**SAY:**
> "We stopped a live agent before the bad tool, changed one value in the browser, and continued — without editing code. The `buggy` switch caused USD; flipping it to false removes the bug for that run."

**Note:** changing `"currency": "INR"` would NOT fix it — the tool still sees `buggy: true` and overwrites the currency again. Change the field that controls the behaviour.

### Scene 7 — All debug buttons (30 seconds)

From the pause card:

| Button | Meaning | Kid version |
|---|---|---|
| **Continue** | Run to the next breakpoint | "run to the next red dot" |
| **Step over** | Advance one tool, then pause | "do one more action, then stop" |
| **Continue to end** | Ignore all breakpoints and finish | "ignore red dots, just finish" |
| **Clear breakpoints** | Remove all breakpoints | "erase all red dots" |

**SAY:**
> "These are the same controls you use in GDB: continue, step over, and run to the end."

### Scene 8 — Replay & recovery (35 seconds)

Open the **original failed run** → **Autopsy** → **Replay from step 5**.

A **new** run appears with `[replay]` in its name and status **AWAITING APPROVAL**.

Click the purple banner → **Replay & recovery** → **Approve & resume**.

![Replay success](screenshots/v-07-replay-success.png)

**SAY:**
> "Replay creates a new run; the original stays as proof. It pauses before the payment for approval so no duplicate side effect happens. Original FAILED, replay SUCCESS."

### Scene 9 — Clean agent / no false alarms (20 seconds)

```powershell
cd ..\clean_agent
python main.py
```

Open the clean run: all green, **zero findings**.

![Clean run](screenshots/v-08-clean-run.png)

**SAY:**
> "Same agent, no injected bug, zero findings. We do not invent problems on successful runs."

### Scene 10 — Connect YOUR agent with zero code changes (20 seconds)

**SAY:**
> "The two sample agents use our SDK directly. But our real agent was never edited. One command wraps its tools automatically."

```powershell
agentcrash run C:\Users\sriki\agentcrash\demo_agents\blog_update MyAgent
```

What it does: imports your `agent.py`, wraps its public tool functions, calls your original `main()`, and sends every step to AgentCrash.

### Scene 11 — Pause + change data on YOUR blog agent (50 seconds)

This is the most convincing scene: your own code, your own data.

1. **Clear all traces** and **Clear breakpoints**
2. Open any run → **Timeline** → **Debug controls**
3. Tool name: `build_html` → **Set breakpoint**
4. Run:
   ```powershell
   agentcrash run C:\Users\sriki\agentcrash\demo_agents\blog_update MyAgent
   ```
5. Purple banner → **Open debugger**

![Blog paused banner](screenshots/b-01-banner.png)

![Blog paused controls](screenshots/b-02-controls.png)

6. Show `Original input:` — the agent's real article and real reading brief
7. Replace `{}` with:

```json
{"brief":{"what":"AgentCrash changed this line LIVE at a breakpoint","why":"No source code was edited","learn":"Compare this with the original article"}}
```

8. Click **Continue**. The agent opens `daily_tech_read.html`.

![Patched page](screenshots/b-03-patched-page.png)

**SAY:**
> "This is my own agent — I never edited its code. We paused it before it built the page, changed its reading brief in the browser, and continued. The generated page now contains our words. That is live data manipulation."

**Important:** all three keys (`what`, `why`, `learn`) must be present. The other tools (`fetch_feed`, `choose_article`, `make_reading_brief`) contain a date object that cannot survive a JSON round-trip, so do not patch them. `build_html` + `brief` is the safe demo.

### Scene 12 — Delete traces (10 seconds)

Back to **Runs** → **Clear all traces** → confirm.

![Delete button](screenshots/v-09-delete-button.png)

**SAY:**
> "The user fully controls the data. Traces can be deleted completely."

### Scene 13 — Closing (20 seconds)

**SAY:**
> "AgentCrash is a local, open-source, free debugger for AI agents. It records every step, finds the real cause with evidence, lets you pause and change a live agent, and safely replays the fix. If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure? That's AgentCrash."

---

## PART 5 — Feature map: where to click

| What you want | Where | What happens |
|---|---|---|
| See all steps | Runs → click run → **Timeline** | Full flow, start to end |
| Inspect one step | Click a step | Input, output, error, latency, cost |
| Find the real cause | **Autopsy** | Earliest failing step + evidence + confidence |
| See value propagation | **Causal graph** | Red arc from cause to failure |
| Pause before a tool | **Debug controls** → set tool name → run again | Agent stops before that tool |
| Change data live | Pause card → edit JSON → **Continue** | Agent uses your edited input |
| Advance one tool | Pause card → **Step over** | One step, then pause again |
| Run to next breakpoint | Pause card → **Continue** | Next breakpoint or end |
| Ignore breakpoints | Pause card → **Continue to end** | Finishes without pauses |
| Remove breakpoints | **Clear breakpoints** | All red dots removed |
| Fix from checkpoint | **Replay from step N** | New run, approval before side effects |
| Detect loops / runaway | Contracts C2 / C3 | No-progress and budget overrun flagged |
| Detect stale data | Contract C5 | Old cache value consumed |
| Non-Python agents | 3 HTTP calls | Any language works |
| Delete data | **Clear all traces** | Everything removed |

---

## PART 6 — Judge Q&A (short answers)

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash; we show the chain and let you fix it live. |
| Why not LangSmith/Langfuse? | They trace and evaluate. We debug, intervene and recover. |
| Is the root cause AI-generated? | No. Deterministic contracts C1–C5 plus recorded evidence. |
| Can it stop a live agent? | Yes — breakpoints pause it before a chosen tool. |
| Can you patch data live? | Yes — edit the JSON in the pause card and continue. |
| What about duplicate payments? | Replay pauses at side effects with an idempotency key. |
| Does it work with our framework? | Python SDK or 3 HTTP calls — any framework or language. |
| Cost? | $0 for AgentCrash. Agent cost is measured or labelled estimated. |
| Secure? | Local-first; API key, CORS and redaction available. |
| What if no rule fires? | We say so and point at the failing step. No fake answer. |
| Why does Replay create another run? | The original is kept as proof; the replay is the corrected copy. |
| Why AWAITING APPROVAL? | The replay is paused before a side effect, not failed. Approve it. |

---

## PART 7 — If something goes wrong

| Problem | Fix |
|---|---|
| Browser blank | Check `python backend/run.py` is running |
| No run appears | Wait 3 seconds; dashboard refreshes automatically |
| No purple banner | Tool name must be exactly `format_confirmation` or `build_html` |
| Text disappears while typing | Already fixed — the patch box no longer resets |
| JSON error | Use double quotes and keep valid JSON |
| Blog page shows old patched text | Run the agent once with **no breakpoints** to regenerate it |
| Pauses at 7 places | You broke on `fetch_feed` — click **Continue to end** |
| Agent stuck at pause | Open newest run → Timeline → **Continue** |
| Too many old runs | Click **Clear all traces** |
| Forgot what to say | Read the SAY line in the scene |

---

## PART 8 — Final checklist and files

### Before you record

- [ ] Server running: `python backend/run.py`
- [ ] Browser at `http://localhost:8000`
- [ ] Traces cleared, breakpoints cleared
- [ ] Buggy agent ready
- [ ] Clean agent ready
- [ ] Blog agent ready
- [ ] This PDF open
- [ ] Opening and closing lines practised once

### During recording

- [ ] Scene 2: buggy agent fails
- [ ] Scene 4: Autopsy shows step 5 cause
- [ ] Scene 5: causal graph red arc
- [ ] Scene 6: breakpoint patch → success
- [ ] Scene 8: replay → approve → SUCCESS
- [ ] Scene 9: clean agent → zero findings
- [ ] Scene 11: blog agent patched page
- [ ] Scene 12: traces deleted

### Important paths

| Thing | Path |
|---|---|
| Repository | `C:\Users\sriki\agentcrash` |
| Dashboard | `http://localhost:8000` |
| Buggy agent | `demo_agents\buggy_agent\main.py` |
| Clean agent | `demo_agents\clean_agent\main.py` |
| Your blog agent | `demo_agents\blog_update\agent.py` |
| GitHub | https://github.com/srikishore5727/agentcrash |

---

## The truth to remember

You are not presenting a dashboard. You are presenting a **debugger for software that acts on its own**.

**Run → Inspect → Diagnose → Pause → Patch → Continue → Replay → Recover.**

That is AgentCrash. Start at Scene 1, end at Scene 13. You are ready.
