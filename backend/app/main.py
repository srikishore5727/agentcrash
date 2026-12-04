"""AgentCrash API — local HTTP server for the debugger dashboard."""

from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agent_runtime, analyzer, db, ingest, recovery, remote_debug, scenarios
from .config import ALLOWED_ORIGINS, API_KEY, APP_TITLE, APP_VERSION, BASE_DIR

@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    if not db.list_runs(limit=1):
        scenarios.seed_demo_data()
    yield


app = FastAPI(title=APP_TITLE, version=APP_VERSION, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*", "X-API-Key"],
)


@app.middleware("http")
async def api_key_guard(request, call_next):
    """Optional auth. Unset API_KEY keeps the local demo completely open."""
    if (
        API_KEY
        and request.url.path.startswith("/api/")
        and request.url.path != "/api/health"
    ):
        supplied = request.headers.get("x-api-key") or request.query_params.get("api_key")
        if supplied != API_KEY:
            return JSONResponse({"detail": "Invalid or missing API key"}, status_code=401)
    return await call_next(request)


class ReplayRequest(BaseModel):
    from_step: Optional[int] = None
    fixes: Dict[str, Any] = {}
    side_effect_policy: str = "require_approval"


class LabRequest(BaseModel):
    customer_id: str = "1827"
    order_id: str = "9281"
    amount: Any = 5000
    currency: str = "INR"
    to: str = "asha@example.com"
    inject_bug: bool = True
    delay: float = 0.55
    scenario: str = "refund"


class BreakpointRequest(BaseModel):
    steps: list[int] = []
    tools: list[str] = []
    clear: bool = False


class ResumeRequest(BaseModel):
    patch: Dict[str, Any] = {}
    step_over: bool = False
    run_id: Optional[str] = None
    ignore_breakpoints: bool = False


class PauseRequest(BaseModel):
    run_id: str
    step: int
    tool: str
    input: Dict[str, Any] = {}


# --------------------------------------------------------------------------- #
# health / overview
# --------------------------------------------------------------------------- #
@app.get("/api/health")
def health():
    return {"ok": True, "app": APP_TITLE, "version": APP_VERSION, "cost": "$0"}


@app.get("/api/overview")
def overview():
    runs = db.list_runs(limit=100)
    with db.connection() as conn:
        critical = conn.execute(
            "SELECT COUNT(*) AS n FROM findings WHERE severity='critical'"
        ).fetchone()["n"]
        total_cost = conn.execute(
            "SELECT COALESCE(SUM(cost_usd),0) AS n FROM runs"
        ).fetchone()["n"]
        by_source = {
            row["cost_source"]: row["n"]
            for row in conn.execute(
                "SELECT cost_source, COALESCE(SUM(cost_usd),0) AS n "
                "FROM events GROUP BY cost_source"
            )
        }
    return {
        "active_agents": sum(1 for r in runs if r["status"] == "running"),
        "successful_runs": sum(1 for r in runs if r["status"] == "success"),
        "failed_runs": sum(1 for r in runs if r["status"] == "failed"),
        "terminated_runs": sum(1 for r in runs if r["status"] == "terminated"),
        "paused_runs": sum(1 for r in runs if r["status"] == "paused"),
        "critical_errors": critical,
        "total_runs": len(runs),
        "total_cost_usd": round(total_cost, 2),
        "measured_cost_usd": round(by_source.get("measured", 0), 4),
        "estimated_cost_usd": round(
            sum(v for k, v in by_source.items() if k != "measured"), 4
        ),
        "recent_runs": db.list_runs(limit=8),
        "contracts": analyzer.CONTRACTS,
    }


@app.get("/api/contracts")
def contracts():
    return analyzer.CONTRACTS


# --------------------------------------------------------------------------- #
# runs
# --------------------------------------------------------------------------- #
@app.get("/api/runs")
def runs(limit: int = 50):
    return db.list_runs(limit=limit)


@app.get("/api/runs/{run_id}")
def run_detail(run_id: str):
    run = db.get_run(run_id)
    if not run:
        return JSONResponse({"detail": "run not found"}, status_code=404)
    return run


@app.delete("/api/runs")
def delete_all_runs():
    db.clear_all()
    return {"ok": True, "deleted": "all runs"}


@app.delete("/api/runs/{run_id}")
def delete_one_run(run_id: str):
    if not db.get_run(run_id):
        return JSONResponse({"detail": "run not found"}, status_code=404)
    db.delete_run(run_id)
    return {"ok": True, "deleted": run_id}


@app.get("/api/runs/{run_id}/events")
def run_events(run_id: str):
    return db.list_events(run_id)


@app.get("/api/runs/{run_id}/analysis")
def run_analysis(run_id: str):
    result = analyzer.get_analysis(run_id)
    if not result:
        # analyse on demand if a run was never analysed
        result = analyzer.analyze_run(run_id)
    if not result:
        return JSONResponse({"detail": "run not found"}, status_code=404)
    return result


