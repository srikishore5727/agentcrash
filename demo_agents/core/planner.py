"""The 'brain' of the agent: decides the workflow. No external LLM needed."""


def plan(task):
    return {
        "intent": "fulfil_order",
        "task": task,
        "steps": [
            "find_order",
            "check_inventory",
            "calculate_total",
            "format_confirmation",
            "charge_card",
            "send_email",
        ],
    }
