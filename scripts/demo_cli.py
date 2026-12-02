"""Print the judge-facing demo story and seed the database."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import db, scenarios  # noqa: E402

STORY = """
┌──────────────────────────────────────────────────────────────┐
│  AGENTCRASH 3.0  ·  DEMO SEQUENCE                           │
└──────────────────────────────────────────────────────────────┘

  1. Open  http://localhost:8000
  2. AGENT LAB -> RUN LIVE AGENT -> real tools execute, step by step
  3. Diagnosis: in-step currency transformation INR -> USD at step 7
  4. Open FULL AUTOPSY -> evidence chain, causal graph
  5. REPLAY FROM STEP 7 -> paused at idempotency gate
  6. APPROVE & RESUME -> email sent, recovery successful
  7. LIVE MONITOR -> START LOOP -> STOP AGENT -> kill switch
  8. YOUR AGENT: see docs/INTEGRATIONS.md (SDK, remote client, HTTP ingest)

  Tagline: Debug AI agents like you debug software.
"""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    db.init_db()
    scenarios.seed_demo_data()
    print(STORY)
    print("Seeded runs:")
    for run in db.list_runs(limit=10):
        print(f"  {run['run_id']:>10}  {run['agent_name']:<20} {run['status']:<11} "
              f"steps={run['steps']:<3} cause={run.get('root_cause_step')}")


if __name__ == "__main__":
    main()
