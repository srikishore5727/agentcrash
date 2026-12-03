# Demo with agents written in VS Code (recommended for credibility)

You have **two demo modes**. Use both.

| Mode | Why it exists |
|---|---|
| **Agent Lab (built-in)** | Zero setup, deterministic failure, and the **only** place breakpoints / live data patching work |
| **Agents in VS Code (external)** | Proves real builders can integrate their own agents — this is the strongest credibility demo |

The dashboard auto-refreshes every 3 seconds, so external agents appear live.

---

## Setup (once)

1. Open VS Code on `C:\Users\sriki\agentcrash`
2. Terminal 1:
   ```bash
   python backend/run.py
   ```
3. Browser: `http://localhost:8000`
4. Terminal 2: run the agents below.

---

## The three external agents

### Agent 1 — broken refund agent

```bash
python examples/refund_agent.py --bug
```

Real output:

```
Run: run_XXXX   fault=ON
Agent failed: INVALID_CURRENCY
Diagnosis: In-step context transformation: currency INR → USD
Confidence: 94%
```

Refresh dashboard (auto). Click the run → **Autopsy** → evidence chain → **Causal graph**.

### Agent 2 — clean refund agent

```bash
python examples/refund_agent.py --clean
```

Output: `Diagnosis: none`. Open its run → zero findings. **No false alarms.**

### Agent 3 — travel agent with a loop bug

```bash
python examples/travel_agent.py --loop
```

Output:

```
[CRITICAL] Loop detected: search_flights repeated 6 times
```

Open the run → timeline shows repeated identical calls. Run `--clean` → zero findings.

---

## What works with external agents

| Feature | External agent | Built-in Agent Lab |
|---|---|---|
| Trace every tool call | ✅ | ✅ |
| Timeline + step inspector | ✅ | ✅ |
| Root cause + evidence | ✅ | ✅ |
| Causal graph | ✅ | ✅ |
| Cost (measured/estimated) | ✅ | ✅ |
| Replay from checkpoint | ✅ | ✅ |
| Idempotency approval | ✅ | ✅ |
| **Breakpoints / step-over** | ❌ | ✅ |
| **Live data patching** | ❌ | ✅ |
| Kill switch | ❌ (use loop detection) | ✅ |

Why? Breakpoints need the agent to pause **inside the server process**. External agents talk over HTTP and keep running.

**Demo strategy:** run external agents first for credibility, then open Agent Lab for the breakpoint "wow" moment and say:

> "For external agents we get full tracing, diagnosis and safe replay. Live breakpoints need the agent to run inside our runtime — that is what Agent Lab demonstrates."

---

## Write your own agent in 10 lines

Create `my_agent.py` in VS Code:

```python
from agentcrash import AgentCrash

ac = AgentCrash()                    # talks to localhost:8000
ac.start("MyAgent", "my task")

@ac.traced                           # wrap a tool
def search(q):
    return {"results": 8}

search("refund")                     # agent action
ac.finish("success")                 # analyse
```

Run it. Refresh dashboard. Your run is there.

---

## Judge script (60 seconds)

> "This agent was written in VS Code, not by us. It only added a decorator and a `start`/`finish`. It sends normal tool calls to our local server. Refresh — here is its run with every step recorded. It failed at the last step, but our evidence points to step six. We can replay from a safe checkpoint and approve the side effect. No rewrite, no API key, no cloud."

---

## Honest line if asked about breakpoints on their agent

> "Live breakpoints and data patching currently require running inside our Agent Lab runtime. For your external agent we provide tracing, root-cause evidence and safe replay today; adding a remote pause hook is the next step."
