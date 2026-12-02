import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT / "backend", ROOT / "sdk"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app import db, scenarios  # noqa: E402


@pytest.fixture(autouse=True, scope="session")
def seeded_database():
    """CI checkouts have no SQLite file — create one and seed demo runs."""
    db.init_db()
    scenarios.seed_demo_data()
    yield
