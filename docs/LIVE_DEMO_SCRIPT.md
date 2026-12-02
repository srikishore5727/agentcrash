# AgentCrash — Live Demo Walkthrough (Video Script)

**This is not a textbook. This is a scene-by-scene script you can follow like a video.**
Every image below is a real screenshot captured from the running product. Every terminal output is real.

Read one scene, do the action, say the words. That's it.

---

## Before you start (30 seconds)

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Browser: **http://localhost:8000**

---

## Scene 0 — Open with the problem (20 seconds)

**Say:**

> "Imagine you deploy an AI agent that searches a customer, checks a refund policy, issues a refund and sends an email. It completes seven actions and then fails. Your log says only `INVALID_CURRENCY`. What happened during those seven actions? Let's find out — live."

**Show:** blank terminal. Do **not** open the dashboard yet. The story first.

---

## Scene 1 — Run the broken agent (30 seconds)

**Type:**

```bash
python examples/refund_agent.py --bug
```

**Real output:**

```
Run: run_4722   fault=ON
Dashboard: http://localhost:8000
Agent failed: INVALID_CURRENCY: expected INR, got USD
Diagnosis: In-step context transformation: currency INR → USD
Confidence: 94%
```

**Say:**

> "This is a real Python agent. Real function calls. The bug was injected inside `generate_email` — nobody pre-recorded this failure."

---

## Scene 2 — Dashboard overview (20 seconds)

Open **http://localhost:8000**.

![Overview](screenshots/demo-01-overview.png)

**Say:**

> "Every run is recorded. We can see successes, failures, critical errors and cost. Click any run to debug it."

---

## Scene 3 — Timeline of the failed run (30 seconds)

Click **RefundAgent run_4722**.

![Failed timeline](screenshots/demo-02-failed-timeline.png)

**Point at:**
- steps 1–5 ✓
- step 6 ⚠
- step 7 ❌

**Say:**

> "The error appeared at step 7. But the mistake happened at step 6. A normal log would only show you step 7."

Click step 6 in the timeline. Show its **input `currency: INR`** and **output `currency: USD`** in the step inspector.

---

## Scene 4 — Autopsy and evidence (40 seconds)

Click the **Autopsy** tab.

![Autopsy](screenshots/demo-03-autopsy.png)

**Say:**

> "AgentCrash tells us the cause: **in-step context transformation, INR to USD**, confidence 94%. The origin is step 6, the visible failure is step 7."

Point at the **evidence chain**:

1. Step 6 received `currency: "INR"`
2. Step 6 emitted `currency: "USD"`
3. Generated text contains `$5,000`

**Say:**

> "Notice the order: evidence first, interpretation second. We don't ask an AI to guess. A deterministic contract compared what the step received with what it emitted."

---

## Scene 5 — Causal graph (20 seconds)

Click **Causal graph** tab (or use an older captured view):

![Graph](screenshots/agentcrash-graph.png)

**Say:**

> "Here is the red arc — the bad currency value travelling from step 6 into the email at step 7. This is how we show impact, not just error."

---

## Scene 6 — Replay and recovery (40 seconds)

Go back to **Autopsy** → click **Replay from step 6**.

![Replay paused](screenshots/agentcrash-replay-paused.png)

**Say:**

> "The safe prefix is replayed offline. But before sending the email, we pause. We never blindly resend a real-world side effect."

Click **Approve & resume**.

![Replay success](screenshots/agentcrash-replay-success.png)

**Say:**

> "Recovery successful. USD became INR, the email was sent, and no duplicate was created."

---

## Scene 7 — The wow moment: breakpoint + live data patch (40 seconds)

Go to **Agent lab** → Debugger → **Breakpoint steps = 7** → **Set** → **Run live agent**.

Agent pauses before `send_email`.

![Breakpoint](screenshots/agentcrash-breakpoint.png)

Edit the JSON: `"currency": "USD"` → `"currency": "INR"` → **Continue**.

**Say:**

> "We stopped a live agent, changed its data, and continued — without touching its code. That is GDB-style debugging for AI agents."

---

## Scene 8 — Kill switch (30 seconds)

Agent lab → **Runaway search agent** → **Run live agent** → wait for `LOOP DETECTED` → **Stop agent**.

![Loop](screenshots/agentcrash-live-loop.png)
![Killed](screenshots/agentcrash-live-killed.png)

**Say:**

> "The agent repeated the same search. We detected the loop while it was still running and stopped it at the last safe checkpoint. That saves real money."

---

## Scene 9 — The agent with NO issue (30 seconds)

**Type:**

```bash
python examples/refund_agent.py --clean
```

**Real output:**

```
Run: run_4723   fault=OFF
Agent finished successfully.
Diagnosis: none
Confidence: 0%
```

