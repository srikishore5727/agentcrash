# AgentCrash — Problem Statement & Proposed Solution

**Hackathon submission**
**Team / Student:** Srikishore S
**Repository:** https://github.com/srikishore5727/agentcrash
**Date:** December 2026

---

## 1. Executive summary

AI agents are moving from answering questions to **taking actions**: searching the web, calling APIs, modifying databases, sending emails and processing payments. A single request can produce dozens of autonomous tool calls before it succeeds or fails.

When such an agent fails, existing logs usually show only the **final error** — for example `INVALID_CURRENCY` from a payment gateway. The actual mistake often happened several steps earlier, such as an agent silently converting `₹5,000` into `$5,000` while generating an email. Developers are left reading large traces, guessing, and trying to reproduce non-deterministic behaviour.

**AgentCrash is a local-first debugger, flight recorder and recovery engine for AI agents.** It records every tool call with its inputs and outputs, detects root causes using deterministic contracts, presents evidence, lets developers pause a running agent and change its data like GDB, and safely replays from a checkpoint with approval gates for side effects. It connects to existing agents in any language via a small Python SDK or three HTTP calls.

We validated the product with two real multi-file agents: one with an injected bug and one clean. The broken agent's payment failure is traced back to the exact earlier tool call, fixed live at a breakpoint, and recovered through replay. The clean agent produces zero findings.

---

## 2. Problem statement

### 2.1 The real-world problem

Traditional software is deterministic. A crash produces a stack trace, a line number, variables and a reproducible path. Developers can attach GDB, set breakpoints, inspect memory and stop execution.

AI agents are different:

- They are **probabilistic** — the same input can produce a different plan
- They are **long-horizon** — one task can involve dozens of tool calls
- They are **compounding** — an error in step 3 can surface as a crash in step 9
- They are **silent** — many failures never raise an error; the agent confidently produces a wrong result
- They are **framework-diverse** — teams build agents with LangGraph, CrewAI, custom loops, or in any language

A log line like `Tool execution failed` does not answer the questions developers actually have:

1. What did the agent see at each step?
2. Which tool call first went wrong?
3. Why did that step go wrong?
4. How did the bad value spread to the final failure?
5. Can we reproduce and fix it without causing duplicate real-world side effects?

### 2.2 Illustrative failure chain

```
User request: "Refund order 9281 and email the customer"

1  search_customer   ✓
2  search_order      ✓  amount=5000, currency=INR
3  get_policy        ✓
4  refund_api        ✓
5  verify_refund     ✓
6  generate_email    ⚠  received INR, emitted USD   ← REAL CAUSE
7  send_email        ✗  INVALID_CURRENCY            ← VISIBLE ERROR
```

The final error is at step 7. The root cause is at step 6. Most observability tools show the trace, but the developer still has to manually inspect it and guess.

### 2.3 Evidence that this problem matters

