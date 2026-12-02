# AgentCrash Quick Cheatsheet

**One page to rule the demo.** Print this or keep it open beside the dashboard.

---

## 0. Start (30 seconds)

```bash
start.bat                       # Windows
python backend/run.py           # macOS / Linux
```

Open **http://localhost:8000** → **Agent lab**. No API key, no cloud, no internet.

---

## 1. Mental model

> Agent = chatbot brain + tools + a loop of actions.
>
> AgentCrash = **GDB + flight recorder + recovery** for that loop.

| GDB | AgentCrash |
|---|---|
| `break N` | Breakpoint steps / tools |
| `print x` | Watch variables |
| `next` | Step over |
| stack trace | Execution timeline |
| core dump | SQLite trace |
| re-run after fix | Replay from checkpoint |

**Three pillars:** 🔍 Understand → 🧠 Diagnose → 🔁 Recover

---

## 2. Dashboard map

| Screen | Use |
|---|---|
| Overview | Stats, recent runs, contract rules, reset |
| Agent lab | Run 3 real agents, breakpoints, data patching |
| Live monitor | Loop demo + kill switch |
| Contract engine | See C1–C5 rules |
| Recent traces | Click any run → Timeline / Graph / Autopsy / Replay |

---

## 3. The six core workflows

### A. Run a real failing agent
Agent lab → select **Refund + email agent** (bug ON) → **Run live agent** → watch 8 steps appear → last step fails.

### B. Diagnose
Read the **Diagnosis** card → **Open full autopsy** → evidence chain → **Causal graph** (red arc = broken contract).

### C. Breakpoint + live data patch (the wow moment)
Debugger panel → **Breakpoint steps = `8`** → **Set** → **Run live agent** → pause card appears → edit JSON (`"currency": "INR"`) → **Continue** → agent succeeds. Root cause still reported at step 7.

### D. Replay + recovery
Autopsy → **Replay from step 7** → status **Awaiting approval** → **Approve & resume** → diff: `USD→INR`, `$5,000→₹5,000`, `FAILED→SUCCESS`.

### E. Loop + kill switch
Agent lab → **Runaway search agent** → `LOOP DETECTED` + HIGH risk → **Stop agent** → "last safe checkpoint: step N".

### F. Stale data
Agent lab → **Stale cache agent** → failure at step 5, root cause at step 4 (`Stale data used: amount from 45-day-old source`).

---

## 4. The three sample agents

| Agent | Bug | Detection | Root cause |
|---|---|---|---|
| Refund + email | `generate_email` turns INR into USD | C1 lineage | step 7 |
| Runaway search | same search repeated 4+ times | C2 loop | first repeat |
| Stale cache | 45-day-old amount used | C5 stale data | step 4 |

---

## 5. Contracts (detection rules)

| Rule | Detects | Confidence |
|---|---|---|
| C1 Value lineage | Value changed between steps or inside a step | 0.89–0.94 |
| C2 No-progress loop | Same tool + same input 4+ times | 0.99 |
| C3 Runaway budget | 30+ calls or $0.75+ | 0.95 |
| C4 Side-effect discipline | Replay must gate emails/payments | policy |
| C5 Stale data | Value older than 30 days used | 0.90 |
| Fallback | Unexplained failure → inspect manually | 0.00 |

**Evidence is fact. Diagnosis is a hypothesis. Never claim magic AI accuracy.**

---

## 6. Debugger controls

| Control | Meaning |
|---|---|
| Breakpoint steps | Pause before step number `8` |
| Breakpoint tools | Pause before tool `send_email` |
| Continue | Resume with edited input |
| Step over | Resume then pause at next step |
| Stop | Terminate at last safe checkpoint |
| Watch variables | Values the agent currently holds |

---

## 7. Connect your own agent (minimal code)

### Python, same process
```python
from agentcrash import RunRecorder, traced
@traced
def my_tool(x): return {"value": x * 2}
with RunRecorder("MyAgent", "task") as rec:
    my_tool(21)
    rec.finish("success")
```

### Python, any framework / process
```python
from agentcrash import AgentCrash
ac = AgentCrash(); ac.start("MyAgent", "task")
@ac.traced
def my_tool(x): return {"value": x * 2}
my_tool(21); ac.finish("success")
```

### Any language (3 HTTP calls)
```
POST /api/ingest/start   {"agent_name":"MyAgent"}          -> run_id
POST /api/ingest/event   {"run_id":...,"step_id":1,"tool":"search","input":{},"output":{}}
POST /api/ingest/finish  {"run_id":...,"status":"failed","error":"..."}
```

---

## 8. Fix workflow (14 steps, short version)

1. Reproduce → 2. Observe timeline → 3. Inspect step → 4. Verify evidence → 5. See causal graph → 6. Set breakpoint → 7. Patch data → 8. Fix code → 9. Replay → 10. Approve → 11. Verify recovery → 12. Add contract → 13. Clean re-run → 14. Save regression.

---

## 9. Judge demo order (3 minutes)

1. Run live agent (bug ON)
2. Diagnosis card
3. Autopsy + evidence chain
4. Causal graph
5. Replay → paused at gate
6. Approve → SUCCESS
7. Breakpoint patch (optional wow)
8. Loop → kill switch
9. Closing question: *"500 lines of logs, or the exact failing action?"*

---

## 10. Troubleshooting

| Symptom | Fix |
|---|---|
| Blank browser | Run `python backend/run.py` |
| 404 on `/health` | Use `/api/health` |
| No events | Wait for previous run or click Stop agent |
| Patch JSON error | Use valid JSON with double quotes |
| Patched step flagged | Expected — a manual patch is a real divergence |
| Loop won't stop | Click Stop agent (kill switch always works) |
| Cluttered dashboard | Overview → Reset |

---

## 11. Golden rules

- Cost = **measured** from provider usage when available, otherwise labelled **estimated**
- Trace = **fact**; diagnosis = **verified hypothesis**
- Root cause is the **earliest** verifiable step, not the final error
- Never blindly replay destructive side effects
- Replay is safe-prefix, not magic time travel
- If no contract fires, say so — don't invent a cause

**Tagline:** *Debug AI agents like you debug software.*
