import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "agentcrash.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_TITLE = "AgentCrash"
APP_VERSION = "3.0.0"

# --- deployment / security options -------------------------------------------
# Local demo: leave these unset. Public deployment: set them.
API_KEY = os.getenv("AGENTCRASH_API_KEY", "").strip()
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("AGENTCRASH_ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]
REDACT_SECRETS = os.getenv("AGENTCRASH_REDACT", "1") == "1"
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
