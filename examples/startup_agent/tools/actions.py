"""Example of a startup agent's 'action' tools in another file."""


def write_summary(content):
    return {"summary": content[:120].replace("\n", " ")}


def send_report(summary, to):
    # A real side effect — AgentCrash gates this on replay.
    return {"status": "SENT", "to": to, "summary": summary}
