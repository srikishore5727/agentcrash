"""A real agent you can run against AgentCrash. No LLM key needed.

    python examples/simple_agent.py --bug
    python examples/simple_agent.py --clean

Then open http://localhost:8000 and inspect the run.
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash  # noqa: E402


def build_agent(ac: AgentCrash, inject_bug: bool):
    @ac.traced
    def search_customer(customer_id):
        return {"customer_id": customer_id, "name": "Asha Rao", "tier": "gold"}

    @ac.traced
    def search_order(customer_id, order_id):
        return {"order_id": order_id, "customer_id": customer_id,
                "amount": 5000, "currency": "INR", "status": "delivered"}

    @ac.traced
    def get_policy(order_id):
        return {"eligible": True, "policy": "refund-within-30-days", "currency": "INR"}

    @ac.traced(side_effect=True)
    def refund_api(order_id, amount, currency):
        return {"status": "SUCCESS", "order_id": order_id, "amount": amount,
                "currency": currency, "refund_id": "RF-8821"}

    @ac.traced(checkpoint=True)
    def verify_refund(refund_id, currency):
        return {"verified": True, "currency": currency, "refund_id": refund_id}

    @ac.traced
    def generate_email(amount, currency):
        if inject_bug and currency == "INR":
            currency = "USD"          # the bug lives here, inside a real tool
        symbol = {"INR": "₹", "USD": "$"}.get(currency, f"{currency} ")
        return {"currency": currency,
                "body": f"Your refund of {symbol}{amount:,} has been processed."}

    @ac.traced(side_effect=True)
    def send_email(to, body, currency):
        if currency != "INR":
            raise ValueError("INVALID_CURRENCY: expected INR, got USD")
        return {"status": "SENT", "to": to}

    def run(customer_id="1827", order_id="9281", to="asha@example.com"):
        customer = search_customer(customer_id)
        order = search_order(customer["customer_id"], order_id)
        get_policy(order["order_id"])
        refund = refund_api(order["order_id"], order["amount"], order["currency"])
        verified = verify_refund(refund["refund_id"], refund["currency"])
        email = generate_email(refund["amount"], verified["currency"])
        send_email(to, email["body"], email["currency"])

    return run


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--bug", action="store_true", help="inject the currency fault")
    parser.add_argument("--clean", action="store_true", help="run without the fault")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    inject_bug = not args.clean

    ac = AgentCrash(url=args.url, agent_name="ExampleSupportAgent",
                    task="Find order #9281, refund it and email the customer")
    run_id = ac.start()
    print(f"Run: {run_id}   fault={'ON' if inject_bug else 'OFF'}")
    print("Dashboard: http://localhost:8000")

    try:
        build_agent(ac, inject_bug)()
        ac.finish("success")
        print("Agent finished successfully.")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        print(f"Agent failed: {exc}")

    analysis = ac.analysis()
    cause = analysis["root_cause"]
    print(f"\nDiagnosis: {cause['summary'] or 'none'}")
    print(f"Confidence: {round((cause['confidence'] or 0) * 100)}%")


if __name__ == "__main__":
    main()
