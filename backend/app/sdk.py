"""AgentCrash SDK — wrap an agent, don't rewrite it.

    from agentcrash import RunRecorder, traced

    @traced
    def search_customer(customer_id):
        ...

    with RunRecorder("SupportAgent", "Process refund") as rec:
        customer = search_customer("1827")   # recorded automatically
        rec.step("send_email", {...}, {...}, side_effect=True)
        rec.finish("success")
"""

import inspect
import time
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps

from . import db

current_recorder = ContextVar("agentcrash_recorder", default=None)


def _now():
    return datetime.now(timezone.utc).isoformat()


class RunRecorder:
    def __init__(self, agent_name, task="", scenario="custom", run_id=None,
                 kind="original", parent_run_id=None, from_step=None,
                 started_at=None, meta=None):
        self.agent_name = agent_name
        self.task = task
        self.scenario = scenario
        self.run_id = run_id or db.next_run_id()
        self.kind = kind
        self.parent_run_id = parent_run_id
        self.from_step = from_step
        self.started_at = started_at or _now()
        self.meta = meta or {}
        self.step_count = 0
        self.cost = 0.0
        self.last_checkpoint = None
        self.final_status = None
        self._token = None

    def __enter__(self):
        db.create_run(
            self.run_id, self.agent_name, self.task, self.scenario, self.kind,
            self.parent_run_id, self.from_step, self.started_at, self.meta,
        )
        self._token = current_recorder.set(self)
        return self

    def __exit__(self, exc_type, exc, tb):
        current_recorder.reset(self._token)
        if self.final_status is None:
            self.finish(
                "failed" if exc else "success",
                error=str(exc) if exc else None,
            )
        return False

    def step(self, tool, input_obj=None, output_obj=None, status="success",
             error=None, duration_ms=0, cost_usd=0.0, cost_source="estimated",
             side_effect=False, checkpoint=False, parent_step=None,
             event_type="tool_call", lineage=None, note="", ts=None):
        self.step_count += 1
        self.cost += float(cost_usd or 0)
        db.insert_event(
            self.run_id, self.step_count, tool, input_obj or {}, output_obj or {},
            status, error, duration_ms, float(cost_usd or 0), cost_source,
            side_effect, checkpoint,
            parent_step or (self.step_count - 1 if self.step_count > 1 else None),
            event_type, lineage, note, ts,
        )
        if checkpoint:
            self.last_checkpoint = self.step_count
        db.update_run(self.run_id, steps=self.step_count, cost_usd=round(self.cost, 4))
        return {"step_id": self.step_count, "tool": tool, "status": status}

    def finish(self, status="success", error=None, root_cause=None):
        self.final_status = status
        fields = {
            "status": status,
            "ended_at": _now(),
            "steps": self.step_count,
            "cost_usd": round(self.cost, 4),
            "error": error,
        }
        if root_cause:
            fields.update({
                "root_cause_step": root_cause.get("step"),
                "root_cause_summary": root_cause.get("summary"),
                "root_cause_confidence": root_cause.get("confidence"),
            })
        db.update_run(self.run_id, **fields)
        return db.get_run(self.run_id)

    def abort(self, reason):
        return self.finish("terminated", error=reason)


def _bind_inputs(sig, args, kwargs):
    """Flatten call arguments so lineage analysis sees real field names."""
    if sig is None:
        return {"args": list(args), "kwargs": kwargs}
    try:
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        return dict(bound.arguments)
    except TypeError:
        return {"args": list(args), "kwargs": kwargs}


def traced(func=None, *, side_effect=False, checkpoint=False, tool=None, note="",
           cost_usd=0.0, cost_source="estimated"):
    """Record a function call as a tool event when inside a RunRecorder.

    Works as @traced or @traced(side_effect=True, checkpoint=True).
    Dict results are stored as the event output directly, so value lineage
    can be traced across steps.
    """
    def decorate(fn):
        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            sig = None

        @wraps(fn)
        def wrapper(*args, **kwargs):
            rec = current_recorder.get()
            if rec is None:
                return fn(*args, **kwargs)
            input_obj = _bind_inputs(sig, args, kwargs)
            started = time.perf_counter()
            status, error, result = "success", None, None
            try:
                result = fn(*args, **kwargs)
                return result
            except Exception as exc:  # recorder must not swallow the error
                status, error = "failed", f"{type(exc).__name__}: {exc}"
                raise
            finally:
                ms = int((time.perf_counter() - started) * 1000)
                if status == "success" and isinstance(result, dict):
                    output_obj = dict(result)
                elif status == "success":
                    output_obj = {"result": result}
                else:
                    output_obj = {}
                rec.step(
                    tool=tool or fn.__name__,
                    input_obj=input_obj,
                    output_obj=output_obj,
                    status=status,
                    error=error,
                    duration_ms=ms,
                    cost_usd=cost_usd,
                    cost_source=cost_source,
                    side_effect=side_effect,
                    checkpoint=checkpoint,
                    note=note,
                )
        return wrapper

    if func is None:
        return decorate
    return decorate(func)


__all__ = ["RunRecorder", "traced", "current_recorder"]