Open run_4723 in the dashboard.

![Clean timeline](screenshots/demo-04-clean-timeline.png)

**Say:**

> "Same agent, bug off. Seven steps, all successful, zero findings. We don't invent problems — no false alarms."

---

## Scene 10 — Agent 2: succeeds but wastes money (40 seconds)

**Type:**

```bash
python examples/travel_agent.py --loop
```

**Real output:**

```
Run: run_4724   loop_bug=ON
Agent finished successfully (task succeeded).
Findings: 1
  [CRITICAL] Loop detected: search_flights repeated 6 times
```

Open run_4724 → Autopsy.

![Loop timeline](screenshots/demo-05-loop-timeline.png)
![Loop autopsy](screenshots/demo-06-loop-autopsy.png)

**Say:**

> "This agent booked the flight successfully. But it searched six times with the same input — wasted API calls, wasted money. Our tool catches silent waste even when there is no crash. That is a unique edge case."

---

## Scene 11 — Agent 2 clean (15 seconds)

```bash
python examples/travel_agent.py --clean
```

Output: `Findings: 0`

**Say:**

> "Same agent without the loop bug: zero findings."

---

## Scene 12 — Show where to add code in ANY agent (40 seconds)

**Say:**

> "You don't rewrite your agent. You wrap four places."

Show this on screen:

```python
from agentcrash import AgentCrash

ac = AgentCrash()                    # 1. connect
ac.start("MyAgent", "task")          # 2. start recording

@ac.traced                           # 3. wrap a tool
def my_tool(x):
    return {"answer": x * 2}

my_tool(21)                          # agent action
ac.finish("success")                 # 4. finish
```

**Say:**

> "For a 1,000-line industry agent, you wrap the tool functions once in a loop, or send three HTTP calls from any language. We watch inputs and outputs — not the framework."

---

## Scene 13 — Why the world needs this (30 seconds)

**Say:**

> "Agents now send emails, move money, edit code. 74% of deployed agents still need human checking. Published AI root-cause accuracy is only 8 to 33 percent. Teams need evidence, not guesses. We give them a debugger."

---

## Scene 14 — Security and honesty (20 seconds)

**Say:**

> "Today this runs locally — no cloud, no API key, no telemetry. It's safe for development and staging. We honestly don't have login, encryption or secret redaction yet; that's the production roadmap."

Judges respect honesty more than overclaiming.

---

## Scene 15 — Closing (20 seconds)

**Say:**

> "If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure? That's AgentCrash."

Hand them the **45-page handbook PDF**.

---

## Judge Q&A — fast answers

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash. We show the chain, evidence and replay. |
| Why not LangSmith? | They trace and evaluate. We debug, intervene and recover. |
| Is the root cause AI-generated? | No. Deterministic contracts + evidence. AI explanation is optional. |
| Can it stop a live agent? | Yes — kill switch at last safe checkpoint. |
| Can it patch data live? | Yes — breakpoints + JSON editing, then continue. |
| Does replay duplicate emails? | No — idempotency gate requires approval. |
| Does it work with our framework? | Yes — Python SDK or 3 HTTP calls from any language. |
| Is it secure? | Local-first for dev/staging. Production hardening is roadmap. |
| Does it cost anything? | $0. Open source, SQLite, no external API. |
| What if no rule catches the bug? | We say so and point at the failing step. No fake diagnosis. |

---

## Proof files (all real)

| Proof | File |
|---|---|
| Terminal outputs of all four agent runs | `docs/_demo_outputs.txt` |
| Overview | `docs/screenshots/demo-01-overview.png` |
| Failed timeline | `docs/screenshots/demo-02-failed-timeline.png` |
| Autopsy + evidence | `docs/screenshots/demo-03-autopsy.png` |
| Clean run | `docs/screenshots/demo-04-clean-timeline.png` |
| Loop timeline | `docs/screenshots/demo-05-loop-timeline.png` |
| Loop autopsy | `docs/screenshots/demo-06-loop-autopsy.png` |
| Breakpoint hit | `docs/screenshots/agentcrash-breakpoint.png` |
| Replay paused | `docs/screenshots/agentcrash-replay-paused.png` |
| Recovery success | `docs/screenshots/agentcrash-replay-success.png` |
| Kill switch | `docs/screenshots/agentcrash-live-killed.png` |

---

## Commands you will actually type

```bash
python backend/run.py
python examples/refund_agent.py --bug
python examples/refund_agent.py --clean
python examples/travel_agent.py --loop
python examples/travel_agent.py --clean
python scripts/smoke_test.py
```

**Remember the story: run → see → prove → fix → replay → recover → stop. That is the whole product.**
