"""Language-agnostic ingest — any agent can push events over plain HTTP."""

from datetime import datetime, timezone

from . import analyzer, db

STATUSES = {"success", "failed", "warning"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _event_fields(raw):
    """Normalise an external event into the AgentCrash schema."""
    if not isinstance(raw, dict):
        return None
    tool = raw.get("tool") or raw.get("name") or raw.get("function")
    if not tool:
        return None
    try:
        step = int(raw.get("step_id") or raw.get("step") or 0)
    except (TypeError, ValueError):
        return None
    if step < 1:
        return None
    status = str(raw.get("status") or "success").lower()
    if status not in STATUSES:
        status = "success"
    try:
        duration = int(float(raw.get("duration_ms") or 0))
    except (TypeError, ValueError):
        duration = 0
    try:
        cost = float(raw.get("cost_usd") or 0)
    except (TypeError, ValueError):
        cost = 0.0
    return {
        "step_id": step,
        "tool": str(tool),
        "input_obj": _as_dict(raw.get("input")),
        "output_obj": _as_dict(raw.get("output")),
        "status": status,
        "error": raw.get("error"),
        "duration_ms": duration,
        "cost_usd": cost,
        "cost_source": str(raw.get("cost_source") or "estimated"),
        "side_effect": bool(raw.get("side_effect", False)),
        "checkpoint": bool(raw.get("checkpoint", False)),
        "parent_step": raw.get("parent_step"),
        "event_type": str(raw.get("event_type") or "tool_call"),
        "note": str(raw.get("note") or ""),
        "ts": raw.get("timestamp") or raw.get("ts") or _now(),
    }


def start_run(body):
    run_id = body.get("run_id") or db.next_run_id()
    db.create_run(
        run_id,
        str(body.get("agent_name") or body.get("agent") or "ExternalAgent"),
        str(body.get("task") or ""),
        str(body.get("scenario") or "ingest"),
        str(body.get("kind") or "original"),
        body.get("parent_run_id"),
        body.get("from_step"),
        body.get("started_at") or _now(),
        _as_dict(body.get("meta")),
    )
    return {"run_id": run_id, "status": "running"}


def add_event(body):
    run_id = body.get("run_id")
    if not run_id:
        return {"error": "run_id is required"}
    if not db.get_run(run_id):
        start_run({"run_id": run_id, "agent_name": body.get("agent_name") or "ExternalAgent"})
    fields = _event_fields(body)
    if not fields:
        return {"error": "event needs at least 'step_id' and 'tool'"}
    db.insert_event(run_id, **fields)
    run = db.get_run(run_id)
    steps = max(int(run.get("steps") or 0), fields["step_id"])
    cost = round(float(run.get("cost_usd") or 0) + fields["cost_usd"], 4)
    db.update_run(run_id, steps=steps, cost_usd=cost)
    return {"run_id": run_id, "step_id": fields["step_id"], "status": "recorded"}


def finish_run(body):
    run_id = body.get("run_id")
    if not run_id or not db.get_run(run_id):
        return {"error": "unknown run_id"}
    status = str(body.get("status") or "success").lower()
    if status not in {"success", "failed", "terminated", "paused"}:
        status = "success"
    db.update_run(
        run_id, status=status, ended_at=_now(), error=body.get("error"),
        root_cause_step=body.get("root_cause_step"),
        root_cause_summary=body.get("root_cause_summary"),
        root_cause_confidence=body.get("root_cause_confidence"),
    )
    analysis = analyzer.analyze_run(run_id)
    return {"run_id": run_id, "status": status, "analysis": analysis}


def ingest_run(body):
    """Create a run with all its events in one call, then analyse it."""
    run_obj = _as_dict(body.get("run"))
    result = start_run(run_obj)
    run_id = result["run_id"]
    errors = []
    for index, raw in enumerate(body.get("events") or []):
        fields = _event_fields(raw)
        if not fields:
            errors.append(index)
            continue
        if not fields["step_id"]:
            fields["step_id"] = index + 1
        db.insert_event(run_id, **fields)
    run = db.get_run(run_id)
    count = len(db.list_events(run_id))
    total = round(sum(e["cost_usd"] for e in db.list_events(run_id)), 4)
    db.update_run(run_id, steps=count, cost_usd=total)
    db.update_run(
        run_id,
        status=str(run_obj.get("status") or "success").lower(),
        ended_at=_now(),
        error=run_obj.get("error"),
    )
    analysis = analyzer.analyze_run(run_id)
    return {
        "run_id": run_id,
        "events": count,
        "invalid_events": errors,
        "analysis": analysis,
    }
