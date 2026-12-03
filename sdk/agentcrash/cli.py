"""Tiny CLI for the local AgentCrash server."""

import importlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000/api"
DEFAULT_SKIP = {"main", "clean_text", "get_text", "parse_date"}


def _get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=4) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, urllib.error.HTTPError) as exc:
        print(f"Cannot reach AgentCrash at {BASE}. Start it with `python backend/run.py`.")
        print(f"  details: {exc}")
        raise SystemExit(1) from exc


def _print_runs():
    runs = _get("/runs?limit=20")
    print(f"{'RUN':<12} {'AGENT':<22} {'STATUS':<12} {'STEPS':>5}  CAUSE")
    for run in runs:
        cause = f"step {run['root_cause_step']}" if run.get("root_cause_step") else "-"
        print(f"{run['run_id']:<12} {run['agent_name']:<22} {run['status']:<12} "
              f"{run['steps']:>5}  {cause}")


def _print_analysis(run_id):
    data = _get(f"/runs/{run_id}/analysis")
    run = data["run"]
    cause = data["root_cause"]
    print(f"\n{run['run_id']} · {run['agent_name']} · {run['status']}")
    print(f"Steps: {run['steps']}   Cost: ${run.get('cost_usd', 0):.2f}")
    print(f"\nRoot cause: {cause['summary'] or 'none'}")
    print(f"Confidence: {round((cause['confidence'] or 0) * 100)}%")
    for finding in data["findings"]:
        print(f"\n  [{finding['severity'].upper()}] {finding['title']}")
        for evidence in finding.get("evidence", []):
            flag = "ok " if evidence.get("ok") else "BAD"
            print(f"    #{evidence['step']:<3} {flag}  {evidence['label']}: "
                  f"{json.dumps(evidence.get('value'), ensure_ascii=False)[:100]}")


def _print_events(run_id):
    for event in _get(f"/runs/{run_id}/events"):
        status = "!" if event["status"] == "failed" else "v"
        print(f"  [{status}] {event['step_id']:>2} {event['tool']:<20} "
              f"{event['duration_ms']:>4}ms  {event['status']}")


def run_folder(folder, name=None):
    """Connect and run an existing agent with ZERO changes to its code.

    Usage: agentcrash run <folder>
    """
    from .client import AgentCrash
    from .instrument import instrument

    path = Path(folder).resolve()
    if not path.exists():
        raise SystemExit(f"Folder not found: {path}")

    sys.path.insert(0, str(path))
    target = importlib.import_module("agent")

    ac = AgentCrash(agent_name=name or path.name, task=f"Run agent in {path.name}")
    run_id = ac.start()
    print(f"AgentCrash run: {run_id}  →  http://localhost:8000")

    traced = instrument(
        target, client=ac, pause=True,
        skip_names=DEFAULT_SKIP,
    )
    for tool_name in [n for n in dir(traced) if not n.startswith("_")]:
        setattr(target, tool_name, getattr(traced, tool_name))

    try:
        target.main()
        ac.finish("success")
        print("\n✅ Done. Open the dashboard to inspect the trace.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        raise


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = list(argv or sys.argv[1:])
    command = args[0] if args else "help"

    if command == "status":
        overview = _get("/overview")
        print(f"AgentCrash 3.0 · total runs: {overview['total_runs']} · "
              f"critical errors: {overview['critical_errors']} · "
              f"active agents: {overview['active_agents']}")
    elif command == "runs":
        _print_runs()
    elif command == "show" and len(args) > 1:
        _print_events(args[1])
    elif command == "analyze" and len(args) > 1:
        _print_analysis(args[1])
    elif command == "run" and len(args) > 1:
        run_folder(args[1], args[2] if len(args) > 2 else None)
    elif command in ("help", "-h", "--help"):
        print("Usage: agentcrash <status|runs|show RUN_ID|analyze RUN_ID|run FOLDER>")
        print("  run FOLDER  — connect an existing agent with zero code changes")
    else:
        print("Unknown command. Try: agentcrash help")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