@app.post("/api/runs/{run_id}/replay")
def replay(run_id: str, body: ReplayRequest):
    result = recovery.replay_run(
        run_id, from_step=body.from_step, fixes=body.fixes,
        side_effect_policy=body.side_effect_policy,
    )
    if not result:
        return JSONResponse({"detail": "run not found"}, status_code=404)
    return result


@app.post("/api/runs/{run_id}/approve")
def approve(run_id: str):
    result = recovery.approve_pending(run_id)
    if not result:
        return JSONResponse({"detail": "no pending action"}, status_code=404)
    return result


@app.post("/api/runs/{run_id}/analyze")
def reanalyze(run_id: str):
    result = analyzer.analyze_run(run_id)
    if not result:
        return JSONResponse({"detail": "run not found"}, status_code=404)
    return result


# --------------------------------------------------------------------------- #
# demo controls
# --------------------------------------------------------------------------- #
@app.post("/api/demo/failure")
def demo_failure():
    return {"run_id": scenarios.run_failure_scenario()}


@app.post("/api/demo/loop/start")
def demo_loop_start():
    return scenarios.start_loop()


@app.post("/api/demo/loop/stop")
def demo_loop_stop():
    result = scenarios.stop_loop()
    if not result:
        return JSONResponse({"detail": "no active loop"}, status_code=404)
    return result


@app.get("/api/demo/loop/status")
def demo_loop_status():
    return scenarios.loop_status()


@app.post("/api/demo/reset")
def demo_reset():
    scenarios.seed_demo_data()
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Agent Lab — a real agent running live through the SDK
# --------------------------------------------------------------------------- #
@app.get("/api/scenarios")
def list_scenarios():
    return agent_runtime.SCENARIOS


@app.post("/api/lab/start")
def lab_start(body: LabRequest):
    return agent_runtime.start_live_agent(
        params=body.model_dump(), inject_bug=body.inject_bug, delay=body.delay,
        scenario=body.scenario,
    )


@app.post("/api/lab/stop")
def lab_stop():
    agent_runtime.stop_live_agent()
    return agent_runtime.live_status()


@app.get("/api/lab/status")
def lab_status():
    return agent_runtime.live_status()


# --------------------------------------------------------------------------- #
# Debugger — breakpoints, step-over and live data patching
# --------------------------------------------------------------------------- #
@app.get("/api/debug/breakpoints")
def get_breakpoints():
    return agent_runtime.get_debug_state()


@app.post("/api/debug/breakpoints")
def set_breakpoints(body: BreakpointRequest):
    remote_debug.clear_all_ignores()
    if body.clear:
        db.BREAKPOINTS["steps"].clear()
        db.BREAKPOINTS["tools"].clear()
    else:
        db.BREAKPOINTS["steps"].update(body.steps)
        db.BREAKPOINTS["tools"].update(body.tools)
    return agent_runtime.set_breakpoints(body.steps, body.tools, body.clear)


@app.post("/api/debug/pause")
def debug_pause(body: PauseRequest):
    """Called by an external agent before a tool. Blocks if a breakpoint hit."""
    return remote_debug.pause(body.run_id, body.step, body.tool, body.input)


@app.get("/api/debug/sessions")
def debug_sessions():
    return remote_debug.sessions()


@app.post("/api/debug/resume")
def resume_debugger(body: ResumeRequest):
    if body.run_id:
        result = remote_debug.resume(
            body.run_id, body.patch, body.step_over, body.ignore_breakpoints
        )
        if not result:
            return JSONResponse({"detail": "no paused session for that run"}, status_code=404)
        return result
    result = agent_runtime.resume_agent(body.patch, body.step_over)
    if "error" in result:
        return JSONResponse(result, status_code=400)
    return result


# --------------------------------------------------------------------------- #
# Ingest — use AgentCrash from any agent, framework or language
# --------------------------------------------------------------------------- #
@app.post("/api/ingest/start")
def ingest_start(body: Dict[str, Any]):
    remote_debug.clear_all_ignores()
    return ingest.start_run(body)


@app.post("/api/ingest/event")
def ingest_event(body: Dict[str, Any]):
    return ingest.add_event(body)


@app.post("/api/ingest/finish")
def ingest_finish(body: Dict[str, Any]):
    result = ingest.finish_run(body)
    if "error" in result:
        return JSONResponse(result, status_code=404)
    return result


@app.post("/api/ingest/run")
def ingest_whole_run(body: Dict[str, Any]):
    return ingest.ingest_run(body)


# --------------------------------------------------------------------------- #
# static frontend (built) — mounted last so API routes win
# --------------------------------------------------------------------------- #
dist_dir = BASE_DIR.parent / "frontend" / "dist"
if dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")
