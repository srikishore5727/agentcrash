"""An external agent that demonstrates remote breakpoints.

    python examples/debug_me_agent.py

Set a breakpoint in the dashboard (Remote debugger → Steps: 1) BEFORE running.
The agent will pause. Edit its input in the browser and click Continue.
"""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ac = AgentCrash(agent_name="DebugMeAgent", task="Check order and email customer")
    run_id = ac.start()
    print(f"Run: {run_id}")
    print("Dashboard: http://localhost:8000")

    @ac.traced(pause=True)
    def search_order(order_id, currency):
        return {"order_id": order_id, "amount": 5000, "currency": currency}

    @ac.traced(pause=True, side_effect=True)
    def send_email(body, currency):
        if currency != "INR":
            raise ValueError("INVALID_CURRENCY: expected INR, got USD")
        return {"status": "SENT", "body": body}

    try:
        order = search_order("9281", "INR")
        email_body = f"Refund {order['currency']} {order['amount']}"
        send_email(email_body, "INR")
        ac.finish("success")
        print("Agent finished successfully.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        print(f"Agent failed: {exc}")

    print(ac.analysis()["root_cause"]["summary"])


if __name__ == "__main__":
    main()
