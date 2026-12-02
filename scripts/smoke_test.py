"""End-to-end API smoke test. Run with the server already started."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

from app import db, scenarios  # noqa: E402
from app.main import app  # noqa: E402

# CI starts from a clean checkout: create and seed the local database.
db.init_db()
scenarios.seed_demo_data()

client = TestClient(app)


def check(name, condition, detail=""):
    print(f"  [{'PASS' if condition else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")
    if not condition:
        raise AssertionError(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("AgentCrash smoke test")
    check("health", client.get("/api/health").json()["ok"] is True)

    overview = client.get("/api/overview").json()
    check("dashboard stats", overview["total_runs"] >= 4)
    check("contract engine", len(overview["contracts"]) >= 5)

    failed = client.post("/api/demo/failure").json()["run_id"]
    analysis = client.get(f"/api/runs/{failed}/analysis").json()
    check("root cause at step 7", analysis["root_cause"]["step"] == 7)
    check("confidence", analysis["root_cause"]["confidence"] == 0.94)
    check("lineage finding", analysis["findings"][0]["kind"] == "lineage_violation")
    check("causal highlight", analysis["causal_graph"]["highlight"] == [7, 8])

    replay = client.post(
        f"/api/runs/{failed}/replay",
        json={"from_step": 7, "fixes": {"currency": "INR"}},
    ).json()
    check("replay pauses at side effect", replay["status"] == "paused")
    approved = client.post(f"/api/runs/{replay['run_id']}/approve").json()
    check("approval recovers run", approved["status"] == "success")
    check("no violation after replay",
          client.get(f"/api/runs/{replay['run_id']}/analysis").json()["findings"] == [])

    print("All checks passed.")


if __name__ == "__main__":
    main()
