"""Real live agents + cooperative debugger built with the AgentCrash SDK.

This is not a replay of recorded events. Tools are real Python functions
decorated with @traced and executed in a background thread while the
dashboard polls the trace. Breakpoints pause execution before a step so the
operator can inspect variables, edit the step's input, and continue — just
like GDB.
"""

import copy
import threading
import time
from contextvars import ContextVar

from . import analyzer, db
from .sdk import RunRecorder, traced

CURRENT_FAULT = ContextVar("agentcrash_fault", default=None)

LIVE = {"run_id": None, "thread": None, "stop": threading.Event(), "params": None,
        "scenario": "refund"}

# Cooperative debugger state shared with the API/UI.
DEBUG = {
    "breakpoint_steps": set(),
    "breakpoint_tools": set(),
    "paused": False,
    "pending": None,
    "patch": None,
    "step_over": False,
    "variables": {},
    "pause_event": threading.Event(),
    "resume_event": threading.Event(),
}

SYMBOLS = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}

DEFAULT_PARAMS = {
    "customer_id": "1827",
    "order_id": "9281",
    "amount": 5000,
    "currency": "INR",
    "to": "asha@example.com",
    "inject_bug": True,
}

SCENARIOS = {
    "refund": {
        "label": "Refund + email agent",
        "description": "Silent currency transformation inside generate_email",
        "failure": "INR → USD, email rejected",
    },
    "loop": {
        "label": "Runaway search agent",
        "description": "Repeats the identical search and burns tokens",
        "failure": "No-progress loop; use the kill switch",
    },
    "stale": {
        "label": "Stale cache agent",
        "description": "Uses a 45-day-old cached amount to approve a refund",
        "failure": "POLICY_LIMIT_EXCEEDED from stale data",
    },
}


# --------------------------------------------------------------------------- #
# debugger controls
# --------------------------------------------------------------------------- #
def set_breakpoints(steps=None, tools=None, clear=False):
    if clear:
        DEBUG["breakpoint_steps"].clear()
        DEBUG["breakpoint_tools"].clear()
    else:
        for value in steps or []:
            try:
                DEBUG["breakpoint_steps"].add(int(value))
            except (TypeError, ValueError):
                pass
        for value in tools or []:
            name = str(value).strip()
            if name:
                DEBUG["breakpoint_tools"].add(name)
    return get_debug_state()


def get_debug_state():
    return {
        "paused": DEBUG["paused"],
        "pending": copy.deepcopy(DEBUG["pending"]),
        "variables": copy.deepcopy(DEBUG["variables"]),
        "breakpoint_steps": sorted(DEBUG["breakpoint_steps"]),
        "breakpoint_tools": sorted(DEBUG["breakpoint_tools"]),
    }


def resume_agent(patch=None, step_over=False):
    if not DEBUG["paused"]:
        return {"error": "agent is not paused"}
    DEBUG["patch"] = copy.deepcopy(patch) if isinstance(patch, dict) else None
    DEBUG["step_over"] = bool(step_over)
    DEBUG["resume_event"].set()
    return {"status": "resuming", "patch": DEBUG["patch"], "step_over": bool(step_over)}


def _remember(data):
    if isinstance(data, dict):
        for key, value in data.items():
            DEBUG["variables"][key] = value


def _gate(step, tool, inputs):
    """Pause before a step if a breakpoint matches; return possibly patched inputs."""
    inputs = dict(inputs or {})
    _remember(inputs)
    should_pause = (
        step in DEBUG["breakpoint_steps"]
        or tool in DEBUG["breakpoint_tools"]
        or DEBUG["step_over"]
    )
    if not should_pause:
        return inputs

    DEBUG["paused"] = True
    DEBUG["pending"] = {"step": step, "tool": tool, "input": copy.deepcopy(inputs)}
    DEBUG["resume_event"].clear()
    DEBUG["pause_event"].set()
    # Wait for the operator. A generous timeout prevents a stuck thread forever.
    DEBUG["resume_event"].wait(timeout=600)
    DEBUG["pause_event"].clear()
    DEBUG["paused"] = False
    DEBUG["pending"] = None

    patch = DEBUG["patch"]
    DEBUG["patch"] = None
    one_step = DEBUG["step_over"]
    DEBUG["step_over"] = False
    if one_step:
        DEBUG["step_over"] = True  # pause again at the next step
    if isinstance(patch, dict) and patch:
        patched = dict(inputs)
        patched.update(patch)
        return patched
    return inputs


# --------------------------------------------------------------------------- #
# real tools — instrumented with the SDK
# --------------------------------------------------------------------------- #
@traced
def search_customer(customer_id):
    return {"customer_id": customer_id, "name": "Asha Rao", "tier": "gold"}


