"""Payment tools. charge_card is a real side effect."""


def calculate_total(amount, currency):
    return {"amount": amount, "currency": currency, "tax": 0}


def charge_card(amount, currency, order_id):
    # The payment gateway only accepts the order's own currency.
    if currency != "INR":
        raise ValueError(
            f"INVALID_CURRENCY: gateway expects INR, got {currency} for order {order_id}"
        )
    return {"status": "CHARGED", "txn": "TXN-1001", "amount": amount}
