# Connect this agent — ONE command, zero code changes

Your `agent.py` is **not edited**. You do not write a wrapper file.

---

## 1. Start AgentCrash once

```bat
C:\Users\sriki\agentcrash\start.bat
```

Browser: `http://localhost:8000`

---

## 2. Run your agent with AgentCrash

**Double-click this file:**

```
C:\Users\sriki\agentcrash\demo_agents\blog_update\RUN_WITH_AGENTCRASH.bat
```

Or type one command:

```bash
cd C:\Users\sriki\agentcrash
set PYTHONPATH=sdk
python -m agentcrash.cli run "C:\Users\sriki\agentcrash\demo_agents\blog_update" BlogUpdateAgent
```

If you installed the SDK (`pip install -e C:\Users\sriki\agentcrash\sdk`), the command is simply:

```bash
agentcrash run C:\Users\sriki\agentcrash\demo_agents\blog_update BlogUpdateAgent
```

That is the **entire integration**. No code to write.

---

## 3. What that one command does

```
agentcrash run <folder>
        │
        ├── opens one AgentCrash run
        ├── finds your agent.py in that folder
        ├── wraps its tool functions automatically
        ├── runs your original agent.main()
        └── closes the run + analyses it
```

It skips `main` and tiny helpers automatically. Side effects are detected from tool names (`send`, `write`, `pay`, etc.).

---

## 4. Dashboard

Open `http://localhost:8000` → **Runs** → `BlogUpdateAgent` → **Timeline**:

```
1-6   fetch_feed ✓
7     fetch_feed ✗   (Uber HTTP 406 — real failure your try/except hid)
8     choose_article ✓
9     make_reading_brief ✓
10    build_html ✓
```

Click any step to see input, output, error, time and cost.

---

## 5. Breakpoints

1. **Remote debugger** → Tool name: `choose_article` → **Set breakpoints**
2. Run the `.bat` again
3. Agent pauses → edit JSON if you want → **Continue** or **Step over**

---

## 6. Autopsy / causal graph / replay

- **Autopsy** — cause + evidence when something fails
- **Causal graph** — how values moved through the workflow
- **Replay from step N** — new `[replay]` run; approve before side effects

---

## 7. Judge line

> "I did not change my agent or write a wrapper. One command — `agentcrash run <folder>` — connected it. Now I can see every tool call, including a feed failure my try/except hid, pause it live, change data, and replay safely."

---

## 8. Any other agent

Same one command with any folder:

```bash
agentcrash run C:\path\to\your\agent_folder MyAgentName
```

No framework knowledge required. Python agents work directly. Other languages use three HTTP calls (`/api/ingest/start`, `/api/ingest/event`, `/api/ingest/finish`).
