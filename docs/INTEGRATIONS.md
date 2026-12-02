# Integrating your agent with AgentCrash

There are three paths, from least to most code. All are local and free.

---

## Path 1 — In-process Python SDK (best for Python agents)

```bash
pip install -e ./sdk
```

```python
from agentcrash import RunRecorder, traced

@traced
def search_customer(customer_id):
    return {"customer_id": customer_id, "tier": "gold"}

@traced(side_effect=True, checkpoint=False)
def send_email(to, body):
    return {"status": "SENT"}

with RunRecorder("MyAgent", "Process refund") as rec:
    customer = search_customer("1827")   # recorded automatically
    rec.step("reason", {"goal": "refund"}, {"plan": ["verify", "refund"]},
             event_type="reasoning")
    send_email("a@example.com", "approved")
    rec.finish("success")
```

`@traced` binds arguments to parameter names and flattens dict results, so value lineage works without extra configuration. Use `side_effect=True` for external actions and `checkpoint=True` for steps you want to replay from.

Runs are written straight to the local SQLite store. If the dashboard server is running, refresh it to see them.

---

## Path 2 — Remote Python client (any framework, any process)

```python
from agentcrash import AgentCrash

ac = AgentCrash()                       # or AgentCrash(url="http://host:8000")
run_id = ac.start("LangGraphAgent", "handle refund")

@ac.traced
def tool_a(x):
    return {"value": x * 2}

try:
    result = tool_a(21)
    ac.event("final_answer", {"result": result}, {"text": "done"})
    ac.finish("success")
except Exception as exc:
    ac.finish("failed", error=str(exc))

print(ac.analysis()["root_cause"])
```

`@ac.traced` records into the running server over HTTP. It works with LangGraph, CrewAI, OpenAI Agents SDK, plain loops, or a FastAPI worker in a different container. No framework coupling.

Context-manager form:

```python
with AgentCrash(agent_name="MyAgent") as ac:
    @ac.traced
    def work(x): ...
    work(1)
# finishes automatically with success/failure
```

---

## Path 3 — Any language, no SDK

Three HTTP endpoints. That's the whole protocol.

### Start a run

```
POST /api/ingest/start
{
  "agent_name": "MyAgent",
  "task": "do the thing",
  "scenario": "production"
}
→ {"run_id": "run_4721", "status": "running"}
```

### Record an event (repeat per step)

```
POST /api/ingest/event
{
  "run_id": "run_4721",
  "step_id": 7,
  "tool": "generate_email",
  "input": {"amount": 5000, "currency": "USD"},
  "output": {"body": "Your refund of $5,000 has been processed."},
  "status": "success",
  "duration_ms": 140,
  "error": null,
  "side_effect": false,
  "checkpoint": false,
  "event_type": "tool_call"
}
```

Only `run_id`, `step_id` and `tool` are required. Everything else defaults sensibly. Use `event_type: "reasoning"` for planning steps and `"transform"` for intentional value conversions (the analyzer will not flag those).

### Finish and analyse

```
POST /api/ingest/finish
{"run_id": "run_4721", "status": "failed", "error": "INVALID_CURRENCY"}
```

Analysis runs automatically. Open the dashboard and the run is there with its timeline, findings and causal graph.

### Or send everything at once

```
POST /api/ingest/run
{
  "run": {"agent_name": "MyAgent", "status": "failed", "error": "..."},
  "events": [ {"step_id": 1, "tool": "...", "input": {}, "output": {}}, ... ]
}
```

Great for importing a trace from a log file or a CI run.

---

## Event schema (the contract)

