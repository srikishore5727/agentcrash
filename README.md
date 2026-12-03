# AgentCrash

[![CI](https://github.com/srikishore5727/agentcrash/actions/workflows/ci.yml/badge.svg)](https://github.com/srikishore5727/agentcrash/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

**Debug AI agents like you debug software.**

AgentCrash is an open-source, local-first debugger, flight recorder and recovery engine for autonomous AI agents. Run an agent (or bring your own), record every tool call and decision, find the step that actually caused a failure, see how a bad value propagated, and safely replay from a checkpoint — with idempotency gates on side effects.

**Positioning: AI agent debugging & recovery — not another observability dashboard.**

> **The product in one line:** connect your existing agent, then debug it like GDB — breakpoints, inspect, patch data live, root cause with evidence, and safe replay. For your own multi-file agent, follow [Connect MY agent](docs/CONNECT_MY_AGENT.md). For demo day, use the [5-8 Minute Showcase](docs/SHOWCASE_5_8_MIN.md).
>
> **Want it as one PDF?** `AgentCrash_Handbook.pdf` (87 pages) contains everything. For demo day only, use `AgentCrash_LIVE_DEMO.pdf` (17 pages) — a scene-by-scene walkthrough with real screenshots. See [Handbook PDF](#handbook-pdf) to regenerate both.

![AgentCrash autopsy](docs/screenshots/agentcrash-autopsy.png)

---

## Why this exists

An agent can take twenty autonomous actions before failing. Production logs usually show only the final error (`INVALID_CURRENCY`), while the real cause happened several steps earlier (`refund API returned INR, but the agent wrote USD into the email`).

Tracing tools show *what* happened. AgentCrash answers:

1. **Understand** — what happened, step by step, live?
2. **Diagnose** — which earlier step caused it, and what is the evidence?
3. **Recover** — can we safely replay from a checkpoint?

Root cause is **verified, not guessed**. A deterministic contract engine checks value lineage between and inside steps. Evidence (calls, inputs, outputs, errors, timestamps) is kept strictly separate from interpretation (diagnosis + confidence). No AI API key is required.

---

## Quick start ($0, offline)

Requirements: Python 3.10+ with `fastapi` and `uvicorn`. The React dashboard is prebuilt in `frontend/dist`.

```bash
# Windows
start.bat

# macOS / Linux
python backend/run.py
```

Open **http://localhost:8000** → **Agent lab** → **Run live agent**.

No account, no API keys, no cloud, no database server. SQLite is created automatically at `backend/data/agentcrash.db`.

To rebuild the dashboard after UI changes:

```bash
cd frontend && npm install && npm run build
```

---

## The live demo (3 minutes)

This is a **real agent**, not a canned trace. Tools are Python functions decorated with the AgentCrash SDK and executed in a background thread while the dashboard polls the trace.

| Step | Action | What judges see |
|---|---|---|
| 1 | **Agent lab → Run live agent** | Real tool calls appear one by one |
| 2 | Watch `generate_email` | It receives INR, emits USD; `send_email` fails |
| 3 | Diagnosis card | In-step transformation at step 7, visible failure step 8, 94% evidence confidence |
| 4 | **Open full autopsy** | Evidence chain: received INR → emitted USD → `$` in generated text |
| 5 | **Causal graph** | Red dashed lineage arc from origin to failure |
| 6 | **Replay from step 7** | Safe prefix replayed offline; pauses at idempotency gate |
| 7 | **Approve & resume** | USD→INR, `$5,000`→`₹5,000`, FAILED→SUCCESS |
| 8 | **Live monitor → Start loop demo → Stop agent** | Loop detected, HIGH risk, terminated at last safe checkpoint |

Full narration and judge Q&A: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

---

## Use it with your own agent

Three integration paths, all local and free:

| Path | Best for | Docs |
|---|---|---|
| In-process SDK (`RunRecorder`, `@traced`) | Python agents | [`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md#path-1--in-process-python-sdk-best-for-python-agents) |
| Remote client (`AgentCrash`) | LangGraph, CrewAI, any Python process | [`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md#path-2--remote-python-client-any-framework-any-process) |
| Plain HTTP ingest | Any language / framework | [`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md#path-3--any-language-no-sdk) |
| Real Rust agent example | Rust / non-Python agents | [`docs/FOREIGN_AGENTS.md`](docs/FOREIGN_AGENTS.md) |
| Agents written in VS Code | Credibility demo with your own code | [`docs/VSCODE_DEMO.md`](docs/VSCODE_DEMO.md) |
| Multi-file startup agent | Generic `instrument()` — wrap a whole file in one line | [`examples/startup_agent/`](examples/startup_agent/) |
| Your blog agent connected | Real user agent, no code changes | [`demo_agents/blog_update/CONNECT_GUIDE.md`](demo_agents/blog_update/CONNECT_GUIDE.md) |

Tiny example:

```python
from agentcrash import AgentCrash

ac = AgentCrash()                       # http://localhost:8000
run_id = ac.start("MyAgent", "handle a refund")

@ac.traced
def my_tool(x):
    return {"value": x * 2}

my_tool(21)
ac.finish("success")
print(ac.analysis()["root_cause"])
```

Runnable examples:

```bash
python examples/simple_agent.py --bug     # injects the fault
python examples/simple_agent.py --clean   # clean run
node examples/external_agent.js           # no SDK, plain HTTP
```

CLI:

```bash
python -m agentcrash.cli status
python -m agentcrash.cli runs
python -m agentcrash.cli analyze run_4721
```

---

## What makes this fresh

| Differentiator | Implementation |
|---|---|
| **GDB-style debugger** | Breakpoints on step/tool, step-over, watch variables and live input patching while the agent is paused |
| **Real-time instrumented agent** | Agent Lab executes actual SDK-decorated tools with injectable faults; the trace streams live |
| **Silent-failure detection** | Contract C1 compares produced vs consumed values *and* values entering/leaving a step |
| **Evidence over guessing** | Deterministic rules produce findings with exact step-level evidence; no mandatory LLM |
| **Causal lineage graph** | First-divergence path highlighted from origin to visible failure |
| **Safe replay** | Read-only steps replay offline; side effects pause for approval and reuse idempotency keys |
| **Runtime intervention** | Loop detector, runaway budget rule, kill switch with last safe checkpoint |
| **Framework-agnostic** | In-process SDK, remote Python client, or 3-endpoint HTTP protocol |
| **Honest cost metrics** | Per-step `cost_usd` + `cost_source`: measured from provider usage or clearly labelled estimated |
| **Truly $0** | SQLite + static dashboard, works offline, MIT licensed |

Honest boundaries: replay is deterministic for the recorded path, not time travel for arbitrary changes. Recovery depends on replay-safety; destructive operations stay behind an approval gate. Root cause is a hypothesis with evidence and confidence — not an oracle.

---

## Architecture

```
YOUR AGENT / AGENT LAB
     |
     v
SDK (@traced, RunRecorder) or HTTP ingest ---> Event Recorder ---> SQLite trace store
     |                                              |
     v                                              v
Contracts C1-C5 + fallback ---> Findings + causal graph ---> FastAPI ---> React dashboard
     |
     v
Recovery engine (checkpoint replay + idempotency gate)
```

One event per action:

```json
{
  "run_id": "run_4721",
  "step_id": 7,
  "parent_step": 6,
  "tool": "generate_email",
  "input":  {"amount": 5000, "currency": "INR"},
  "output": {"currency": "USD", "body": "Your refund of $5,000 has been processed."},
  "status": "success",
  "duration_ms": 140,
  "side_effect": false,
  "checkpoint": false
}
```

Completed steps are persisted before the agent advances, so a hard crash still leaves the latest checkpoint available for replay.

---

## Repository layout

```
backend/app/
  sdk.py            @traced, RunRecorder (local SDK)
  client.py         -> sdk/agentcrash/client.py (remote HTTP client)
  agent_runtime.py  real live agent with injectable fault
  ingest.py         language-agnostic HTTP ingest
  analyzer.py       contracts, root cause, causal graph
  recovery.py       checkpoint replay + idempotency gate
  scenarios.py      seed data + loop/kill-switch demo
  db.py / main.py   SQLite store / FastAPI + static dashboard
frontend/src/
  App.jsx                    shell + navigation
  components/AgentLab.jsx    live agent lab + integration snippets
  components/Overview.jsx
  components/RunDetail.jsx   timeline / inspector / autopsy / replay
  components/CausalGraph.jsx
  components/LiveMonitor.jsx
sdk/agentcrash/       pip-installable SDK + CLI
examples/             runnable agents (Python, JS)
docs/                 LIVE_DEMO_SCRIPT + MASTER_GUIDE + BUILDERS_PLAYBOOK + integrations + screenshots
scripts/              seed script + smoke test
```

---

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/overview` | Stats, recent runs, contracts |
| GET | `/api/runs` | List runs |
| GET | `/api/runs/{id}/events` | Recorded timeline |
| GET | `/api/runs/{id}/analysis` | Findings, causal graph, root cause |
| POST | `/api/demo/failure` | Run the classic failure scenario |
| POST | `/api/runs/{id}/replay` | Replay from checkpoint |
| POST | `/api/runs/{id}/approve` | Approve gated side effect |
| POST | `/api/lab/start` / `/api/lab/stop` / GET `/api/lab/status` | Live agent lab (3 agents) |
| GET | `/api/scenarios` | List built-in sample agents |
| GET/POST | `/api/debug/breakpoints` | Inspect / set breakpoints |
| POST | `/api/debug/resume` | Continue from a breakpoint with patched input |
| POST | `/api/ingest/start` | Start a run from any language |
| POST | `/api/ingest/event` | Record one event |
| POST | `/api/ingest/finish` | Finish + auto-analyse |
| POST | `/api/ingest/run` | Bulk import a whole trace |
| POST | `/api/demo/loop/start` / `/stop` | Loop + kill switch demo |

Interactive docs: http://localhost:8000/docs

---

## Verification

```bash
python scripts/smoke_test.py
```

Checks health, dashboard stats, root cause at step 7, evidence confidence, causal highlight, replay gating, approval and a clean post-replay analysis. CI runs this plus the frontend build on every push (`.github/workflows/ci.yml`).

---

## Deployment

Local demo works as-is. To let other people use it:

```bash
docker build -t agentcrash .
docker run -p 8000:8000 \
  -e AGENTCRASH_API_KEY="a-long-random-secret" \
  -e AGENTCRASH_ALLOWED_ORIGINS="https://yourdomain.com" \
  -v agentcrash_data:/app/backend/data \
  agentcrash
```

Optional API-key auth, CORS restriction and secret redaction are built in (local demo unchanged when unset). Full deployment checklist: [`deploy/README.md`](deploy/README.md).

---

## Open source

MIT licensed — see [`LICENSE`](LICENSE). Contribution seams are documented in [`CONTRIBUTING.md`](CONTRIBUTING.md):

1. New contract rules (detection)
2. New demo scenarios
3. Framework adapters
4. Recovery and replay strategies

Priority adapters: LangGraph, CrewAI, OpenAI Agents SDK, OTLP, raw ReAct JSONL.

---

## Handbook PDF

`AgentCrash_Handbook.pdf` is generated from the Markdown documentation. To rebuild it after edits:

```bash
python scripts/build_handbook.py
python -m http.server 8010 --bind 127.0.0.1 --directory docs
```

In another terminal:

```bash
playwright-cli open http://127.0.0.1:8010/handbook.html
playwright-cli pdf --filename=AgentCrash_Handbook.pdf
```

For the standalone demo PDF:

```bash
python scripts/build_demo_pdf.py
# then open http://127.0.0.1:8010/live_demo.html and:
playwright-cli pdf --filename=AgentCrash_LIVE_DEMO.pdf
```

For the 5-8 minute showcase PDF:

```bash
python scripts/build_showcase_pdf.py
# open http://127.0.0.1:8010/showcase.html, then:
playwright-cli pdf --filename=AgentCrash_SHOWCASE.pdf
```

The intermediate styled HTML files are `docs/handbook.html`, `docs/live_demo.html` and `docs/showcase.html`.

---

## Taglines

- AgentCrash — debug AI agents like you debug software.
- When an agent crashes, don't guess. Debug it.
- Run it. Break it. Debug it.
