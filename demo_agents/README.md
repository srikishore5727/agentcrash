# Two real multi-file agents for the demo

```
demo_agents/
├── core/                    ← shared tools, spread across files
│   ├── planner.py           ← "brain": decides the workflow
│   └── tools/
│       ├── catalog.py       ← find_order, check_inventory
│       ├── billing.py       ← calculate_total, charge_card
│       └── messaging.py     ← format_confirmation, send_email
├── buggy_agent/main.py      ← BUG = True
└── clean_agent/main.py      ← BUG = False
```

Real workflow: **find an order → check stock → calculate total → format the payment confirmation → charge the card → email the customer.**

The bug is inside `format_confirmation`: it silently converts `INR` to `USD`. Nothing fails there. The payment gateway rejects the wrong currency two steps later — exactly the "final error ≠ root cause" problem.

---

## Start AgentCrash

```bash
cd C:\Users\sriki\agentcrash
python backend/run.py
```

Browser: `http://localhost:8000`

---

## Demo sequence (do this in order)

### Scene 1 — Run the broken agent, see only the error

Terminal:

```bash
cd C:\Users\sriki\agentcrash\demo_agents\buggy_agent
python main.py
```

Output:

```
❌ Agent failed: INVALID_CURRENCY: gateway expects INR, got USD for order 9281
```

At this point you only know the final error — like a real production log.

### Scene 2 — Use AgentCrash to find the cause

Open the browser → **Runs** → `OrderAgent-BUGGY` → **Autopsy**:

```
Cause: In-step context transformation: currency INR → USD
Origin: step 4 (format_confirmation)
Visible failure: step 5 (charge_card)
Confidence: 94%
```

Evidence chain shows:

- step 4 received `currency: "INR"`
- step 4 emitted `currency: "USD"`
- generated text contains `$`

Click **Causal graph** → red arc from step 4 to step 5.

### Scene 3 — Pause and change the data live

Sidebar → **Remote debugger** → Tool name: `format_confirmation` → **Set breakpoints**.

Run the buggy agent again. It pauses before `format_confirmation`.

In the pause card, change the JSON so the tool will keep INR:

```json
{"amount": 5000, "currency": "INR", "buggy": false}
```

You can also send only the changed field — `{"buggy": false}` — the tool keeps the other arguments.

Click **Continue**. Verified result:

```
🔧 format_confirmation  ← bug is inside this tool
🔧 charge_card
🔧 send_email
✅ Agent finished successfully.
```

without editing any agent code.

### Scene 4 — Step over

Set the breakpoint again, run again, click **Step over** — the agent advances one tool and pauses at the next one.

### Scene 5 — Replay from a checkpoint

Open the original failed run → **Replay from step 4** → replay pauses at `charge_card` (a side effect) → click **Approve & resume** → compare original FAILED with replay SUCCESS.

### Scene 6 — No false alarms

```bash
cd ..\clean_agent
python main.py
```

Open `OrderAgent-CLEAN` → all steps green, **zero findings**. Same code, no bug.

---

## What to say

> "The log only told us the payment gateway failed. AgentCrash told us the email tool changed INR to USD one step earlier, showed the evidence, let us pause the running agent and change that value, and replayed the fix safely."

---

## Reset before presenting

If the dashboard has old runs, clear them:

```bash
cd C:\Users\sriki\agentcrash
python -c "import sys; sys.path.insert(0,'backend'); from app import db; db.init_db(); db.clear_all()"
```
