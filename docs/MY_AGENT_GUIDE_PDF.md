# Connect MY agent.py to AgentCrash — step by step (with screenshots)

**This guide is for your own agent:** `demo_agents\blog_update\agent.py`.
Your `agent.py` is **not changed**. One wrapper file connects it.

---

## Step 0 — What your agent does

It is a Daily Technical Reading Agent:

1. Fetches engineering RSS feeds
2. Picks one recent technical article
3. Builds a reading brief
4. Writes `daily_tech_read.html`
5. Opens the page in your browser

It uses only Python standard library — no API key, no framework.

---

## Step 1 — Start AgentCrash

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Browser: `http://localhost:8000`

The sidebar has only three items: **Runs**, **Remote debugger**, **Connect agent**.

---

## Step 2 — Run your agent through AgentCrash (ONE command)

**Double-click:**

```
C:\Users\sriki\agentcrash\demo_agents\blog_update\RUN_WITH_AGENTCRASH.bat
```

Or type one command (the SDK is already installed):

```powershell
agentcrash run C:\Users\sriki\agentcrash\demo_agents\blog_update BlogUpdateAgent
```

**PowerShell note:** `set PYTHONPATH=sdk` is CMD syntax, not PowerShell. Use the `agentcrash` command directly.

Terminal starts with:

```
AgentCrash run: run_XXXX  →  http://localhost:8000
```

Then your agent runs normally.

That is the **entire integration** — zero code written by you. The one command:

- opens one AgentCrash run
- finds your `agent.py` in that folder
- wraps its tool functions automatically
- calls your original `agent.main()`
- closes the run and analyses it

Your `agent.py` is not changed.

---

## Step 3 — See your run

![Runs screen](screenshots/myagent-01-runs.png)

Click **BlogUpdateAgent** in **YOUR TRACES** or the recent runs table.

---

## Step 4 — Understand the Timeline

![Timeline](screenshots/myagent-02-timeline.png)

The timeline shows the full flow:

```
1-6   fetch_feed ✓          (Cloudflare, GitHub, Netflix, AWS, Meta, Stripe)
7     fetch_feed ✗          (Uber returned HTTP 406 — a real failure)
8     choose_article ✓
9     make_reading_brief ✓
10    build_html ✓
11    write_html ✓
```

**Important:** your agent's `try/except` handled the failed feed and still finished successfully. AgentCrash recorded the failure anyway. Nothing is hidden.

Click any step to inspect its **input, output, error, latency, cost and side-effect flag**.

---

## Step 5 — Autopsy (root cause + evidence)

![Autopsy](screenshots/myagent-03-autopsy.png)

If a step failed, Autopsy shows:

- what failed
- the exact step
- supporting evidence
- confidence

If nothing is broken, it says **"No failure recorded"** — it does not invent a problem.

The **Re-analyse trace** button simply re-checks the recorded facts. It is not an AI guess.

---

## Step 6 — Causal graph

![Causal graph](screenshots/myagent-04-graph.png)

The graph shows how values travelled:

```
feed articles → chosen article → reading brief → HTML file
```

A red arc means a value changed in a way a contract could not explain.

---

## Step 7 — Add a breakpoint and pause your agent

1. Sidebar → **Remote debugger**
2. Tool name: `choose_article`
3. Click **Set breakpoints**
4. Double-click `RUN_WITH_AGENTCRASH.bat` again (or re-run the one command)

The agent stops before choosing the article:

![Paused at breakpoint](screenshots/myagent-05-breakpoint.png)

The browser shows the exact input JSON (the list of articles the agent collected).

---

## Step 8 — Continue, step over, change data

In the pause card:

- **Continue** — agent resumes with the input as-is
- **Step over** — advances one tool, then pauses again
- Edit the JSON first, then Continue — the agent uses your edited value

No change to `agent.py`.

---

## Step 9 — Replay safely

Open the run → **Replay from step N**.

AgentCrash creates a new `[replay]` run from a safe checkpoint. Before a side effect such as `write_html`, it pauses for approval. Click **Approve & resume** to finish.

The original failed run is kept as proof; the replay is a new copy. That is why you see more than one run.

---

## What to say to judges

> "This is my own agent — plain Python, no framework. I did not edit it. A separate wrapper wraps its four tool functions once. Now I can see every feed call, including the one that failed silently inside a try/except, pause before any decision, change data and continue, and replay safely."

---

## Troubleshooting

| Problem | Fix |
|---|---|
| No run appears | Wait 3 seconds; dashboard auto-refreshes |
| Breakpoint not hit | Check the tool name is exactly `choose_article`; click Set again |
| Agent seems stuck | It is paused — open Remote debugger and click Continue |
| Too many old runs | Clear with the command below |
| Patch JSON error | Use valid JSON with double quotes |

Clear traces:

```bash
cd C:\Users\sriki\agentcrash
python -c "import sys; sys.path.insert(0,'backend'); from app import db; db.init_db(); db.clear_all()"
```

---

## Files

| Thing | Path |
|---|---|
| Your agent | `demo_agents\blog_update\agent.py` (untouched) |
| One-click launcher | `demo_agents\blog_update\RUN_WITH_AGENTCRASH.bat` |
| Guide | `demo_agents\blog_update\CONNECT_GUIDE.md` |
| Dashboard | `http://localhost:8000` |
