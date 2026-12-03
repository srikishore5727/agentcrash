# Connect THIS agent to AgentCrash

Your `agent.py` is **not changed**. A separate file does the connection:

```
blog_update/
├── agent.py                  ← your code, untouched
├── run_with_agentcrash.py    ← the connector
└── CONNECT_GUIDE.md          ← this file
```

---

## 1. Start AgentCrash

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Browser: `http://localhost:8000`

---

## 2. Run your agent through AgentCrash

```bash
cd C:\Users\sriki\agentcrash\demo_agents\blog_update
python run_with_agentcrash.py
```

Output starts with:

```
AgentCrash run: run_XXXX  →  http://localhost:8000
```

Your agent then runs exactly as before. It fetches RSS feeds, picks an article, builds the HTML and opens the page.

---

## 3. What the dashboard shows

Open **Runs** → `BlogUpdateAgent` → **Timeline**:

```
1-6  fetch_feed        ✓  (each engineering blog)
7    fetch_feed        ✗  (Uber returned HTTP 406 — real failure)
8    choose_article    ✓
9    make_reading_brief ✓
10   build_html        ✓
11   write_html        ✓
```

Even though your agent's `try/except` handled the failed feed and finished successfully, AgentCrash still recorded that one feed failed. That is the point: **nothing is hidden**.

---

## 4. Add a breakpoint

1. Sidebar → **Remote debugger**
2. Tool name: `choose_article` → **Set breakpoints**
3. Run `python run_with_agentcrash.py` again
4. The agent pauses before choosing the article
5. The browser shows the exact input (the full list of articles)
6. Click **Continue** — agent resumes
7. Or click **Step over** — it advances one step and pauses again

You do not edit `agent.py`. The breakpoint is added from the dashboard.

---

## 5. Change data live

At the breakpoint, edit the input JSON in the browser, then click **Continue**. The agent uses your edited value.

---

## 6. Root cause / evidence

Open the run → **Autopsy**:

- if a step failed, you see the exact step, error and evidence
- if nothing broke, you see no invented problem

Open **Causal graph** to see how data moved from feed → article → brief → HTML.

---

## 7. Replay

**Replay from step N** creates a new `[replay]` run from a safe checkpoint. Before `write_html` (a side effect), it pauses for approval. Click **Approve & resume**.

---

## 8. What to say to judges

> "This agent was written by me — plain Python, no framework. I did not change it. A separate wrapper wraps its tool functions once. Now I can see every feed call, including the one that failed silently, pause before any decision, change data and continue, and replay safely."

---

## 9. Important note

Your agent has no deliberately injected bug. That is good — it proves the tool works on a real, normal agent. For a clear failure-and-fix story, use the two order agents in `demo_agents/buggy_agent` and `demo_agents/clean_agent`.
