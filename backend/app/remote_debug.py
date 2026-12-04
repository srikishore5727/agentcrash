"""Remote breakpoints for agents that run outside AgentCrash.

An external agent calls POST /api/debug/pause before a tool. If a breakpoint
matches, the request blocks until the developer clicks Continue in the UI and
returns the (possibly patched) input. This gives GDB-style pause/inspect/
 patch/continue to any agent, in any language.
"""

import copy
import threading

from . import db

_LOCK = threading.Lock()
SESSIONS = {}
STEP_OVER_RUNS = set()
IGNORE_BREAKPOINTS = set()


def pause(run_id, step, tool, inputs, timeout=600):
    """Block until resumed. Return the input the agent should actually use."""
    with _LOCK:
        if run_id in IGNORE_BREAKPOINTS:
            return {"paused": False, "input": inputs}
        matched = (
            step in db.BREAKPOINTS["steps"]
            or tool in db.BREAKPOINTS["tools"]
            or run_id in STEP_OVER_RUNS
        )
        if not matched:
            return {"paused": False, "input": inputs}
        STEP_OVER_RUNS.discard(run_id)
        state = {
            "run_id": run_id,
            "step": step,
            "tool": tool,
            "input": copy.deepcopy(inputs or {}),
            "patched": None,
            "resume": threading.Event(),
        }
        SESSIONS[run_id] = state

    state["resume"].wait(timeout=timeout)

    with _LOCK:
        SESSIONS.pop(run_id, None)
    return {
        "paused": True,
        "input": state["patched"] if state["patched"] is not None else inputs,
    }


def resume(run_id, patch=None, step_over=False, ignore_breakpoints=False):
    with _LOCK:
        if ignore_breakpoints:
            IGNORE_BREAKPOINTS.add(run_id)
        else:
            IGNORE_BREAKPOINTS.discard(run_id)
        state = SESSIONS.get(run_id)
        if not state:
            return None
        state["patched"] = copy.deepcopy(patch) if isinstance(patch, dict) else None
        state["resume"].set()
        if step_over:
            STEP_OVER_RUNS.add(run_id)
        else:
            STEP_OVER_RUNS.discard(run_id)
        return {"run_id": run_id, "status": "resuming", "step_over": step_over}


def clear_all_ignores():
    """New runs must not inherit a previous 'continue to end' decision."""
    with _LOCK:
        IGNORE_BREAKPOINTS.clear()


def sessions():
    with _LOCK:
        return [
            {
                "run_id": key,
                "step": value["step"],
                "tool": value["tool"],
                "input": value["input"],
            }
            for key, value in SESSIONS.items()
        ]
