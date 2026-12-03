"""CLEAN order-fulfilment agent — same workflow, no injected bug.

    python main.py

All steps should succeed with zero findings in AgentCrash.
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

BUG = False


def main():
    ac = AgentCrash(agent_name="OrderAgent-CLEAN",
                    task="Fulfil order 9281: check stock, charge card, email customer")
    run_id = ac.start()
    print(f"AgentCrash run: {run_id}")
    print("Dashboard: http://localhost:8000\n")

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
        print("🔧 format_confirmation")
        email = msg.format_confirmation(total["amount"], total["currency"], buggy=BUG)
        print("🔧 charge_card")
        pay.charge_card(total["amount"], email["currency"], order["order_id"])
        print("🔧 send_email")
        msg.send_email(email["body"], email["currency"])

        ac.finish("success")
        print("\n✅ Agent finished successfully — no findings.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        print(f"\n❌ Unexpected failure: {exc}")


if __name__ == "__main__":
    main()
