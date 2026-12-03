"""BUGGY order-fulfilment agent for the demo.

    python main.py

It fails. The error appears at charge_card, but the real cause is earlier.
Use AgentCrash to find it.
"""

import pathlib
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = pathlib.Path(__file__).resolve()
DEMO = HERE.parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(DEMO))
sys.path.insert(0, str(REPO / "sdk"))

from agentcrash import AgentCrash, instrument  # noqa: E402
from core import planner  # noqa: E402
from core.tools import billing, catalog, messaging  # noqa: E402

BUG = True


def main():
    ac = AgentCrash(agent_name="OrderAgent-BUGGY",
                    task="Fulfil order 9281: check stock, charge card, email customer")
    run_id = ac.start()
    print(f"AgentCrash run: {run_id}")
    print("Dashboard: http://localhost:8000\n")

    # One instrument() call per tools file. Every public tool is traced
    # and breakpoint-able. Side effects are auto-detected.
    read = instrument(catalog, client=ac, pause=True)
    pay = instrument(billing, client=ac, pause=True)
    msg = instrument(messaging, client=ac, pause=True)

    try:
        print("🤖 Planning...")
        decision = planner.plan("Fulfil order 9281")
        ac.event("reasoning", {"task": decision["task"]}, decision,
                 event_type="reasoning")

        print("🔧 find_order")
        order = read.find_order("9281")

        print("🔧 check_inventory")
        read.check_inventory(order["item"])

        print("🔧 calculate_total")
        total = pay.calculate_total(order["amount"], order["currency"])

        print("🔧 format_confirmation  ← bug is inside this tool")
        email = msg.format_confirmation(total["amount"], total["currency"], buggy=BUG)

        print("🔧 charge_card")
        pay.charge_card(total["amount"], email["currency"], order["order_id"])

        print("🔧 send_email")
        msg.send_email(email["body"], email["currency"])

        ac.finish("success")
        print("\n✅ Agent finished successfully.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        print(f"\n❌ Agent failed: {exc}")
        print("   Open the dashboard → Autopsy to find the real cause.")


if __name__ == "__main__":
    main()
