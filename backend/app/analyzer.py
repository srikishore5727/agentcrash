"""Deterministic analyzer.

The key design choice: root cause is *verified* against recorded value lineage,
not guessed by an LLM. Evidence is factual; interpretation is labelled.
"""

from . import db

CONTRACTS = [
    {
        "id": "C1",
        "name": "Value lineage integrity",
        "rule": "A field produced by tool N must reach its consumer unchanged, and a step must not emit a different value for a field it received, unless a transform/correction step is recorded.",
        "detects": "Silent context transformation errors (e.g. INR -> USD, in tool calls or inside a step)",
        "kind": "lineage_violation",
    },
    {
        "id": "C2",
        "name": "No-progress loop",
        "rule": "The same tool with the same canonical input repeated 4+ times is a loop.",
        "detects": "Runaway retries, wasted tokens and cost",
        "kind": "loop",
    },
    {
        "id": "C3",
        "name": "Runaway budget",
        "rule": "A run exceeding 30 tool calls or $0.75 is flagged as high risk.",
        "detects": "Uncontrolled autonomous execution",
        "kind": "runaway",
    },
    {
        "id": "C4",
        "name": "Side-effect discipline",
        "rule": "Repeated side-effect tools require an idempotency key or explicit approval before replay.",
        "detects": "Duplicate emails, payments and destructive actions",
        "kind": "side_effect_retry",
    },
    {
        "id": "C5",
        "name": "Stale data",
        "rule": "A value produced by a source older than 30 days must not be consumed by a later tool without a refresh step.",
        "detects": "Cached/stale values silently driving real actions",
        "kind": "stale_data",
    },
]


def canon(value):
    return db.jd(value)


# Common field-name variants used by real agents, normalised for lineage checks.
FIELD_ALIASES = {
    "currency_code": "currency",
    "curr": "currency",
    "ccy": "currency",
    "total_amount": "amount",
    "total": "amount",
    "price": "amount",
    "order_no": "order_id",
    "customer_no": "customer_id",
}


def field_key(key):
    return FIELD_ALIASES.get(str(key).lower(), str(key))


# --------------------------------------------------------------------------- #
# detectors
# --------------------------------------------------------------------------- #
def _value_producers(events):
    producers = {}
    for event in events:
        if event["status"] == "failed":
            continue
        for key, value in (event["output"] or {}).items():
            producers.setdefault(field_key(key), []).append((event["step_id"], value))
    return producers


def _currency_drift(produced, consumed, body):
    """Corroborate a currency mismatch with a currency symbol in generated text."""
    produced = str(produced).upper()
    consumed = str(consumed).upper()
    symbols = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}
    return (
        produced in symbols
        and consumed in symbols
        and produced != consumed
        and symbols[consumed] in body
    )


def _violation(event, key, produced, consumed, source_step, body, in_step):
    corroborated = _currency_drift(produced, consumed, body)
    step = event["step_id"]
    if in_step:
        detail = (
            f"Step {step} ({event['tool']}) received '{key}'={produced!r} and emitted "
            f"'{key}'={consumed!r} without a recorded transform step."
        )
        evidence = [
            {"step": step, "label": f"Step {step} received", "key": key,
             "value": produced, "ok": True},
            {"step": step, "label": f"Step {step} emitted", "key": key,
             "value": consumed, "ok": False},
        ]
        title = f"In-step context transformation: {key} {produced} → {consumed}"
    else:
        detail = (
            f"Step {step} ({event['tool']}) consumed '{key}'={consumed!r}, but step "
            f"{source_step} produced '{key}'={produced!r}. No transform step was recorded."
        )
        evidence = [
            {"step": source_step, "label": f"Step {source_step} produced", "key": key,
             "value": produced, "ok": True},
            {"step": step, "label": f"Step {step} consumed", "key": key,
             "value": consumed, "ok": False},
        ]
        title = f"Context transformation error: {key} {produced} → {consumed}"
    if body and corroborated:
        evidence.append({
            "step": step, "label": "Generated output corroborates drift",
            "key": "generated text", "value": body, "ok": False,
        })
    return {
        "kind": "lineage_violation",
        "severity": "critical",
        "step_id": step,
        "title": title,
        "detail": detail,
        "evidence": evidence,
        "confidence": 0.94 if corroborated else 0.89,
    }


