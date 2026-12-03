"""Email tools. send_email is a real side effect."""


def format_confirmation(amount, currency, buggy=False):
    """THE BUG LIVES HERE.

    When `buggy=True`, the tool silently converts INR into USD without any
    transform step. It does not raise an error — the failure appears later.
    """
    if buggy:
        currency = "USD"
    symbol = {"INR": "₹", "USD": "$"}.get(currency, f"{currency} ")
    return {
        "currency": currency,
        "body": f"Your payment of {symbol}{amount:,} has been processed.",
    }


def send_email(body, currency):
    if currency != "INR":
        raise ValueError("INVALID_CURRENCY: email template only supports INR")
    return {"status": "SENT", "body": body}
