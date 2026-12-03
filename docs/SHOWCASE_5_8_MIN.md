# AgentCrash — 5 to 8 Minute Showcase (Run of Show)

**This is the only document you need on demo day.**
Follow it in order. The words in **"Say:"** blocks are what you speak. The commands and clicks are what you do.

Everything runs locally. We say plainly: *"today it runs locally; next we are hardening it for production and public hosting."*

---

## Before you walk in (2 minutes)

- [ ] Terminal open in `C:\Users\sriki\agentcrash`
- [ ] `python backend/run.py` running
- [ ] Browser at **http://localhost:8000** (Overview screen)
- [ ] `AgentCrash_SHOWCASE.pdf` open on another screen or printed
- [ ] Demo data clean: Overview shows Active 0, Success 2, Failed 2, Critical 1, Cost $0.22
- [ ] Practise these 4 commands once:
  ```
  python examples/refund_agent.py --bug
  python examples/refund_agent.py --clean
  python examples/travel_agent.py --loop
  python examples/travel_agent.py --clean
  ```

If the dashboard is cluttered: click **Overview → Reset**.

---

## The timing map

| Time | Scene | Screen |
|---|---|---|
| 0:00–0:40 | The problem story | No screen — just talk |
| 0:40–1:20 | What we built + local positioning | Dashboard overview |
| 1:20–2:40 | Agent 1 fails — diagnose with evidence | Timeline → Autopsy → Causal graph |
| 2:40–3:40 | Breakpoint + live patch + replay | Agent Lab → Pause card → Replay |
| 3:40–4:40 | Agent 1 clean — no false alarms | Clean timeline |
| 4:40–5:40 | Agent 2 loop + kill switch | Loop timeline / Live monitor |
| 5:40–6:40 | "Use it with my agent" | Integration snippets |
| 6:40–7:20 | Architecture + why we win | Talk + contract engine screen |
| 7:20–8:00 | Closing + questions | Overview |

---

## 0:00–0:40 — Open with the problem (no screen)

**Say:**

> "Imagine an AI agent that searches a customer, checks a refund policy, issues a refund and sends an email. It performs eight real actions — and then fails. Your production log says only: `INVALID_CURRENCY`.
>
> What happened during those eight actions? The error appeared at step seven, but the mistake happened at step six. Logs show the crash. They don't show the chain that caused it.
>
> That is the problem AgentCrash solves."

Pause. Then:

> "We built a debugger for AI agents — like GDB, but for software that acts on its own."

---

## 0:40–1:20 — Dashboard + honest positioning

Show the **Overview** screen.

![Overview](screenshots/demo-01-overview.png)

**Say, pointing at each card:**

> "Active agents: none running right now. Successful runs: two. Failed runs: two — both with full traces. Critical errors: one — that means one finding backed by hard evidence. Agent cost: 22 cents, clearly labelled estimated, because these are scripted demo steps. Our own infrastructure costs zero."

Then the positioning line:

> "As of today this runs completely locally — no cloud, no API key, no account, no internet needed. That is why it is fast and free to demonstrate. We are now hardening it for production: API keys, multi-user accounts and hosted persistence are on the roadmap."

---

## 1:20–2:40 — Agent 1: a real agent that goes wrong

In the terminal:

```bash
python examples/refund_agent.py --bug
```

**Real output appears:**

```
Run: run_XXXX   fault=ON
Agent failed: INVALID_CURRENCY: expected INR, got USD
Diagnosis: In-step context transformation: currency INR → USD
Confidence: 94%
```

**Say:**

> "This is a real Python agent. Real function calls. The bug was injected inside the email-writing tool — nobody pre-recorded this."

Switch to browser. Click **RefundAgent** run in the sidebar → **Timeline**.

![Failed timeline](screenshots/demo-02-failed-timeline.png)

**Say:**

> "Steps one through five are fine. Step seven fails. But look at step six — that is where the mistake is."

Click step 6 → step inspector shows input `INR`, output `USD`.

Click **Autopsy** tab.

![Autopsy](screenshots/demo-03-autopsy.png)

**Say:**

> "The diagnosis: in-step context transformation, INR to USD, 94% evidence confidence. Origin: step six. Visible failure: step seven. And here is the evidence chain: received INR, emitted USD, and the email body contains a dollar sign. Evidence first, interpretation second — we do not ask an AI to guess."

Click **Causal graph**.

![Graph](screenshots/agentcrash-graph.png)

**Say:**

> "The red arc shows how the bad value travelled from step six into step seven. That is impact, not just an error."

---

## 2:40–3:40 — The wow moment: breakpoints + replay

Go to **Agent lab** → Debugger → **Breakpoint steps = 7** → **Set** → **Run live agent**.

Agent pauses before `send_email`.

![Breakpoint](screenshots/agentcrash-breakpoint.png)

**Say:**

> "We stopped a live agent before the failing tool. This is a real breakpoint — the agent has not executed this step yet."

Edit the JSON in the pause box: change `"currency": "USD"` to `"currency": "INR"` → **Continue**.

**Say:**

> "We changed its data while it was paused, and continued. The email succeeds — without changing a single line of agent code. That is GDB-style debugging for AI agents."

Now run it again without a breakpoint so it fails. Then **Replay from step 6** → **Approve & resume**.

![Replay success](screenshots/agentcrash-replay-success.png)

**Say:**

> "Replay restarts from a safe checkpoint. Before the email, it pauses at an idempotency gate — we never duplicate a real-world side effect. After approval: USD became INR, the email was sent, FAILED became SUCCESS."

---

## 3:40–4:40 — Agent 1 clean: no false alarms

Terminal:

