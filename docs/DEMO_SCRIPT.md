# 3-minute judge demo — AgentCrash 3.0

Open with the problem, not the dashboard:

> "An agent searches a customer, checks policy, issues a refund and sends an email. It completes eight real tool calls and then fails. Your log says `INVALID_CURRENCY`. What happened during those eight actions? Let's find out — live."

---

## Part 1 — Watch a real agent break (60s)

1. Sidebar → **Agent lab**
2. Leave `Inject currency bug` **on**. Click **Run live agent**.
3. Point at the timeline: steps are appearing as the agent executes, not from a fixture.
4. `generate_email` receives INR and emits USD. `send_email` fails.

Say: *"This is a real Python tool decorated with our SDK. The bug lives inside the tool — nobody pre-recorded it."*

## Part 2 — Diagnose (60s)

1. Diagnosis card appears: **In-step context transformation: currency INR → USD** (step 7), visible failure step 8, 94% evidence confidence.
2. Click **Open full autopsy** → show the evidence chain (received INR / emitted USD / generated text with `$`).
3. Click **Causal graph** tab → red dashed arc from step 6/7 to step 8.
4. Say: *"We don't ask an LLM to guess. Contract C1 compares what a step received with what it emitted. The trace is fact; the diagnosis is a verified hypothesis with evidence."*

## Part 3 — Recover (45s)

1. **Replay from step 7** → new run appears.
2. It replays the safe prefix offline, corrects currency to INR, then **pauses at the idempotency gate** before email.
3. **Approve & resume** → diff shows USD→INR, `$5,000`→`₹5,000`, FAILED→SUCCESS.

Say: *"Reads replay automatically. Side effects wait for approval and reuse an idempotency key — no duplicate emails."*

## Part 4 — Let the judges use it (30s)

1. Sidebar → **Use with your own agent** panel in Agent Lab. Show the Python / curl / JavaScript snippets.
2. Run one live command if time allows:
   ```
   python examples/simple_agent.py --bug
   ```
   Refresh the dashboard → their run is there with a full diagnosis.

Closing question:

> "If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure?"

---

## Backup scenarios

- **Clean run:** toggle *Inject currency bug* off → all 8 steps succeed, no findings.
- **Loop + kill switch:** Overview → **Start loop demo** → HIGH risk → **Stop agent** → terminated at last safe checkpoint.
- **External agent:** `node examples/external_agent.js` → run appears from plain HTTP with no SDK.

## If a judge asks…

| Question | Answer |
|---|---|
| Is this just logging? | Logs show the crash. The causal chain shows the step that caused it, with evidence and replay. |
| Why not LangSmith? | They provide excellent tracing/evals. We focus narrowly on root-cause localisation, safe replay and runtime intervention. |
| Is the AI diagnosis reliable? | The trace is factual. Deterministic contracts produce findings; any AI explanation is a labelled hypothesis, never ground truth. Published LLM attribution accuracy is only 8–33%, which is why we don't rely on it. |
| Can you replay any agent? | No. Only replay-safe steps. Side effects are gated with idempotency keys. |
| Does it cost anything? | No. SQLite, static frontend, no external API, no account. Runs offline. |
