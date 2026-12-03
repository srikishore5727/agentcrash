"""Example of a startup agent's 'read' tools in a separate file."""


def search_docs(query):
    return {"query": query, "docs": ["guide.txt", "policy.txt"]}


def read_doc(filename):
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs" / filename
    if not path.exists():
        return f"Missing file: {filename}"
    return {"filename": filename, "content": path.read_text(encoding="utf-8")}