```bash
python examples/refund_agent.py --clean
```

**Real output:**

```
Agent finished successfully.
Diagnosis: none
Confidence: 0%
```

Open the clean run.

![Clean timeline](screenshots/demo-04-clean-timeline.png)

**Say:**

> "Same agent, bug off. Seven steps, all successful, zero findings. We don't invent problems. If no contract fires, we say so."

---

## 4:40–5:40 — Agent 2: succeeds but wastes money

Terminal:

```bash
python examples/travel_agent.py --loop
```

**Real output:**

```
Agent finished successfully (task succeeded).
Findings: 1
  [CRITICAL] Loop detected: search_flights repeated 6 times
```

Open the run → Autopsy.

![Loop autopsy](screenshots/demo-06-loop-autopsy.png)

**Say:**

> "This agent booked the flight successfully — but it searched six times with the same input. Wasted API calls, wasted money. We catch silent waste even when there is no crash."

Then **Agent lab → Runaway search agent → Run live agent → Stop agent**.

![Killed](screenshots/agentcrash-live-killed.png)

**Say:**

> "And when an agent is truly out of control, we detect the loop live and stop it at the last safe checkpoint."

Run clean version:

```bash
python examples/travel_agent.py --clean
```

**Say:** "Same agent without the bug: zero findings."

---

## 5:40–6:40 — Let the judges use it

Go to **Agent lab → Use with your own agent** and show the three snippets (Python / curl / JavaScript).

**Say:**

> "You don't rewrite your agent. If it is Python, add `@traced` to your tools and wrap the run once. If it is in another process or framework, use the remote client. If it is any other language, send three HTTP calls. We watch inputs and outputs — we don't care what is inside the agent's brain."

Show the tiny example:

```python
from agentcrash import AgentCrash
ac = AgentCrash()
ac.start("MyAgent", "task")

@ac.traced
def my_tool(x):
    return {"value": x * 2}

my_tool(21)
ac.finish("success")
print(ac.analysis()["root_cause"])
```

**Say:**

> "The repository is public: `github.com/srikishore5727/agentcrash`. Clone it, run `start.bat`, and your agent's trace appears in the dashboard."

---

## 6:40–7:20 — Architecture + why we stand out

Show **Contract engine** screen briefly.

**Say:**

> "Five deterministic contracts: value lineage, no-progress loops, runaway budget, side-effect discipline, and stale data. If none fire, we say 'inspect manually' — we do not fabricate a cause.
>
> Other tools trace and evaluate. We debug and recover: breakpoints, live data patching, evidence-backed root cause, safe replay, and a kill switch. Local, open source, framework-agnostic, zero cost."

Cost honesty line:

> "Cost is labelled measured when it comes from a real provider's token usage, estimated when it is a demo value. Trust comes from knowing where the number came from."

---

## 7:20–8:00 — Finish strong

**Say:**

> "To summarise: AI agents now send emails, move money and edit code. When they fail, a log line is not enough. AgentCrash is a debugger for that new kind of software — it records every action, finds the real cause with evidence, lets you stop and patch a live agent, and safely replays the fix.
>
> If an agent performs fifty actions and fails on action fifty, would you rather read five hundred lines of logs, or click the exact action that caused the failure?
>
> That's AgentCrash. Thank you — happy to take questions."

Stop talking. Invite questions.

---

## If something goes wrong (recovery table)

| Problem | What to do |
|---|---|
| Browser blank | Check terminal for `Uvicorn running on 127.0.0.1:8000`; restart `python backend/run.py` |
| Run not in sidebar | Click **Overview → Reset**, then run the agent again |
| Breakpoint didn't hit | Make sure breakpoint step is `7` for the refund agent; click **Set** again |
| Patch JSON error | Use double quotes and valid JSON; re-paste the original from the pause card |
| Agent still running | Click **Stop agent** — kill switch always works |
| Dashboard numbers look odd | Click **Overview → Reset** — seeding restores the clean demo |
| Forgot what to say | Open the PDF at this scene and read the "Say:" block |

**Golden rule:** never panic. Reset, re-run, continue. The product is deterministic.

---

## 15 judge questions — one-line answers

1. **Just logging?** Logs show the crash; we show the chain, evidence and replay.
2. **Why not LangSmith?** They trace and evaluate; we debug, intervene and recover.
3. **AI diagnosis reliable?** Deterministic contracts + evidence; AI explanation is optional.
4. **Can you stop a live agent?** Yes — kill switch at last safe checkpoint.
5. **Patch data live?** Yes — breakpoints + JSON edit + continue.
6. **Duplicate emails?** No — idempotency gate needs approval.
7. **Our framework?** Python SDK or 3 HTTP calls from any language.
8. **Secure?** Local-first today; API key, CORS, redaction available; accounts next.
9. **Cost?** $0 for our tool; measured or estimated clearly separated.
10. **Can it replay any agent?** Only replay-safe steps; side effects gated.
11. **What if no rule fires?** We say so and point at the failing step.
12. **1,000-line agent?** Wrap tool functions once; don't touch the brain.
13. **Why open source?** Anyone can inspect, run and contribute; MIT licensed.
14. **Why local only?** Fast, free, private demo; deployment blueprints are in the repo.
15. **Next step?** Multi-user production hosting, then framework adapters and CI regression tests.

---

## Never say these

- "Our AI is 99% accurate at root cause" — we use deterministic evidence, not guesses
- "We replace LangSmith" — we complement it
- "It's production ready for everyone" — say "local today, hardening for production"
- "It costs nothing for the agent" — our tool costs $0; agent token cost is tracked separately

---

**End of run of show. Follow the scenes in order and you cannot get lost.**
