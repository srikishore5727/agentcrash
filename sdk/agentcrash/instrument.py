"""Auto-wrap every tool in a module or object with AgentCrash tracing.

For multi-file agents you don't decorate functions one by one:

    import my_agent.tools as tools
    t = instrument(tools, client=ac, pause=True)
    result = t.search("...")     # recorded, breakpoint-able

Works with modules, classes and plain objects.
"""

import inspect
from types import SimpleNamespace


def instrument(target, client, prefix="", pause=True,
               side_effect_names=None, skip_names=None):
    """Return a namespace of traced callables from `target`.

    `client` is an AgentCrash instance with an active run.
    Only functions defined in the target module are wrapped (imports skipped).
    """
    if client is None or not getattr(client, "run_id", None):
        raise ValueError("Start an AgentCrash run before instrumenting tools")

    side_effect_names = set(side_effect_names or ())
    skip_names = set(skip_names or ())
    wrapped = {}

    if inspect.ismodule(target):
        candidates = [
            (name, fn)
            for name, fn in inspect.getmembers(target, inspect.isfunction)
            if not name.startswith("_")
            and getattr(fn, "__module__", None) == target.__name__
        ]
    else:
        candidates = [
            (name, fn)
            for name, fn in inspect.getmembers(target, callable)
            if not name.startswith("_")
        ]

    for name, fn in candidates:
        if name in skip_names:
            continue
        wrapped[name] = client.traced(
            fn,
            tool=f"{prefix}{name}",
            pause=pause,
            side_effect=name in side_effect_names,
        )

    if not wrapped:
        raise ValueError(f"No public callables found in {target!r}")

    return SimpleNamespace(**wrapped)
