"""DEMO AGENT 2 — Travel booking agent (real industry-style problem).

    python examples/travel_agent.py --loop
    python examples/travel_agent.py --clean

Problem it solves: find a flight, check the price, book it, email the ticket.
Bug we inject: it calls search_flights again and again with the SAME input
because it ignores the result. This wastes money on repeated API calls.
What AgentCrash does: Contract C2 detects the no-progress loop and shows
the wasted calls, even though the task finally succeeds.
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash  # noqa: E402


def build_agent(ac: AgentCrash, do_loop: bool):
    @ac.traced
    def plan_trip(destination, date):
        return {"destination": destination, "date": date, "goal": "book cheapest flight"}

    @ac.traced
    def search_flights(destination, date):
        # Always the same result — the agent should use it, not repeat the call.
        return {"flights": [{"id": "AI-421", "price": 4800, "currency": "INR"}],
                "destination": destination, "date": date}

    @ac.traced
    def check_price(flight_id, price, currency):
        return {"flight_id": flight_id, "price": price, "currency": currency,
                "within_budget": True}

    @ac.traced(side_effect=True)
    def book_flight(flight_id, price, currency):
        return {"status": "BOOKED", "pnr": "PNR-7781",
                "flight_id": flight_id, "price": price, "currency": currency}

    @ac.traced(side_effect=True)
    def send_ticket(to, pnr):
        return {"status": "SENT", "to": to, "pnr": pnr}

    def run(destination="Delhi", date="2026-12-20", to="asha@example.com"):
        trip = plan_trip(destination, date)
        # The bug: repeat the identical search instead of using the first result.
        repeats = 6 if do_loop else 1
        for _ in range(repeats):
            flights = search_flights(trip["destination"], trip["date"])
        flight = flights["flights"][0]
        price = check_price(flight["id"], flight["price"], flight["currency"])
        booking = book_flight(flight["id"], price["price"], price["currency"])
        send_ticket(to, booking["pnr"])

    return run


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    do_loop = not args.clean

    ac = AgentCrash(url=args.url, agent_name="TravelAgent",
                    task="Find and book a flight to Delhi and email the ticket")
    run_id = ac.start()
    print(f"Run: {run_id}   loop_bug={'ON' if do_loop else 'OFF'}")
    print("Dashboard: http://localhost:8000")

    try:
        build_agent(ac, do_loop)()
        ac.finish("success")
        print("Agent finished successfully (task succeeded).")
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        print(f"Agent failed: {exc}")

    analysis = ac.analysis()
    print(f"Findings: {len(analysis['findings'])}")
    for finding in analysis["findings"]:
        print(f"  [{finding['severity'].upper()}] {finding['title']}")


if __name__ == "__main__":
    main()