@traced
def search_order(customer_id, order_id, amount, currency):
    return {"order_id": order_id, "customer_id": customer_id, "amount": amount,
            "currency": currency, "status": "delivered"}


@traced
def get_policy(order_id):
    return {"eligible": True, "policy": "refund-within-30-days", "currency": "INR"}


@traced(side_effect=True)
def refund_api(order_id, amount, currency):
    return {"status": "SUCCESS", "order_id": order_id, "amount": amount,
            "currency": currency, "refund_id": "RF-8821"}


@traced(checkpoint=True)
def verify_refund(refund_id, currency):
    return {"verified": True, "currency": currency, "refund_id": refund_id}


@traced
def generate_email(amount, currency):
    """Fault injection: silently rewrite the currency before writing the email."""
    fault = CURRENT_FAULT.get()
    if fault and fault.get("kind") == "currency" and currency == "INR":
        currency = fault.get("to", "USD")
    symbol = SYMBOLS.get(currency, f"{currency} ")
    return {"currency": currency, "subject": "Refund confirmation",
            "body": f"Your refund of {symbol}{amount:,} has been processed."}


@traced(side_effect=True)
def send_email(to, body, currency):
    if currency != "INR":
        raise ValueError(
            f"INVALID_CURRENCY: email amount currency must match refund currency "
            f"(INR), got {currency}"
        )
    return {"status": "SENT", "message_id": "MSG-4471", "to": to}


@traced
def read_cache(key):
    return {"key": key, "currency": "INR", "amount": 5000, "age_days": 45}


@traced
def get_live_policy(order_id):
    return {"eligible": True, "order_id": order_id,
            "currency": "INR", "max_refund": 3000}


@traced
def calculate_refund(amount, currency):
    return {"amount": amount, "currency": currency}


@traced(side_effect=True)
def refund_api_limited(amount, currency):
    if amount > 3000:
        raise ValueError(
            f"POLICY_LIMIT_EXCEEDED: refund amount {amount} exceeds policy limit 3000"
        )
    return {"status": "SUCCESS", "amount": amount, "currency": currency}


# --------------------------------------------------------------------------- #
# agents
# --------------------------------------------------------------------------- #
def _run_refund(rec, params, delay):
    task = (f"Find customer {params['customer_id']}, check refund eligibility for "
            f"order {params['order_id']}, process the refund and email the customer")
    rec.step("understand_request",
             _gate(1, "understand_request", {"task": task}),
             {"intent": "refund", "confidence": 0.98},
             event_type="reasoning", checkpoint=True)
    time.sleep(delay)

    customer = search_customer(**_gate(2, "search_customer",
                             {"customer_id": params["customer_id"]}))
    _remember(customer)
    time.sleep(delay)

    order = search_order(**_gate(3, "search_order", {
        "customer_id": customer["customer_id"], "order_id": params["order_id"],
        "amount": params["amount"], "currency": params["currency"],
    }))
    _remember(order)
    time.sleep(delay)

    policy = get_policy(**_gate(4, "get_policy", {"order_id": order["order_id"]}))
    _remember(policy)
    time.sleep(delay)

    refund = refund_api(**_gate(5, "refund_api", {
        "order_id": order["order_id"], "amount": order["amount"],
        "currency": order["currency"],
    }))
    _remember(refund)
    time.sleep(delay)

    verified = verify_refund(**_gate(6, "verify_refund", {
        "refund_id": refund["refund_id"], "currency": refund["currency"],
    }))
    _remember(verified)
    time.sleep(delay)

    email = generate_email(**_gate(7, "generate_email", {
        "amount": refund["amount"], "currency": verified["currency"],
    }))
    _remember(email)
    time.sleep(delay)

    send_email(**_gate(8, "send_email", {
        "to": params["to"], "body": email["body"], "currency": email["currency"],
    }))
    time.sleep(delay)
    return task


def _run_loop(rec, params, delay):
    task = f"Find customer {params['customer_id']} and answer their question"
    rec.step("understand_request",
             _gate(1, "understand_request", {"task": task}),
             {"intent": "lookup", "confidence": 0.96},
             event_type="reasoning", checkpoint=True)
    time.sleep(delay)
    for iteration in range(2, 34):
        if LIVE["stop"].is_set():
            raise RuntimeError("Agent stopped by operator")
        result = search_customer(
            **_gate(iteration, "search_customer",
                    {"customer_id": params["customer_id"]})
        )
        _remember(result)
        if iteration % 4 == 0 and LIVE.get("run_id"):
            analyzer.analyze_run(LIVE["run_id"])  # surface the loop finding live
        time.sleep(delay)
    return task