def detect_lineage(events):
    """Find changed fields between steps and inside a single step."""
    producers = _value_producers(events)
    findings, seen = [], set()

    for event in events:
        if event["event_type"] in ("transform", "correction"):
            continue
        step = event["step_id"]
        body = str((event["output"] or {}).get("body", ""))
        inputs = event["input"] or {}
        outputs = event["output"] or {}

        # A) value changed between an earlier producer and this consumer
        for raw_key, consumed in inputs.items():
            key = field_key(raw_key)
            sources = [p for p in producers.get(key, []) if p[0] < step]
            if not sources:
                continue
            source_step, produced = sources[-1]
            if canon(produced) == canon(consumed) or (step, key) in seen:
                continue
            seen.add((step, key))
            findings.append(_violation(event, key, produced, consumed, source_step, body, False))

        # B) a step emitted a different value for a field it received
        for raw_key in set(inputs) & set(outputs):
            key = field_key(raw_key)
            if (step, key) in seen:
                continue
            produced, consumed = inputs[raw_key], outputs[raw_key]
            if canon(produced) == canon(consumed):
                continue
            seen.add((step, key))
            findings.append(_violation(event, key, produced, consumed, step, body, True))

    return findings


def detect_loop(events):
    best_tool, best_input, best_len, first_step = None, None, 0, None
    current_tool = current_input = None
    current_len = 0
    current_first = None

    for event in events:
        signature = (event["tool"], canon(event["input"]))
        if signature == (current_tool, current_input):
            current_len += 1
        else:
            current_tool, current_input = signature
            current_len = 1
            current_first = event["step_id"]
        if current_len > best_len:
            best_len, best_tool, best_input, first_step = (
                current_len, event["tool"], event["input"], current_first,
            )

    if best_len < 4:
        return None
    return {
        "kind": "loop",
        "severity": "critical",
        "step_id": first_step,
        "title": f"Loop detected: {best_tool} repeated {best_len} times",
        "detail": (
            f"Identical input {canon(best_input)} was sent to {best_tool} {best_len} times. "
            "No progress was made between calls."
        ),
        "evidence": [
            {"step": first_step, "label": "First identical call", "key": "input",
             "value": best_input, "ok": False},
            {"step": events[-1]["step_id"], "label": "Latest identical call",
             "key": "input", "value": best_input, "ok": False},
        ],
        "confidence": 0.99,
        "repeat_count": best_len,
    }


def detect_runaway(run, events):
    if len(events) < 30 and (run.get("cost_usd") or 0) < 0.75:
        return None
    return {
        "kind": "runaway",
        "severity": "warning",
        "step_id": events[-1]["step_id"] if events else None,
        "title": "Runaway agent: budget threshold exceeded",
        "detail": f"Run used {len(events)} tool calls and ${run.get('cost_usd', 0):.2f}.",
        "evidence": [
            {"step": len(events), "label": "Tool calls", "key": "calls",
             "value": len(events), "ok": False},
            {"step": len(events), "label": "Estimated cost", "key": "cost_usd",
             "value": run.get("cost_usd", 0), "ok": False},
        ],
        "confidence": 0.95,
    }


def detect_stale(events):
    """Flag values read from an old cache and consumed by later tools."""
    stale_sources = {}
    for event in events:
        output = event["output"] or {}
        age = output.get("age_days")
        is_stale = output.get("stale") is True or (
            isinstance(age, (int, float)) and not isinstance(age, bool) and age > 30
        )
        if not is_stale:
            continue
        for key, value in output.items():
            if key in ("age_days", "stale"):
                continue
            stale_sources.setdefault(field_key(key), []).append(
                (event["step_id"], age, value)
            )

    findings, seen = [], set()
    for event in events:
        if event["step_id"] in seen:
            continue
        for raw_key in (event["input"] or {}):
            key = field_key(raw_key)
            sources = [s for s in stale_sources.get(key, []) if s[0] < event["step_id"]]
            if not sources:
                continue
            source_step, age, value = sources[-1]
            seen.add(event["step_id"])
            findings.append({
                "kind": "stale_data",
                "severity": "critical",
                "step_id": event["step_id"],
                "title": f"Stale data used: {key} from {age}-day-old source",
                "detail": (
                    f"Step {event['step_id']} ({event['tool']}) consumed '{key}' from "
                    f"step {source_step}, whose source is {age} days old. No refresh step "
                    "was recorded before the value was used."
                ),
                "evidence": [
                    {"step": source_step, "label": f"Stale source ({age} days old)",
                     "key": key, "value": value, "ok": False},
                    {"step": event["step_id"], "label": "Consumed by",
                     "key": key, "value": (event["input"] or {})[raw_key], "ok": False},
                ],
                "confidence": 0.9,
            })
            break
    return findings


