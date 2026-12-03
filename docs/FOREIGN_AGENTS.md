# Connecting ANY Foreign Agent (Rust, Go, Java, C#, any framework)

**You do not need an SDK. You do not need to understand the agent's brain.**
AgentCrash only needs to see three things:

```
tool name   +   input   +   output
```

If your agent can make an HTTP request, it can use AgentCrash.

---

## The whole protocol (3 calls)

### 1. Start a run

```
POST http://localhost:8000/api/ingest/start
Content-Type: application/json

{
  "agent_name": "RustAgent",
  "task": "Refund order 9281 and email the customer"
}

→ { "run_id": "run_4722" }
```

### 2. Record one event per tool call (repeat)

```
POST http://localhost:8000/api/ingest/event
Content-Type: application/json

{
  "run_id": "run_4722",
  "step_id": 2,
  "tool": "generate_email",
  "input":  { "amount": 5000, "currency": "INR" },
  "output": { "currency": "USD", "body": "Your refund of $5,000 has been processed." },
  "status": "success",
  "duration_ms": 90,
  "cost_usd": 0.001,
  "cost_source": "measured",
  "side_effect": false,
  "checkpoint": false,
  "event_type": "tool_call"
}
```

Only `run_id`, `step_id` and `tool` are required. Everything else is optional.

### 3. Finish — analysis runs automatically

```
POST http://localhost:8000/api/ingest/finish
{
  "run_id": "run_4722",
  "status": "failed",
  "error": "INVALID_CURRENCY: expected INR, got USD"
}
```

Open `http://localhost:8000` → the run is there with timeline, evidence and root cause.

**Bulk option:** send the whole trace at once with `POST /api/ingest/run`:
```
{
  "run": {"agent_name": "MyAgent", "status": "failed"},
  "events": [ {"step_id":1, "tool":"...", "input":{}, "output":{}}, ... ]
}
```

---

## Mapping any agent to events

| What the agent does | What you send |
|---|---|
| Calls a tool | `event_type: "tool_call"` with input/output |
| Calls an LLM | `tool: "llm_call"`, plus `cost_usd` from token usage |
| Decides next step | `event_type: "reasoning"` with the decision in output |
| Reads stale cache | include `age_days` in the output — C5 detects it |
| Sends email / charges card | `side_effect: true` |
| Safe point | `checkpoint: true` |
| Intentional conversion | `event_type: "transform"` (stops false alarms) |

---

## Real Rust example (in the repo)

```
C:\Users\sriki\agentcrash\examples\rust_agent\
  Cargo.toml
  src/main.rs
```

It uses only `ureq` and `serde_json`, makes the 3 calls above, and injects the same INR→USD bug. Run it:

```bash
cd examples/rust_agent
cargo run
```

Then open the dashboard. The Rust agent's failure is diagnosed exactly like the Python ones.

*(No Rust compiler on the demo machine? No problem — show the code and the curl example, and run the curl version live. The protocol is identical.)*

### Rust code excerpt

```rust
let started = post("/ingest/start", json!({
    "agent_name": "RustAgent",
    "task": "Refund order 9281 and email the customer"
}));
let run_id = started["run_id"].as_str().unwrap().to_string();

post("/ingest/event", json!({
    "run_id": run_id,
    "step_id": 2,
    "tool": "generate_email",
    "input":  {"amount": 5000, "currency": "INR"},
    "output": {"currency": "USD", "body": "Your refund of $5,000 has been processed."},
    "status": "success",
    "duration_ms": 90
}));

post("/ingest/finish", json!({"run_id": run_id, "status": "failed"}));
```

---

## Any other language (same 3 calls)

### JavaScript

```js
await fetch("http://localhost:8000/api/ingest/event", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    run_id, step_id: 1, tool: "search",
    input: { q: "refund" }, output: { results: 8 }
  })
});
```

### curl / shell

```bash
curl -s -X POST localhost:8000/api/ingest/event \
  -H 'Content-Type: application/json' \
  -d '{"run_id":"run_4722","step_id":1,"tool":"search","input":{},"output":{}}'
```

### Python without our SDK

```python
import urllib.request, json

def post(path, body):
    req = urllib.request.Request(
        "http://localhost:8000/api" + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return json.loads(urllib.request.urlopen(req).read())
```

---

## Live demo with a judge's foreign agent (90 seconds)

1. Ask: *"Which language and framework is your agent built in?"*
2. Say: *"It doesn't matter. AgentCrash speaks HTTP."*
3. Show the 3-call protocol on screen.
4. Run the curl/Rust/JS example against their agent's tool boundary.
5. Open the dashboard → their run appears.
6. Click **Autopsy** → show root cause + evidence.
7. Say:

> "We never looked inside your agent. We only watched what it called, what it received, and what it sent back — exactly like a black-box flight recorder."

### If the judge's agent cannot be modified

Be honest:

> "If you can't touch the code, export its existing logs into our event schema and use `POST /api/ingest/run`. That imports a whole trace in one call. For live breakpoints and data patching, the agent needs to call our three endpoints — that is a small wrapper around the tool layer, not a rewrite."

---

## Proof this works right now

A foreign-style trace sent over plain HTTP produced:

```
Run: run_4722
root_step = 2
summary = In-step context transformation: currency INR → USD
confidence = 0.94
finding = lineage_violation
```

Same diagnosis as the Python agents. Different language, identical result.

---

## Judge Q&A

| Question | Answer |
|---|---|
| Does this work with Rust/Go/Java? | Yes — any language that can POST JSON. |
| Do we need to rewrite our agent? | No — wrap the tool calls or import logs. |
| Do you support LangGraph/CrewAI? | Yes via the Python client, or the same HTTP protocol. |
| How do you know our framework's internals? | We don't; we only observe inputs and outputs. |
| Can we use our own LLM and cost? | Yes — send `cost_usd` and `cost_source: "measured"`. |
| Is there an SDK for Rust? | Not needed; the HTTP protocol is the SDK. One is easy to add later. |

---

**One line to remember:**

> "If your agent can make an HTTP request, it can be debugged by AgentCrash."
