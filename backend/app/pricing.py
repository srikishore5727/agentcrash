"""Optional token-cost helpers for real agent integrations.

These defaults are approximate USD per 1M tokens and are meant as a starting
point only. Always pass your provider's current prices via `prices=` for
accurate reporting, or simply pass the cost from the provider's usage object
straight into the recorder.
"""

DEFAULT_PRICES = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4.1-mini": {"input": 0.40, "output": 1.60},
    "gpt-4.1": {"input": 2.00, "output": 8.00},
    "claude-3-5-haiku": {"input": 0.80, "output": 4.00},
    "claude-sonnet-4": {"input": 3.00, "output": 15.00},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
}


def price_usage(model, prompt_tokens=0, completion_tokens=0, prices=None):
    """Return cost in USD for a model call.

    `prices` can be {"model": {"input": <usd per 1M>, "output": <usd per 1M>}}.
    Returns 0.0 for unknown models rather than inventing a number.
    """
    table = prices or DEFAULT_PRICES
    rate = table.get(model)
    if not rate:
        return 0.0
    return round(
        (float(prompt_tokens or 0) / 1_000_000) * rate.get("input", 0)
        + (float(completion_tokens or 0) / 1_000_000) * rate.get("output", 0),
        6,
    )
