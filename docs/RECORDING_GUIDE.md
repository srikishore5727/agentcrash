# AgentCrash — Demo Video Recording Guide

**Use this tonight. Follow it in order. Read the "Say" lines out loud.**

---

## Before you press record

### 1. Open three windows

| Window | What to show |
|---|---|
| Browser | `http://localhost:8000` |
| Terminal 1 | AgentCrash server: `python backend/run.py` |
| Terminal 2 | Where you run agents |

### 2. Set up the screen

- Browser zoom: 90% or 100%
- Make the browser wide
- Hide personal files/notifications
- Keep only the three sidebar items visible: **Runs**, **Remote debugger**, **Connect agent**

### 3. Start clean

Click **Clear all traces** in the dashboard (or run the command below). Confirm the dialog.

```bash
python -c "import sys; sys.path.insert(0,'backend'); from app import db; db.init_db(); db.clear_all()"
```

Refresh. **YOUR TRACES** should be empty.

### 4. Have these ready

```
demo_agents/
├── buggy_agent/main.py
├── clean_agent/main.py
└── blog_update/RUN_WITH_AGENTCRASH.bat
```

---

## Scene 1 — The problem (30 seconds, no screen)

**Say:**

> "An AI agent can take dozens of actions before it fails. A log usually shows only the final error. Today I'll show you how we find the real cause, pause a live agent, change its data, and replay the fix — like GDB for AI agents."

---

## Scene 2 — Connect a real multi-file agent (45 seconds)

**Do:**

Double-click:

```
demo_agents\blog_update\RUN_WITH_AGENTCRASH.bat
```

**Say:**

> "This is my own agent — plain Python, no framework. I did not change its code. One command connects it: `agentcrash run <folder>`."

Show the terminal output:

```
AgentCrash run: run_XXXX → http://localhost:8000
```

The agent fetches RSS feeds and builds a reading page.

---

## Scene 3 — Trace everything (30 seconds)

Open browser → **Runs** → `BlogUpdateAgent` → **Timeline**.

**Say:**

> "Every tool call is recorded with its input, output, time and status. Nothing is hidden."

Point at step 7 (failed `fetch_feed`).

> "One feed failed with HTTP 406. My agent's try/except swallowed it and still finished. AgentCrash recorded it anyway."

Click step 7 → step inspector shows the error.

---

## Scene 4 — The buggy agent fails (45 seconds)

Terminal:

```bash
cd demo_agents\buggy_agent
python main.py
```

Output:

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

**Say:**

> "Now a real failure. The log tells us the payment gateway failed. It does not tell us why."

---

## Scene 5 — Autopsy: root cause and evidence (45 seconds)

Browser → **Runs** → `OrderAgent-BUGGY` → **Autopsy**.

```
Cause: In-step context transformation: currency INR → USD
Origin: step 5 (format_confirmation)
Visible failure: step 6 (charge_card)
Confidence: 94%
```

**Say:**

> "The error appeared at step 6. The cause was step 5. We prove it with evidence: received INR, emitted USD, generated text with a dollar sign."

Point at the evidence chain.

**Say:**

> "The 'Re-analyse trace' button only re-checks recorded facts. It is not an AI guess."

---

## Scene 6 — Causal graph (20 seconds)

Click **Causal graph**.

**Say:**

> "The red arc shows how the wrong currency travelled from step 5 into the payment call at step 6."

---

## Scene 7 — Breakpoint + live data patch (60 seconds)

Open the failed run → **Timeline** → **Debug controls** → Tool name: `format_confirmation` → **Set breakpoint**.

Run the buggy agent again. Open its new run → **Timeline**. The paused session appears right there — no separate screen.

Edit JSON: change `"buggy": true` to `"buggy": false` (or currency INR) → **Continue**.

Terminal:

```
🔧 format_confirmation
🔧 charge_card
🔧 send_email
✅ Agent finished successfully.
```

**Say:**

> "We stopped the agent before the bad tool ran, changed its data, and continued — without editing code. That is GDB-style debugging."

