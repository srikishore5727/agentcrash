"""Scripted demo scenarios. Deterministic, offline, $0."""

import threading
import time
from datetime import datetime, timedelta, timezone

from . import analyzer, db
from .sdk import RunRecorder


def _ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()


# --------------------------------------------------------------------------- #
# main failure scenario: INR -> USD transformation, then email fails
# --------------------------------------------------------------------------- #
FAILURE_STEPS = [
    {
        "tool": "search_customer",
        "input": {"customer_id": "1827"},
        "output": {"customer_id": "1827", "name": "Asha Rao", "tier": "gold"},
        "duration": 210, "cost": 0.01, "checkpoint": True,
    },
    {
        "tool": "search_order",
        "input": {"customer_id": "1827", "order_id": "9281"},
        "output": {"order_id": "9281", "amount": 5000, "currency": "INR", "status": "delivered"},
        "duration": 420, "cost": 0.01,
    },
    {
        "tool": "get_policy",
        "input": {"order_id": "9281"},
        "output": {"eligible": True, "policy": "refund-within-30-days", "currency": "INR"},
        "duration": 310, "cost": 0.01,
    },
    {
        "tool": "calculate_refund",
        "input": {"amount": 5000, "currency": "INR"},
        "output": {"amount": 5000, "currency": "INR"},
        "duration": 180, "cost": 0.0,
    },
    {
        "tool": "refund_api",
        "input": {"order_id": "9281", "amount": 5000, "currency": "INR"},
        "output": {"status": "SUCCESS", "amount": 5000, "currency": "INR", "refund_id": "RF-8821"},
        "duration": 980, "cost": 0.02, "side_effect": True,
    },
    {
        "tool": "verify_refund",
        "input": {"refund_id": "RF-8821", "currency": "INR"},
        "output": {"verified": True, "currency": "INR", "refund_id": "RF-8821"},
        "duration": 260, "cost": 0.01, "checkpoint": True,
    },
    {
        "tool": "generate_email",
        "input": {"amount": 5000, "currency": "USD", "refund_id": "RF-8821"},
        "output": {
            "currency": "USD",
            "body": "Your refund of $5,000 has been processed.",
            "subject": "Refund confirmation",
        },
        "duration": 140, "cost": 0.01,
        "note": "BUG: currency transformed INR -> USD without a transform step",
    },
    {
        "tool": "send_email",
        "input": {
            "to": "asha@example.com",
            "currency": "USD",
            "body": "Your refund of $5,000 has been processed.",
        },
        "output": {},
        "status": "failed",
        "error": "INVALID_CURRENCY: email amount currency must match refund currency (INR)",
        "duration": 380, "cost": 0.0, "side_effect": True,
    },
]


def run_failure_scenario(run_id=None, started_at=None, agent_name="CustomerSupport"):
    task = "Find order #9281, process the refund and email the customer"
    rid = run_id or db.next_run_id()
    with RunRecorder(agent_name, task, scenario="failure", run_id=rid,
                     started_at=started_at) as rec:
        for spec in FAILURE_STEPS:
            rec.step(
                spec["tool"], spec["input"], spec["output"],
                status=spec.get("status", "success"),
                error=spec.get("error"),
                duration_ms=spec["duration"],
                cost_usd=spec["cost"],
                side_effect=spec.get("side_effect", False),
                checkpoint=spec.get("checkpoint", False),
                note=spec.get("note", ""),
            )
        rec.finish("failed", error=FAILURE_STEPS[-1]["error"])
    analyzer.analyze_run(rid)
    return rid


# --------------------------------------------------------------------------- #
# simple seed runs so the dashboard looks alive
# --------------------------------------------------------------------------- #
def _seed_simple(run_id, agent, task, specs, status, started_at, error=None):
    with RunRecorder(agent, task, scenario="seed", run_id=run_id,
                     started_at=started_at) as rec:
        for i, (tool, inp, out) in enumerate(specs):
            failed = status == "failed" and i == len(specs) - 1
            rec.step(
                tool, inp, out,
                status="failed" if failed else "success",
                error=error if failed else None,
                duration_ms=(i + 1) * 73,
                cost_usd=0.01,
                checkpoint=(i == 0),
            )
        rec.finish(status, error=error)
    analyzer.analyze_run(run_id)