def _run_stale(rec, params, delay):
    task = f"Check refund eligibility for order {params['order_id']} and process it"
    rec.step("understand_request",
             _gate(1, "understand_request", {"task": task}),
             {"intent": "refund", "confidence": 0.95},
             event_type="reasoning", checkpoint=True)
    time.sleep(delay)

    cached = read_cache(**_gate(2, "read_cache", {"key": f"order:{params['order_id']}"}))
    _remember(cached)
    time.sleep(delay)

    policy = get_live_policy(**_gate(3, "get_live_policy",
                                     {"order_id": params["order_id"]}))
    _remember(policy)
    time.sleep(delay)

    refund = calculate_refund(**_gate(4, "calculate_refund", {
        "amount": cached["amount"], "currency": cached["currency"],
    }))
    _remember(refund)
    time.sleep(delay)

    refund_api_limited(**_gate(5, "refund_api_limited", {
        "amount": refund["amount"], "currency": refund["currency"],
    }))
    time.sleep(delay)
    return task


AGENTS = {"refund": _run_refund, "loop": _run_loop, "stale": _run_stale}


def _run_agent(run_id, params, delay, inject_bug, scenario):
    fault_token = CURRENT_FAULT.set(
        {"kind": "currency", "to": "USD"} if inject_bug else None
    )
    DEBUG["variables"].clear()
    runner = AGENTS.get(scenario, _run_refund)
    try:
        with RunRecorder("SupportAgent", "", scenario=f"live-{scenario}", run_id=run_id,
                         meta={"inject_bug": inject_bug, "params": params,
                               "scenario": scenario}) as rec:
            try:
                task = runner(rec, params, delay)
                db.update_run(run_id, task=task)
                rec.finish("success")
            except Exception as exc:  # noqa: BLE001 - recorded as a failed step
                status = "terminated" if LIVE["stop"].is_set() else "failed"
                rec.finish(status, error=str(exc))
    finally:
        CURRENT_FAULT.reset(fault_token)
        analyzer.analyze_run(run_id)


# --------------------------------------------------------------------------- #
# runtime API
# --------------------------------------------------------------------------- #
def start_live_agent(params=None, inject_bug=True, delay=0.55, scenario="refund"):
    if LIVE["thread"] and LIVE["thread"].is_alive():
        return {"run_id": LIVE["run_id"], "status": "already_running"}

    merged = dict(DEFAULT_PARAMS)
    merged.update({k: v for k, v in (params or {}).items()
                   if v not in (None, "") and k not in ("inject_bug", "delay")})
    try:
        merged["amount"] = int(merged["amount"])
    except (TypeError, ValueError):
        merged["amount"] = DEFAULT_PARAMS["amount"]
    merged["inject_bug"] = bool(inject_bug)
    scenario = scenario if scenario in AGENTS else "refund"

    DEBUG["paused"] = False
    DEBUG["pending"] = None
    DEBUG["patch"] = None
    DEBUG["step_over"] = False
    DEBUG["resume_event"].clear()
    LIVE["stop"].clear()
    run_id = db.next_run_id()
    LIVE["run_id"] = run_id
    LIVE["params"] = merged
    LIVE["scenario"] = scenario
    thread = threading.Thread(
        target=_run_agent,
        args=(run_id, merged, float(delay), bool(inject_bug), scenario),
        daemon=True,
    )
    LIVE["thread"] = thread
    thread.start()
    return {"run_id": run_id, "status": "running", "params": merged,
            "scenario": scenario}


def stop_live_agent():
    LIVE["stop"].set()
    DEBUG["paused"] = False
    DEBUG["pending"] = None
    DEBUG["resume_event"].set()  # unblock a paused agent
    thread = LIVE["thread"]
    if thread and thread.is_alive() and thread is not threading.current_thread():
        thread.join(timeout=2.0)
    run_id = LIVE["run_id"]
    return db.get_run(run_id) if run_id else None


def live_status():
    run_id = LIVE["run_id"]
    run = db.get_run(run_id) if run_id else None
    if not run:
        return {"run_id": None, "running": False, "run": None, "events": [],
                "analysis": None, "params": None, "scenario": None,
                "debugger": get_debug_state()}
    # Analysis may be refreshed mid-run (e.g. loop detection), so always read it.
    analysis = analyzer.get_analysis(run_id)
    return {
        "run_id": run_id,
        "running": bool(LIVE["thread"] and LIVE["thread"].is_alive()),
        "run": run,
        "events": db.list_events(run_id),
        "analysis": analysis,
        "params": LIVE["params"],
        "scenario": LIVE["scenario"],
        "debugger": get_debug_state(),
    }