### Optional: Step over

Set the breakpoint again → run → click **Step over**.

> "Step over advances one tool and pauses again, just like a debugger."

---

## Scene 8 — Replay from checkpoint (45 seconds)

Open the original failed run → **Replay from step 5**.

A new `[replay]` run appears with **AWAITING APPROVAL**.

Click the purple banner → **Replay & recovery** → **Approve & resume**.

Compare original FAILED with replay SUCCESS.

**Say:**

> "Replay creates a new copy — the original stays as proof. Before emails or payments, it pauses for approval so nothing is duplicated."

---

## Scene 9 — No false alarms (30 seconds)

Terminal:

```bash
cd ..\clean_agent
python main.py
```

Open the clean run: all steps green, **zero findings**.

**Say:**

> "Same agent, no bug. We do not invent problems."

---

## Scene 10 — Delete traces (20 seconds)

Back to **Runs** → click **Clear all traces** → confirm.

**Say:**

> "Users control their data. They can delete one trace or all traces from the dashboard."

Show a run with its trash icon too.

---

## Scene 11 — Connecting any other agent (30 seconds)

Open **Connect agent** screen. Show the one command:

```bash
agentcrash run C:\path\to\their_agent_folder TheirAgentName
```

**Say:**

> "Any agent builder can do this in one command. Other languages use three HTTP calls. No framework knowledge needed."

---

## Scene 12 — Close (20 seconds)

**Say:**

> "AI agents now act on the real world. When they fail, logs are not enough. AgentCrash is a local, open-source debugger that finds the real cause, lets you pause and change a live agent, and replays the fix safely — for any agent, in any language.
>
> If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure? That's AgentCrash."

---

## Feature checklist (make sure each appears)

| Feature | Scene |
|---|---|
| Trace every tool call | 3 |
| Timeline + step inspector | 3 |
| Error recorded even if caught | 3 |
| Root cause + evidence | 5 |
| Causal graph | 6 |
| Breakpoint | 7 |
| Continue | 7 |
| Step over | 7 |
| Live data patching | 7 |
| Replay + approval | 8 |
| No false alarms | 9 |
| Delete traces | 10 |
| Connect any agent | 11 |
| Framework/language agnostic | 11 |

---

## Fast judge Q&A

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash; we show the chain and let you fix it live. |
| Why not LangSmith? | They trace and evaluate; we debug, intervene and recover. |
| Is root cause an AI guess? | No — deterministic contracts plus evidence. |
| Can it work with our agent? | Python: one command. Other languages: three HTTP calls. |
| Can it pause a live agent? | Yes — breakpoint, inspect, patch, continue. |
| Duplicate emails/payments? | Replay pauses and uses idempotency keys. |
| Is it secure? | Local-first; API key, CORS and redaction available; accounts next. |
| Cost? | $0 for our tool; agent cost measured or clearly estimated. |
| What if no rule fires? | We say so and point at the failing step. |

---

## If something goes wrong during recording

| Problem | Fix |
|---|---|
| Browser blank | Check server is running |
| No run shown | Wait 3 seconds; it auto-refreshes |
| Breakpoint not hit | Check exact tool name; click Set again. When it hits, a purple banner appears at the top — click **Open debugger** |
| Agent stuck | Open the newest run → Timeline → Debug controls → Continue |
| Pausing at every tool | Old breakpoints are still set. Click **Continue to end** (ignores breakpoints for this run) or clear them with `POST /api/debug/breakpoints {"clear":true}` |
| Too many runs | Click Clear all traces |
| Forgot words | Read the Say line in this guide |

---

## Final checklist before recording

- [ ] Server running
- [ ] Browser clean, traces deleted
- [ ] Two agents ready
- [ ] Blog agent `.bat` ready
- [ ] Breakpoint tool name known: `format_confirmation`
- [ ] This PDF open
- [ ] Practise opening and closing lines once

**Remember:** you are showing a debugger for software that acts on its own.

**Run → Inspect → Diagnose → Pause → Patch → Continue → Replay → Recover.**
