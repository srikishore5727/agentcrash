"""Connect the existing blog_update agent to AgentCrash WITHOUT editing agent.py.

Run:
    python run_with_agentcrash.py

This file wraps the agent's public tool functions, then calls the original
agent.main(). Your agent code stays exactly as you wrote it.
"""

import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "sdk"))
sys.path.insert(0, str(HERE.parent))

from agentcrash import AgentCrash, instrument  # noqa: E402
import agent as blog_agent  # noqa: E402


def main():
    ac = AgentCrash(
        agent_name="BlogUpdateAgent",
        task="Read engineering RSS feeds and build a daily reading page",
    )
    run_id = ac.start()
    print(f"AgentCrash run: {run_id}  →  http://localhost:8000")

    # Wrap only the real workflow tools. Skip tiny helpers and main itself.
    traced = instrument(
        blog_agent,
        client=ac,
        pause=True,
        skip_names={"main", "clean_text", "get_text", "parse_date"},
    )

    # Replace the module's functions with traced versions.
    # agent.py calls these by name, so it needs no changes.
    for name in ("fetch_feed", "choose_article", "make_reading_brief", "build_html"):
        setattr(blog_agent, name, getattr(traced, name))

    try:
        blog_agent.main()
        output = HERE.parent / "daily_tech_read.html"
        ac.event(
            "write_html",
            {"path": str(output)},
            {"exists": output.exists(), "bytes": output.stat().st_size if output.exists() else 0},
            side_effect=True,
        )
        ac.finish("success")
        print("\n✅ Run finished. Open the dashboard to inspect it.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        raise


if __name__ == "__main__":
    main()