- An industry study of deployed agents found that **74% rely primarily on human-in-the-loop evaluation** and that reliability remains the main unsolved challenge ([Measuring Agents in Production](https://arxiv.org/html/2512.04123v1)).
- Research on production agent runtimes documents **silent failures** where errors never reach humans in actionable form ([Silent Failures in LLM Agent Runtime](https://arxiv.org/html/2606.14589)).
- A field-wide assessment found that agent telemetry captures what agents did, but **how they arrived at a decision remains an open problem** ([Partnership on AI](https://partnershiponai.org/wp-content/uploads/2026/10/PAI_obervability-gap-in-ai-agents.pdf)).
- Published automated root-cause attribution accuracy is low (8–33% in several studies), so LLM-only diagnosis is not trustworthy enough on its own.
- EMNLP 2026's AgentDebugX confirms the gap: existing tools replay traces but provide little support for root cause and recovery ([AgentDebugX](https://aclanthology.org/2026.emnlp-demos.52)).

### 2.4 Why existing tools are not enough

| Tool category | Strength | Gap |
|---|---|---|
| LangSmith, Langfuse, Braintrust | Tracing, evaluation, datasets, replay from a step | Post-mortem; framework-centric; no live breakpoints or data patching |
| Arize Phoenix / AX | OpenTelemetry tracing, local debugging, failure discovery | No GDB-style pause/continue or deterministic evidence chain |
| Research tools (AgentDebugX, AgentRx) | Root-cause attribution research | CLI/research oriented; not an interactive everyday debugger |
| Plain logs | Cheap and universal | Show the crash, not the causal chain |

**The missing product:** a simple, framework-agnostic debugger that works on the developer's own agent, in real time, with breakpoints, evidence-backed root cause and safe replay.

---

## 3. Proposed solution — AgentCrash

### 3.1 One-line description

> **AgentCrash is GDB + a flight recorder + a recovery system for AI agents.**

Tagline: **Debug AI agents like you debug software.**

### 3.2 Three pillars

| Pillar | Question | Features |
|---|---|---|
| 🔍 **Understand** | What happened? | Full trace recording, live timeline, step inspector, watch variables |
| 🧠 **Diagnose** | Why did it happen? | Deterministic contracts, root cause, evidence chain, causal graph |
| 🔁 **Recover** | Can we safely fix it? | Breakpoints, live data patching, checkpoint replay, idempotency gate |

### 3.3 Key features

1. **Trace every tool call** — tool name, input, output, status, latency, cost and timestamp, persisted before the next step.
2. **Execution timeline** — step-by-step view of the whole run, clickable for detail.
3. **Step inspector** — exact input, output, error, duration, side-effect flag and checkpoint.
4. **Deterministic contract engine (C1–C5)** — value lineage, no-progress loops, runaway budget, side-effect discipline and stale data.
5. **Root cause with evidence** — the earliest verifiable failing step, with supporting values and confidence; evidence is kept separate from interpretation.
6. **Causal lineage graph** — shows how a corrupted value propagated from origin to visible failure.
7. **Remote breakpoints** — pause an external agent before a chosen tool or step, inspect its input, edit it, then continue or step over.
8. **Live data manipulation** — change a value at a breakpoint without editing code.
9. **Safe replay** — re-run from a safe checkpoint; side effects such as email and payment pause for approval and reuse an idempotency key.
10. **Loop detection and kill switch** — detect repeated identical tool calls and stop runaway agents at the last safe checkpoint.
11. **Universal integration** — Python SDK or three HTTP calls; Rust, Go, Java, JavaScript and any framework work.
12. **Honest cost metrics** — per-step cost marked `measured` from provider usage or `estimated`, never mixed.

### 3.4 How integration works

```python
from agentcrash import AgentCrash, instrument

ac = AgentCrash()                          # connect to localhost:8000
run_id = ac.start("MyAgent", "task")       # start one run

tools = instrument(my_tools_file, client=ac, pause=True)
# every public tool in that file is now traced + breakpoint-able
```

For non-Python agents:

```
POST /api/ingest/start   → run_id
POST /api/ingest/event   → step_id, tool, input, output
POST /api/ingest/finish  → automatic analysis
POST /api/debug/pause    → breakpoint before a tool
```

No agent rewrite. No framework lock-in. No API key. No cloud dependency.

### 3.5 Architecture

```
YOUR AGENT (any language / framework)
        │
        ▼
SDK (@traced, instrument)  or  HTTP ingest
        │
        ▼
Event recorder ──► SQLite trace store
        │
        ▼
Analyzer (contracts C1–C5) ──► Findings + causal graph
        │
        ▼
FastAPI ──► React dashboard
        │
        ▼
Recovery engine (checkpoint replay + idempotency gate)
```

One event per action:

```json
{
  "run_id": "run_4701",
  "step_id": 5,
  "tool": "format_confirmation",
  "input":  {"amount": 5000, "currency": "INR"},
  "output": {"currency": "USD", "body": "Your payment of $5,000 has been processed."},
  "status": "success",
  "duration_ms": 120,
  "side_effect": false
}
```

### 3.6 Trust and honesty

- The trace is **fact**; the diagnosis is a **hypothesis supported by evidence**.
- Confidence comes from deterministic rule strength, not an LLM guess.
- If no contract fires, AgentCrash says so and points at the failing step.
- Replay is safe-prefix only; destructive actions are never replayed blindly.
- The MVP is local-first; production hardening (accounts, audit logs, distributed storage) is a documented roadmap item.

---

## 4. Validation and demo

We built two real multi-file order-fulfilment agents in `demo_agents/`:

```
core/planner.py
core/tools/catalog.py     → find_order, check_inventory
core/tools/billing.py     → calculate_total, charge_card
core/tools/messaging.py   → format_confirmation, send_email
buggy_agent/main.py       → BUG = True
clean_agent/main.py       → BUG = False
```

### 4.1 Broken agent

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

AgentCrash result:

```
Cause: In-step context transformation: currency INR → USD
Origin: step 5 (format_confirmation)
Visible failure: step 6 (charge_card)
Confidence: 94%
```

Evidence chain:

- step 5 received `currency: "INR"`
- step 5 emitted `currency: "USD"`
- generated text contained `$`

### 4.2 Live debugging

With a breakpoint on `format_confirmation`, the agent paused. We changed `buggy` from `true` to `false` in the browser and clicked Continue. The workflow then completed:

```
🔧 format_confirmation
🔧 charge_card
🔧 send_email
✅ Agent finished successfully.
```

No agent code was changed.

### 4.3 Clean agent

The identical agent without injected bug completed all steps with **zero findings**, proving the system does not invent problems.

### 4.4 Verification

- 6 automated pytest tests pass
- End-to-end smoke test: 10/10 checks pass
- CI runs on every push and is green
- Docker build succeeds and serves the dashboard
- npm dashboard build succeeds

---

## 5. Impact

### For developers

- Debug in minutes instead of reading hundreds of log lines
- Reproduce non-deterministic failures with exact recorded inputs
- Pause a live agent, inspect values and try fixes without editing code
- Trust the diagnosis because evidence is shown separately

### For companies building agents

- Reduce production incidents and wasted API spend from loops
- Prevent duplicate payments, emails and destructive actions
- Keep debugging data local and private
- Onboard any agent regardless of framework or language

### For the ecosystem

- Open source (MIT) and free to run locally
- Framework-agnostic integration protocol
- Clear contribution paths: new contracts, adapters and recovery strategies

---

## 6. Feasibility and roadmap

**Built today:** tracing, timeline, step inspector, contracts, root cause, evidence, causal graph, remote breakpoints, step-over, live data patching, replay, idempotency approval, loop detection, kill switch, SDK, HTTP ingest, CLI, CI, Docker.

**Next:** multi-user accounts, hosted persistence, audit logs, sampling, framework adapters (LangGraph, CrewAI, OTLP), one-click cloud deployment.

The repository is public: **https://github.com/srikishore5727/agentcrash**

---

## 7. Conclusion

AI agents are becoming autonomous software workers, but the tooling to debug them is still in its infancy. Existing observability tools show what happened; they do not let developers stop an agent, change its data, prove the root cause and safely recover.

AgentCrash fills this gap with a simple, local, open-source, framework-agnostic debugger. It solves a real production problem for the companies and developers building the next generation of autonomous systems.

**If an agent performs 50 actions and fails on action 50, would you rather read 500 lines of logs, or click the exact action that caused the failure?**

That is AgentCrash.

---

## References

1. Measuring Agents in Production — https://arxiv.org/html/2512.04123v1
2. AgentDebugX: EMNLP 2026 Demo — https://aclanthology.org/2026.emnlp-demos.52
3. Microsoft AgentRx — https://www.microsoft.com/en-us/research/blog/systematic-debugging-for-ai-agents-introducing-the-agentrx-framework/
4. Silent Failures in Production LLM Agent Runtime — https://arxiv.org/html/2606.14589
5. The Observability Gap in AI Agents, Partnership on AI — https://partnershiponai.org/wp-content/uploads/2026/10/PAI_obervability-gap-in-ai-agents.pdf
6. Best AI Observability Tools for Agents 2026, Arize — https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026
