"""A generic multi-file agent — no refund demo, no special cases.

This is what a startup's agent looks like: tools live in several files.
AgentCrash wraps every public tool in those files with ONE call.
"""

import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash, instrument  # noqa: E402
from tools import actions, discovery  # noqa: E402


def main():
    ac = AgentCrash(
        agent_name="StartupAgent",
        task="Find the refund guide, summarise it and email the team",
    )
    run_id = ac.start()
    print(f"Run: {run_id}  →  http://localhost:8000")

    # ONE line per file. Every public function becomes traced + breakpoint-able.
    read = instrument(discovery, client=ac, pause=True)
    # send_report is detected automatically as a side effect (name contains "send").
    act = instrument(actions, client=ac, pause=True)

    try:
        # The agent's normal flow — unchanged.
        found = read.search_docs("refund")
        document = read.read_doc(found["docs"][0])
        summary = act.write_summary(document["content"])
        act.send_report(summary["summary"], "team@example.com")

        ac.finish("success")
        print("Agent finished. Open the dashboard to inspect the trace.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        raise


if __name__ == "__main__":
    main()
