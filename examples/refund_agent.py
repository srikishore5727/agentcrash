"""DEMO AGENT 1 — Refund & email agent (real business problem).

    python examples/refund_agent.py --bug
    python examples/refund_agent.py --clean

Problem it solves: process a customer refund and email confirmation.
Bug we inject: generate_email silently converts INR into USD.
What AgentCrash does: catches the bug at step 6, not at the email failure.
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash  # noqa: E402


def build_agent(ac: AgentCrash, inject_bug: bool):
    # ---- TOOL 1: read customer ------------------------------------------------
    @ac.traced
    def search_customer(customer_id):
        return {"customer_id": customer_id, "name": "Asha Rao", "tier": "gold"}

    # ---- TOOL 2: read order ---------------------------------------------------
    @ac.traced
    def search_order(order_id):
        return {"order_id": order_id, "amount": 5000, "currency": "INR"}

    # ---- TOOL 3: check business rule -----------------------------------------
    @ac.traced
    def get_policy(order_id):
        return {"eligible": True, "policy": "refund-within-30-days", "currency": "INR"}

    # ---- TOOL 4: external action! mark side_effect ----------------------------
    @ac.traced(side_effect=True)
    def refund_api(order_id, amount, currency):
        return {"status": "SUCCESS", "refund_id": "RF-8821",
                "amount": amount, "currency": currency}

    # ---- TOOL 5: safe point. mark checkpoint so we can replay from here -------
    @ac.traced(checkpoint=True)
    def verify_refund(refund_id, currency):
        return {"verified": True, "refund_id": refund_id, "currency": currency}

    # ---- TOOL 6: THE BUG LIVES HERE ------------------------------------------
    @ac.traced
    def generate_email(amount, currency):
        if inject_bug and currency == "INR":
            currency = "USD"          # silent mistake, no error raised here
        symbol = {"INR": "₹", "USD": "$"}.get(currency, f"{currency} ")
        return {"currency": currency,
                "body": f"Your refund of {symbol}{amount:,} has been processed."}

    # ---- TOOL 7: external action! this one finally throws the error ----------
    @ac.traced(side_effect=True)
    def send_email(to, body, currency):
        if currency != "INR":
            raise ValueError("INVALID_CURRENCY: expected INR, got USD")
        return {"status": "SENT", "to": to}

    def run(customer_id="1827", order_id="9281", to="asha@example.com"):
        search_customer(customer_id)
        order = search_order(order_id)
        get_policy(order_id)
        refund = refund_api(order_id, order["amount"], order["currency"])
        verified = verify_refund(refund["refund_id"], refund["currency"])
        email = generate_email(refund["amount"], verified["currency"])
        send_email(to, email["body"], email["currency"])

    return run


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--bug", action="store_true")
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    inject_bug = not args.clean

    ac = AgentCrash(url=args.url, agent_name="RefundAgent",
                    task="Process refund for order 9281 and email the customer")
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

    cause = ac.analysis()["root_cause"]
    print(f"Diagnosis: {cause['summary'] or 'none'}")
    print(f"Confidence: {round((cause['confidence'] or 0) * 100)}%")


if __name__ == "__main__":
    main()
