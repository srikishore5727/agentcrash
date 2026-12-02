"""Start AgentCrash: API + built dashboard on http://localhost:8000"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn  # noqa: E402

from app.config import APP_VERSION, HOST, PORT  # noqa: E402

if __name__ == "__main__":
    print(f"\n  AgentCrash {APP_VERSION}  ->  http://localhost:{PORT}\n")
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=False)
