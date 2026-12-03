"""HTTP client for using AgentCrash from any Python process or framework."""

import inspect
import json
import time
import urllib.error
import urllib.request
from functools import wraps

try:
    from app.sdk import _bind_inputs  # backend added to sys.path by __init__
except ImportError:  # standalone install without the backend checkout
    def _bind_inputs(sig, args, kwargs):
        if sig is None:
            return {"args": list(args), "kwargs": kwargs}
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            return dict(bound.arguments)
        except TypeError:
            return {"args": list(args), "kwargs": kwargs}


class AgentCrashError(RuntimeError):
    pass


class AgentCrash:
    """Remote trace client. Works with any Python agent, in any process.

        ac = AgentCrash()                 # or AgentCrash(url="http://host:8000")
        run_id = ac.start("MyAgent", "task")

        @ac.traced
        def my_tool(x):
            return {"value": x * 2}

        my_tool(21)
        ac.finish("success")
    """

    def __init__(self, url="http://127.0.0.1:8000", agent_name="Agent", task="",
                 scenario="sdk", timeout=5.0):
        self.url = url.rstrip("/")
        self.agent_name = agent_name
        self.task = task
        self.scenario = scenario
        self.timeout = timeout
        self.run_id = None
        self._step = 0
        self._finished = False

    # ------------------------------------------------------------------ http
    def _post(self, path, payload, timeout=None):
        request = urllib.request.Request(
            self.url + "/api" + path,
            data=json.dumps(payload, default=str).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout or self.timeout) as response:
                body = response.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise AgentCrashError(f"{path} failed ({exc.code}): {detail}") from exc
        except urllib.error.URLError as exc:
            raise AgentCrashError(
                f"Cannot reach AgentCrash at {self.url}. Start it with `python backend/run.py`."
            ) from exc

    def _get(self, path):
        try:
            with urllib.request.urlopen(self.url + "/api" + path, timeout=self.timeout) as response:
                return json.loads(response.read())
        except (urllib.error.HTTPError, urllib.error.URLError) as exc:
            raise AgentCrashError(str(exc)) from exc

    # ------------------------------------------------------------------ api
    def start(self, agent_name=None, task=None, scenario=None, run_id=None, **extra):
        payload = {
            "run_id": run_id,
            "agent_name": agent_name or self.agent_name,
            "task": task or self.task,
            "scenario": scenario or self.scenario,
            **extra,
        }
        result = self._post("/ingest/start", payload)
        self.run_id = result["run_id"]
        self._step = 0
        self._finished = False
        return self.run_id

    def breakpoint(self, step, tool, inputs):
        """Pause before a tool if a breakpoint is set; return the input to use."""
        if not self.run_id:
            self.start()
        result = self._post("/debug/pause", {
            "run_id": self.run_id,
            "step": step,
            "tool": tool,
            "input": inputs or {},
        }, timeout=600)
        # No breakpoint hit: return the ORIGINAL Python objects unchanged.
        # JSON round-tripping would turn datetime/Decimal values into strings.
        if not result.get("paused"):
            return inputs
        # A developer patch may only include the fields they want to change;
        # merge it over the original inputs so no argument is lost.
        patched = result.get("input") or {}
        return {**(inputs or {}), **patched}

    def event(self, tool, input=None, output=None, status="success", error=None,
              duration_ms=0, cost_usd=0.0, cost_source="estimated",
              side_effect=False, checkpoint=False, event_type="tool_call",
              note="", step_id=None):
        if not self.run_id:
            self.start()
        self._step += 1
        return self._post("/ingest/event", {
            "run_id": self.run_id,
            "step_id": step_id or self._step,
            "tool": tool,
            "input": input or {},
            "output": output or {},
            "status": status,
            "error": error,
            "duration_ms": duration_ms,
            "cost_usd": cost_usd,
            "cost_source": cost_source,
            "side_effect": side_effect,
            "checkpoint": checkpoint,
            "event_type": event_type,
            "note": note,
        })

    def finish(self, status="success", error=None, **extra):
        if not self.run_id:
            return None
        self._finished = True
        return self._post("/ingest/finish", {
            "run_id": self.run_id, "status": status, "error": error, **extra,
        })

    def analysis(self):
        if not self.run_id:
            return None
        return self._get(f"/runs/{self.run_id}/analysis")

    def traced(self, func=None, *, side_effect=False, checkpoint=False, tool=None,
               cost_source="estimated", pause=False):
        """Trace a function remotely — same API as the local @traced decorator."""
        def decorate(fn):
            try:
                sig = inspect.signature(fn)
            except (TypeError, ValueError):
                sig = None

            @wraps(fn)
            def wrapper(*args, **kwargs):
                if not self.run_id:
                    self.start()
                inputs = _bind_inputs(sig, args, kwargs)
                if pause:
                    inputs = self.breakpoint(
                        self._step + 1, tool or fn.__name__, inputs
                    )
                started = time.perf_counter()
                status, error, result = "success", None, None
                try:
                    # Call with the bound (and possibly patched) inputs so a
                    # breakpoint edit actually changes what the tool executes.
                    result = fn(**inputs)
                    return result
                except Exception as exc:  # noqa: BLE001
                    status, error = "failed", f"{type(exc).__name__}: {exc}"
                    raise
                finally:
                    ms = int((time.perf_counter() - started) * 1000)
                    output = result if isinstance(result, dict) else (
                        {"result": result} if status == "success" else {}
                    )
                    self.event(
                        tool or fn.__name__, inputs, output, status=status,
                        error=error, duration_ms=ms, cost_source=cost_source,
                        side_effect=side_effect, checkpoint=checkpoint,
                    )
            return wrapper
        return decorate(func) if func else decorate

    # ------------------------------------------------------------- context
    def __enter__(self):
        if not self.run_id:
            self.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        if not self._finished:
            self.finish("failed" if exc else "success", error=str(exc) if exc else None)
        return False


__all__ = ["AgentCrash", "AgentCrashError"]
