# Contributing to AgentCrash

The project is intentionally small. The fastest way to contribute is to extend one of four seams. There are also two ready-made connection paths for any agent: the local SDK (`backend/app/sdk.py`), the remote HTTP client (`sdk/agentcrash/client.py`) and the language-agnostic ingest protocol (`backend/app/ingest.py`, documented in `docs/INTEGRATIONS.md`).

## 1. Add a contract rule (detection)

Edit `backend/app/analyzer.py`:

```python
def detect_my_rule(events, run):
    return {
        "kind": "my_rule",
        "severity": "warning",      # critical | warning | info
        "step_id": 4,
        "title": "Short explanation",
        "detail": "What was observed and why it matters.",
        "evidence": [
            {"step": 4, "label": "Observed", "key": "field", "value": "...", "ok": False}
        ],
        "confidence": 0.9,
    }
```

Then append it in `analyze_run()` and register it in `CONTRACTS` so the dashboard shows it.

Good first rules: schema drift, stale tool output, missing required field in final answer, PII in tool input, latency spike.

## 2. Add a demo scenario

Edit `backend/app/scenarios.py`. Build a `RunRecorder` and call `rec.step(...)` for each action. Mark external side effects with `side_effect=True` and safe points with `checkpoint=True`, then call `analyzer.analyze_run(run_id)`.

## 3. Add an adapter

Normalise an external trace into the event schema (`run_id`, `step_id`, `tool`, `input`, `output`, `status`, `timestamp`, `duration_ms`) and insert with `db.insert_event()`. The analyzer and dashboard work unchanged.

Priority adapters: LangGraph, CrewAI, OpenAI Agents SDK, OpenTelemetry/OTLP, raw ReAct JSONL.

## 4. Improve recovery

`backend/app/recovery.py` owns checkpoint replay and side-effect policy. Contributions that add idempotency-key providers, dry-run mode, or fork-and-compare are especially welcome. **Never make replay blindly re-execute destructive tools.**

## Frontend

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (set Vite proxy or use built dist via backend)
npm run build
```

The Python server serves `frontend/dist` automatically. Keep components focused:

- `Overview.jsx` — stats, run table, chart, contract list
- `RunDetail.jsx` — timeline, step inspector, autopsy, replay comparison
- `CausalGraph.jsx` — lineage visualisation
- `LiveMonitor.jsx` — running agents, loop alert, kill switch

## Principles

1. Evidence and interpretation stay separate.
2. Deterministic rules first; optional AI explanation never becomes ground truth.
3. Local-first and $0 to run — no mandatory external service.
4. Honest limits in the UI: no claim of arbitrary agent recovery.

## Development workflow

```bash
make install     # pip install backend + dev requirements
make test        # pytest suite in tests/
make smoke       # end-to-end API smoke test
make build       # build the dashboard
make run         # start at http://localhost:8000
```

Open a PR using the template. Please add a test in `tests/` for behaviour changes and update the relevant doc in `docs/`.

Run `make test` and `make smoke` before opening a PR.
