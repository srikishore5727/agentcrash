"""Read-only tools: order + inventory."""


def find_order(order_id):
    return {
        "order_id": order_id,
        "item": "Laptop stand",
        "amount": 5000,
        "currency": "INR",
    }


def check_inventory(item):
    return {"item": item, "in_stock": True, "warehouse": "BLR"}
