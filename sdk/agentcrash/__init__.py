"""AgentCrash SDK — public import surface.

    pip install -e ./sdk
    from agentcrash import RunRecorder, traced
"""

import sys
from pathlib import Path

_REPO_BACKEND = Path(__file__).resolve().parents[2] / "backend"
if str(_REPO_BACKEND) not in sys.path:
    sys.path.insert(0, str(_REPO_BACKEND))

from app.sdk import RunRecorder, current_recorder, traced  # noqa: E402
from app import analyzer, db  # noqa: E402
from app.pricing import DEFAULT_PRICES, price_usage  # noqa: E402

from .client import AgentCrash, AgentCrashError  # noqa: E402
from .instrument import instrument, instrument_tree  # noqa: E402

__version__ = "3.0.0"
__all__ = [
    "RunRecorder", "traced", "current_recorder", "AgentCrash", "AgentCrashError",
    "instrument", "instrument_tree", "analyzer", "db", "price_usage", "DEFAULT_PRICES",
]
