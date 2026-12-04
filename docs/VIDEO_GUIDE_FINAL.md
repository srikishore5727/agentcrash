# AgentCrash — Final Video Recording Guide

**Simple English. Follow from top to bottom. Every button and every word is written for you.**

---

## Part 0 — Verification report (already done for you)

I tested everything before writing this guide. Real results:

| Feature | Test | Result |
|---|---|---|
| Start app | `python backend/run.py` | ✅ OK |
| Connect own agent | `agentcrash run <folder> AgentTest` | ✅ OK, 10 steps traced |
| Run buggy agent | `python main.py` | ✅ Failed with `INVALID_CURRENCY` |
| Timeline | Opened run → Timeline | ✅ 6–10 steps, clickable |
| Step inspector | Clicked step 5 | ✅ input/output/error/cost shown |
| Root cause | Autopsy | ✅ step 5, `INR → USD`, 94% |
| Evidence chain | Autopsy | ✅ received INR, emitted USD |
| Causal graph | Graph tab | ✅ red arc from cause to failure |
| Breakpoint | Set on `format_confirmation` | ✅ agent paused |
| Paused banner | Top of app | ✅ appeared with Open debugger |
| Patch data | `{"buggy": false}` | ✅ agent then succeeded |
| Continue | Pause card | ✅ runs to next breakpoint |
| Step over | Pause card | ✅ advances one tool |
| Continue to end | Pause card | ✅ finished without pauses |
| Replay | Replay from step 5 | ✅ new `[replay]` run |
| Approval | Approve & resume | ✅ SUCCESS, no duplicate side effect |
| Clean agent | `clean_agent/main.py` | ✅ zero findings |
| Delete traces | Clear all traces | ✅ 0 runs after confirm |
| Automated tests | `python -m pytest -q` | ✅ 6/6 pass |

Everything is working.

---

## Part 1 — Before you record (2 minutes)

### Open three windows

1. **Browser:** `http://localhost:8000`
2. **Terminal 1:** the AgentCrash server
3. **Terminal 2:** where you run agents

### Start the server

```powershell
cd C:\Users\sriki\agentcrash
python backend/run.py
```

### Make the screen clean

Click **Clear all traces** in the dashboard and confirm. The page should say **No agents connected yet**.

![Clean runs screen](screenshots/v-01-runs.png)

---

## Part 2 — Record the video (2 to 3 minutes)

Do these scenes in order. Read the **SAY** lines out loud.

### Scene 1 — Opening (15 seconds, no clicking)

**SAY:**
> "An AI agent can take many actions before it fails. A log shows only the final error. Today I will show how AgentCrash finds the real cause, pauses a live agent, changes its data, and replays the fix."

---

### Scene 2 — Run the broken agent (20 seconds)

**Terminal 2:**
```powershell
cd C:\Users\sriki\agentcrash\demo_agents\buggy_agent
python main.py
```

Show the output:

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

**SAY:**
> "This is all a normal log tells us. The payment failed. Why?"

---

### Scene 3 — Timeline (25 seconds)

Browser → **Runs** → `OrderAgent-BUGGY` → **Timeline**.

![Timeline](screenshots/v-02-timeline.png)

**SAY:**
> "AgentCrash recorded the full flow. Five steps worked, then step 6 failed."

Click step 5 (`format_confirmation`).

**SAY:**
> "Step 5 received INR and produced USD. Step 6 failed because of it."

---

### Scene 4 — Autopsy (25 seconds)

Click **Autopsy**.

![Autopsy](screenshots/v-03-autopsy.png)

**SAY:**
> "The root cause is step 5 — an in-step currency transformation, 94% evidence confidence. Evidence first, diagnosis second. No AI guessing."

---

### Scene 5 — Causal graph (15 seconds)

Click **Causal graph**.

![Causal graph](screenshots/v-04-graph.png)

**SAY:**
> "The red arc shows how the wrong currency travelled to the payment call."

---

### Scene 6 — Breakpoint and pause (30 seconds)

Go back to **Timeline** → **Debug controls**.

Type tool name: `format_confirmation` → click **Set breakpoint**.

Run the agent again in Terminal 2. The whole app shows a purple banner.

![Paused banner](screenshots/v-05-paused-banner.png)

Click **Open debugger**.

![Paused controls](screenshots/v-06-paused-controls.png)

**SAY:**
> "The agent paused before the bad tool. I can inspect its input, change it, and continue — like GDB."

In the JSON box, type:

```json
{"buggy": false}
```

Click **Continue**. The agent finishes successfully.

**SAY:**
> "We changed one value and the workflow succeeded. No code edit."

---

### Scene 7 — Replay (30 seconds)

Open the **original failed run** → **Autopsy** → **Replay from step 5**.

A new `[replay]` run appears with **AWAITING APPROVAL**.

Click the purple banner → **Replay & recovery** → **Approve & resume**.

![Replay success](screenshots/v-07-replay-success.png)

**SAY:**
> "Replay creates a new run; the original stays as proof. Before the payment, it pauses for approval so no duplicate side effect happens."

---

### Scene 8 — Clean agent (20 seconds)

**Terminal 2:**
```powershell
cd ..\clean_agent
python main.py
```

Open the clean run.

![Clean run](screenshots/v-08-clean-run.png)

**SAY:**
> "Same agent, no bug. Zero findings. We don't invent problems."

---

### Scene 9 — Delete traces (10 seconds)

Back to **Runs** → **Clear all traces** → confirm.

![Delete button](screenshots/v-09-delete-button.png)

**SAY:**
> "Users fully control their data."

---

### Scene 10 — Close (15 seconds)

**SAY:**
> "AgentCrash is a local, open-source, free debugger for AI agents. It records every step, finds the real cause with evidence, lets you pause and change a live agent, and safely replays the fix.
>
> If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure? That's AgentCrash."

---

## Part 3 — If the judge asks a question

| Question | Short answer |
|---|---|
| Is this just logging? | Logs show the crash; we show the chain and fix it live. |
| Why not LangSmith? | They trace and evaluate; we debug, intervene and recover. |
| Is root cause AI-generated? | No — deterministic contracts and evidence. |
| Can it work with our agent? | `agentcrash run <folder> Name` — one command, no code changes. |
| Other languages? | Three HTTP calls: start, event, finish. |
| Duplicate payments? | Replay pauses for approval and uses an idempotency key. |
| Cost? | $0 for our tool; agent cost measured or clearly estimated. |
| Secure? | Local-first; API key, CORS and redaction available. |

---

## Part 4 — If something goes wrong while recording

| Problem | Fix |
|---|---|
| No run appears | Wait 3 seconds; page refreshes automatically |
| Breakpoint not hit | Check exact tool name `format_confirmation`; click Set again |
| Purple banner appears | Click **Open debugger** |
| Agent paused | Leave patch `{}` and click Continue |
| Too many pauses | Click **Continue to end** or **Clear breakpoints** |
| Too many old runs | Click **Clear all traces** |
| Forgot what to say | Read the SAY line above |

---

## Part 5 — Final checklist

- [ ] Server running
- [ ] Traces cleared before recording
- [ ] Buggy agent ready
- [ ] Clean agent ready
- [ ] This PDF open
- [ ] Practise opening and closing lines once

**Start at Scene 1, end at Scene 10. You are ready.**
