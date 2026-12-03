from datetime import datetime
from pathlib import Path


def calculator(expression: str):
    """Calculate a mathematical expression."""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"


def get_current_time():
    """Get the current local time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def read_file(filename: str):
    """Read a text file from the current project directory."""
    try:
        path = Path(filename)
        if not path.exists():
            return f"File '{filename}' does not exist."
        if not path.is_file():
            return f"'{filename}' is not a file."
        return path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Could not read file: {e}"
