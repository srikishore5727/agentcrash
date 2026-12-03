# Your simple LLM agent + AgentCrash

This is the agent you described — Python + OpenAI tool calling + no framework — with AgentCrash wrapped around it.

## Run it (free, no API key)

Terminal 1:

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Terminal 2:

```bash
cd C:\Users\sriki\agentcrash\examples\simple_llm_agent
python agent.py
```

Because no `OPENAI_API_KEY` is set, a local mock LLM runs the same tool loop. Type:

```
read notes.txt
```

The agent calls `read_file`, gets the result, and answers. Open `http://localhost:8000` → **Runs** → your run appears automatically.

With a real key: copy `.env.example` to `.env`, add your key, and the same code calls `gpt-4o-mini`.

Create `notes.txt` in this folder first.

---

## What AgentCrash added (only 3 changes)

| Change | Why |
|---|---|
| `ac = AgentCrash(...)` + `ac.start()` / `ac.finish()` | One run per conversation |
| `ac.traced(fn, tool=name, pause=True)` | Records every tool call, and makes it breakpoint-able |
| `ac.event("llm_call", ..., cost_usd=..., cost_source="measured")` | Records the model decision + real token cost |

Your system prompt, tool schemas, loop and functions are otherwise unchanged.

---

## Use the debugging features

### 1. Trace
Open your run → **Timeline**. You will see:

```
llm_call → read_file → llm_call
```

Click a step to see its exact input/output and cost.

### 2. Breakpoint + live patch
1. Sidebar → **Remote debugger**
2. Tool name: `read_file` → **Set breakpoints**
3. In the agent terminal, type `read notes.txt`
4. The agent pauses. The browser shows `Paused before step N — read_file()`
5. Edit the JSON: change `notes.txt` to `other.txt`
6. Click **Continue**

The agent reads the other file. No code change.

### 3. Root cause / evidence
If a tool or model call fails, open **Autopsy**. The earliest verifiable failing step is shown with evidence, not a guess. **Causal graph** shows how the value moved.

### 4. Replay
**Replay from step N** re-runs from a safe checkpoint. Side effects pause for approval before they happen.

---

## Verified live (no API key needed)

With a breakpoint on `read_file`, the agent paused. We patched the input from `notes.txt` to `other.txt` in the browser and clicked Continue:

```
🔧 Tool selected: read_file
📦 Arguments: {'filename': 'notes.txt'}
📤 Tool result: This is the PATCHED file. The developer changed the input at a breakpoint.
```

The agent then answered using the patched file. **No code change.**

---

## Judge line

> "This is the agent from the tutorial — plain OpenAI tool calling, no framework. We added three things: a start, a traced wrapper around each tool, and one event per model call. Now we can pause it live, change its data, see the exact cause of a failure, and replay the fix."
