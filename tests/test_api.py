"""API-level tests for the core debugging loop."""

from fastapi.testclient import TestClient

from app import main


def client():
    return TestClient(main.app)


def test_health():
    data = client().get("/api/health").json()
    assert data["ok"] is True
    assert data["app"] == "AgentCrash"
    assert data["cost"] == "$0"


def test_overview_has_seed_data():
    data = client().get("/api/overview").json()
    assert data["total_runs"] >= 4
    assert len(data["contracts"]) >= 5
    assert data["critical_errors"] >= 1


def test_failure_is_diagnosed_at_root_cause():
    c = client()
    run_id = c.post("/api/demo/failure").json()["run_id"]
    analysis = c.get(f"/api/runs/{run_id}/analysis").json()
    assert analysis["root_cause"]["step"] == 7
    assert analysis["root_cause"]["confidence"] == 0.94
    assert analysis["findings"][0]["kind"] == "lineage_violation"
    assert analysis["causal_graph"]["highlight"] == [7, 8]


def test_replay_is_gated_then_recovers():
    c = client()
    run_id = c.post("/api/demo/failure").json()["run_id"]
    replay = c.post(
        f"/api/runs/{run_id}/replay",
        json={"from_step": 7, "fixes": {"currency": "INR"}},
    ).json()
    assert replay["status"] == "paused"
    approved = c.post(f"/api/runs/{replay['run_id']}/approve").json()
    assert approved["status"] == "success"
    assert c.get(f"/api/runs/{replay['run_id']}/analysis").json()["findings"] == []


def test_ingest_and_redaction():
    c = client()
    run_id = c.post("/api/ingest/start", json={"agent_name": "TestAgent"}).json()["run_id"]
    c.post("/api/ingest/event", json={
        "run_id": run_id, "step_id": 1, "tool": "call",
        "input": {"api_key": "SECRET_X", "q": "hello"},
        "output": {"password": "SECRET_Y", "ok": True},
        "cost_usd": 0.0123,
        "cost_source": "measured",
    })
    c.post("/api/ingest/finish", json={"run_id": run_id, "status": "success"})
    event = c.get(f"/api/runs/{run_id}/events").json()[0]
    assert event["input"]["api_key"] == "***REDACTED***"
    assert event["output"]["password"] == "***REDACTED***"
    assert event["input"]["q"] == "hello"
    assert event["cost_usd"] == 0.0123
    assert event["cost_source"] == "measured"
    assert client().get("/api/overview").json()["measured_cost_usd"] >= 0.0123


def test_optional_api_key(monkeypatch):
    c = client()
    monkeypatch.setattr(main, "API_KEY", "test-key")
    assert c.get("/api/health").status_code == 200
    assert c.get("/api/overview").status_code == 401
    assert c.get("/api/overview", headers={"X-API-Key": "test-key"}).status_code == 200
    monkeypatch.setattr(main, "API_KEY", "")
