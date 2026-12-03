"""Auto-wrap every tool in any module, object or package.

You don't decorate functions one by one and you don't declare which tools are
"side effects". AgentCrash detects that from the tool name so the same code
works for any agent.

    import my_agent.tools as tools
    t = instrument(tools, client=ac, pause=True)
    t.search("...")     # traced + breakpoint-able
"""

import importlib
import inspect
import pkgutil
from types import SimpleNamespace

# Names containing these words are treated as external side effects.
# Replay will pause before them for approval. Override with side_effect_names.
SIDE_EFFECT_WORDS = (
    "send", "email", "mail", "charge", "pay", "payment", "refund", "order",
    "book", "purchase", "checkout", "transfer", "write", "save", "update",
    "delete", "remove", "insert", "commit", "create", "post", "publish",
    "push", "submit", "execute", "run_command", "deploy",
)


def _is_side_effect(name):
    lowered = str(name).lower()
    return any(word in lowered for word in SIDE_EFFECT_WORDS)


def instrument(target, client, prefix="", pause=True,
               side_effect_names=None, skip_names=None, auto_side_effects=True):
    """Return a namespace of traced callables from `target`.

    Works on modules, classes and objects. Only functions defined in the
    target module are wrapped (imports are skipped).
    """
    if client is None or not getattr(client, "run_id", None):
        raise ValueError("Start an AgentCrash run before instrumenting tools")

    explicit_effects = set(side_effect_names or ())
    skip_names = set(skip_names or ())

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

    if not candidates:
        raise ValueError(f"No public callables found in {target!r}")

    effects = set(explicit_effects)
    if auto_side_effects:
        effects |= {name for name, _ in candidates if _is_side_effect(name)}

    wrapped = {}
    for name, fn in candidates:
        if name in skip_names:
            continue
        wrapped[name] = client.traced(
            fn,
            tool=f"{prefix}{name}",
            pause=pause,
            side_effect=name in effects,
        )

    return SimpleNamespace(**wrapped)


def instrument_tree(package, client, pause=True, prefix="", skip_modules=None):
    """Wrap every tool module in a package. Returns {module_name: namespace}."""
    skip_modules = set(skip_modules or ())
    result = {}
    for info in pkgutil.iter_modules(package.__path__):
        if info.name.startswith("_") or info.name in skip_modules:
            continue
        module = importlib.import_module(f"{package.__name__}.{info.name}")
        try:
            result[info.name] = instrument(
                module, client, prefix=prefix, pause=pause
            )
        except ValueError:
            continue
    return result