def detect_unexplained_failure(run, events, findings):
    """Fallback ONLY for runs that actually failed.

    A successful agent may recover from a tool error (e.g. a dead RSS feed).
    We record that error in the timeline, but do NOT call it a root cause.
    """
    if run.get("status") not in ("failed", "terminated"):
        return None
    if any(f["severity"] == "critical" for f in findings):
        return None
    failure = next((e for e in reversed(events) if e["status"] == "failed"), None)
    if not failure:
        return None
    return {
        "kind": "unexplained_failure",
        "severity": "warning",
        "step_id": failure["step_id"],
        "title": f"Failure surfaced at step {failure['step_id']} ({failure['tool']})",
        "detail": (
            "No deterministic contract violation was found in this trace. "
            "Inspect this step and its upstream context; a domain-specific contract may be needed."
        ),
        "evidence": [
            {"step": failure["step_id"], "label": "Error recorded", "key": "error",
             "value": failure.get("error") or run.get("error"), "ok": False},
        ],
        "confidence": 0.0,
    }


# --------------------------------------------------------------------------- #
# orchestration
# --------------------------------------------------------------------------- #
def analyze_run(run_id):
    run = db.get_run(run_id)
    if not run:
        return None
    events = db.list_events(run_id)
    findings = detect_lineage(events)
    findings.extend(detect_stale(events))
    loop = detect_loop(events)
    if loop:
        findings.append(loop)
    runaway = detect_runaway(run, events)
    if runaway:
        findings.append(runaway)
    unexplained = detect_unexplained_failure(run, events, findings)
    if unexplained:
        findings.append(unexplained)

    failure_step = next(
        (e["step_id"] for e in reversed(events) if e["status"] == "failed"), None
    )
    critical = [f for f in findings if f["severity"] == "critical"]
    candidate = None
    if critical:
        if failure_step:
            before = [f for f in critical if f["step_id"] < failure_step]
            candidate = before[0] if before else critical[0]
        else:
            candidate = critical[0]
    elif unexplained:
        candidate = unexplained

    root_cause = None
    if candidate:
        root_cause = {
            "step": candidate["step_id"],
            "summary": candidate["title"],
            "confidence": candidate["confidence"],
        }
    elif failure_step and run.get("status") in ("failed", "terminated"):
        root_cause = {
            "step": failure_step,
            "summary": "No deterministic violation found — inspect this step manually.",
            "confidence": 0.0,
        }

    db.clear_findings(run_id)
    for finding in findings:
        db.insert_finding(
            run_id, finding["kind"], finding["severity"], finding["step_id"],
            finding["title"], finding["detail"], finding["evidence"],
            finding["confidence"],
        )
    db.update_run(run_id, **{
        "root_cause_step": root_cause["step"] if root_cause else None,
        "root_cause_summary": root_cause["summary"] if root_cause else None,
        "root_cause_confidence": root_cause["confidence"] if root_cause else None,
    })
    return get_analysis(run_id)


def build_causal_graph(run_id, root_step=None):
    events = db.list_events(run_id)
    producers = _value_producers(events)

    nodes = []
    for event in events:
        step = event["step_id"]
        nodes.append({
            "step": step,
            "tool": event["tool"],
            "status": event["status"],
            "diverged": step == root_step,
            "failed": event["status"] == "failed",
            "side_effect": event["side_effect"],
            "checkpoint": event["checkpoint"],
        })

    edges = []
    for event in events:
        step = event["step_id"]
        for key, consumed in (event["input"] or {}).items():
            sources = [p for p in producers.get(key, []) if p[0] < step]
            if not sources:
                continue
            source_step, produced = sources[-1]
            edges.append({
                "from": source_step,
                "to": step,
                "kind": "lineage",
                "label": f"{key}: {canon(produced)}",
                "violated": canon(produced) != canon(consumed),
            })
        if step > 1:
            edges.append({"from": step - 1, "to": step, "kind": "sequence", "label": ""})

    failure_step = next(
        (e["step_id"] for e in reversed(events) if e["status"] == "failed"), None
    )
    highlight = []
    if root_step and failure_step and root_step <= failure_step:
        highlight = list(range(root_step, failure_step + 1))

    return {
        "nodes": nodes,
        "edges": edges,
        "highlight": highlight,
        "root_step": root_step,
        "failure_step": failure_step,
    }


def get_analysis(run_id):
    run = db.get_run(run_id)
    if not run:
        return None
    findings = db.list_findings(run_id)
    return {
        "run": run,
        "findings": findings,
        "causal_graph": build_causal_graph(run_id, run.get("root_cause_step")),
        "root_cause": {
            "step": run.get("root_cause_step"),
            "summary": run.get("root_cause_summary"),
            "confidence": run.get("root_cause_confidence"),
        },
        "contracts": CONTRACTS,
        "evidence_note": (
            "Trace data (tool calls, inputs, outputs, timestamps) is factual. "
            "Root cause is a hypothesis verified by deterministic contracts, "
            "not an LLM judgment."
        ),
    }