| Field | Type | Required | Notes |
|---|---|---|---|
| `run_id` | string | yes | Created by `/ingest/start` |
| `step_id` | int | yes | 1-based, monotonically increasing |
| `tool` | string | yes | Tool/function/agent name |
| `input` | object | no | Arguments; flat keys make lineage work best |
| `output` | object | no | Returned dict or `{"result": ...}` |
| `status` | string | no | `success` / `failed` / `warning` |
| `error` | string | no | Error message for failed steps |
| `duration_ms` | int | no | Latency |
| `cost_usd` | float | no | Estimated cost of this step |
| `side_effect` | bool | no | External action (email, payment, write) |
| `checkpoint` | bool | no | Safe point to replay from |
| `event_type` | string | no | `tool_call`, `reasoning`, `transform`, `correction` |
| `parent_step` | int | no | Parent step for nested spans |
| `timestamp` | string | no | ISO-8601; defaults to now |
| `note` | string | no | Free-form annotation |

---

## Accurate cost tracking (measured vs estimated)

Every event has two fields:

| Field | Meaning |
|---|---|
| `cost_usd` | Cost of this one step in USD |
| `cost_source` | `measured` (from the provider) or `estimated` (heuristic/demo) |

The dashboard shows **measured** and **estimated** separately, so nobody mistakes a demo number for a real bill.

### Best: pass the cost your provider already gives you

```python
from agentcrash import AgentCrash

ac = AgentCrash()
ac.start("MyAgent", "task")

response = openai.chat.completions.create(...)

usage = response.usage
from agentcrash import price_usage
cost = price_usage(
    "gpt-4o-mini",
    prompt_tokens=usage.prompt_tokens,
    completion_tokens=usage.completion_tokens,
)

ac.event(
    "llm_call",
    {"model": "gpt-4o-mini"},
    {"answer": response.choices[0].message.content},
    cost_usd=cost,
    cost_source="measured",
)
ac.finish("success")
```

If your provider already reports a cost, pass that number directly — do not re-estimate it.

### Local SDK

```python
from agentcrash import RunRecorder, traced, price_usage

with RunRecorder("MyAgent", "task") as rec:
    rec.step(
        "llm_call",
        {"model": "gpt-4o-mini"},
        {"answer": "..."},
        cost_usd=price_usage("gpt-4o-mini", 800, 200),
        cost_source="measured",
    )
    rec.finish("success")
```

Or decorate a function with a fixed estimate:

```python
@traced(cost_usd=0.002, cost_source="estimated")
def my_tool(x): ...
```

### Pricing helper

`price_usage(model, prompt_tokens, completion_tokens, prices=None)` returns USD using built-in approximate defaults. For accuracy, pass your provider's current prices:

```python
prices = {"gpt-4o-mini": {"input": 0.15, "output": 0.60}}
price_usage("gpt-4o-mini", 800, 200, prices=prices)
```

Unknown models return `0.0` rather than inventing a number.

### Via HTTP ingest

```json
{
  "run_id": "run_1",
  "step_id": 1,
  "tool": "llm_call",
  "input": {},
  "output": {},
  "cost_usd": 0.00023,
  "cost_source": "measured"
}
```

---

## What the analyzer does with your trace

| Rule | Detects |
|---|---|
| C1 · Value lineage integrity | A field changed between a producer and consumer, or inside a step, with no transform step |
| C2 · No-progress loop | Same tool + same input repeated 4+ times |
| C3 · Runaway budget | 30+ tool calls or $0.75+ estimated cost |
| C4 · Side-effect discipline | Replay never re-fires a destructive action without approval |
| Fallback | Unexplained failure: points at the failing step and asks for a domain contract |

Field aliases (`currency_code` → `currency`, `total` → `amount`, etc.) are normalised before comparison. Add your own in `backend/app/analyzer.py`.

**Evidence and interpretation are separate.** Findings include the exact steps and values that triggered them. Confidence comes from deterministic rule strength, not an LLM.

---

## Bring your own framework adapter

An adapter only needs to convert a framework's trace into the event schema above and POST it. See `CONTRIBUTING.md` for the extension points and `examples/external_agent.js` for a minimal implementation. Priority adapters: LangGraph, CrewAI, OpenAI Agents SDK, OpenTelemetry OTLP, raw ReAct JSONL.