def seed_demo_data():
    db.clear_all()

    _seed_simple(
        "run_4712", "EmailAgent", "Send weekly digest to subscribers",
        [
            ("search_customer", {"customer_id": "1102"}, {"customer_id": "1102"}),
            ("get_policy", {"policy": "digest"}, {"eligible": True}),
            ("generate_email", {"topic": "digest"}, {"body": "Weekly digest"}),
            ("send_email", {"to": "list@example.com"}, {}),
        ],
        "failed", _ago(41), error="SMTP_TIMEOUT: mail server did not respond",
    )
    _seed_simple(
        "run_4715", "RefundAgent", "Refund order #7712",
        [
            ("search_order", {"order_id": "7712"}, {"order_id": "7712", "currency": "INR", "amount": 1200}),
            ("get_policy", {"order_id": "7712"}, {"eligible": True, "currency": "INR"}),
            ("calculate_refund", {"amount": 1200, "currency": "INR"}, {"amount": 1200, "currency": "INR"}),
            ("refund_api", {"amount": 1200, "currency": "INR"}, {"status": "SUCCESS", "currency": "INR"}),
            ("generate_email", {"currency": "INR"}, {"body": "Your refund of ₹1,200 has been processed."}),
            ("send_email", {"to": "customer@example.com"}, {"status": "SENT"}),
        ],
        "success", _ago(31),
    )
    _seed_simple(
        "run_4718", "ResearchAgent", "Summarise competitor pricing",
        [
            ("search_web", {"query": "agent pricing 2026"}, {"results": 8}),
            ("read_page", {"url": "example.com/pricing"}, {"words": 1400}),
            ("extract_prices", {"words": 1400}, {"prices": [19, 29, 49]}),
            ("summarise", {"prices": [19, 29, 49]}, {"summary": "Mid-market clusters at $29."}),
            ("write_report", {"summary": "Mid-market clusters at $29."}, {"status": "SAVED"}),
        ],
        "success", _ago(19),
    )
    run_failure_scenario(run_id="run_4721", started_at=_ago(2))


# --------------------------------------------------------------------------- #
# live loop scenario + kill switch
# --------------------------------------------------------------------------- #
LOOP = {"run_id": None, "thread": None, "stop": threading.Event()}


def _loop_worker(run_id):
    cost = 0.0
    for i in range(1, 41):
        if LOOP["stop"].is_set():
            break
        cost = round(cost + 0.028, 4)
        db.insert_event(
            run_id, i, "search_customer",
            {"customer_id": "1827"},
            {"customer_id": "1827", "results": []},
            duration_ms=180 + i * 4,
            cost_usd=cost,
            checkpoint=(i == 1),
            note="identical input — no progress",
        )
        db.update_run(run_id, steps=i, cost_usd=cost)
        if i in (4, 8, 12, 16):
            analyzer.analyze_run(run_id)
        time.sleep(0.8)
    else:
        db.update_run(
            run_id, status="failed", ended_at=datetime.now(timezone.utc).isoformat(),
            error="Loop exhausted 40 iterations without progress",
        )
        analyzer.analyze_run(run_id)


def start_loop():
    if LOOP["thread"] and LOOP["thread"].is_alive():
        return {"run_id": LOOP["run_id"], "status": "already_running"}
    LOOP["stop"].clear()
    run_id = db.next_run_id()
    db.create_run(
        run_id, "SupportBot-Live", "Find customer 1827 and answer the query",
        scenario="loop", kind="live",
    )
    LOOP["run_id"] = run_id
    thread = threading.Thread(target=_loop_worker, args=(run_id,), daemon=True)
    LOOP["thread"] = thread
    thread.start()
    return {"run_id": run_id, "status": "running"}


def stop_loop():
    LOOP["stop"].set()
    run_id = LOOP["run_id"]
    if not run_id:
        return None
    run = db.get_run(run_id)
    if run and run["status"] == "running":
        last_safe = max(1, (run["steps"] or 1) - 2)
        db.update_run(
            run_id, status="terminated",
            ended_at=datetime.now(timezone.utc).isoformat(),
            error=(
                f"Excessive repeated actions. Last safe checkpoint: step {last_safe}."
            ),
            meta_json=db.jd({"last_safe_checkpoint": last_safe, "killed_by": "operator"}),
        )
        analyzer.analyze_run(run_id)
    return db.get_run(run_id)


def loop_status():
    run_id = LOOP["run_id"]
    return {
        "run_id": run_id,
        "running": bool(LOOP["thread"] and LOOP["thread"].is_alive()),
        "run": db.get_run(run_id) if run_id else None,
        "events": db.list_events(run_id) if run_id else [],
        "findings": db.list_findings(run_id) if run_id else [],
    }
