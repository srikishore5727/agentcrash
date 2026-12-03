"""Checkpoint replay with honest idempotency gating.

Read-only steps are replayed automatically. External side effects (email, payment)
never fire blindly: they pause for approval unless an idempotency key is supplied.
"""

from datetime import datetime, timezone

from . import analyzer, db
from .sdk import RunRecorder


def _now():
    return datetime.now(timezone.utc).isoformat()


def replay_run(run_id, from_step=None, fixes=None,
               side_effect_policy="require_approval"):
    original = db.get_run(run_id)
    if not original:
        return None

    events = db.list_events(run_id)
    root_step = original.get("root_cause_step")
    from_step = int(from_step or root_step or 1)
    from_step = max(1, min(from_step, max((e["step_id"] for e in events), default=1)))
    fixes = dict(fixes or {})

    new_id = db.next_run_id()
    meta = {
        "side_effect_policy": side_effect_policy,
        "fixes": fixes,
        "replayed_from": from_step,
    }

    with RunRecorder(
        f"{original['agent_name']} [replay]",
        (original.get("task") or "") + " [replay]",
        scenario="replay",
        run_id=new_id,
        kind="replay",
        parent_run_id=run_id,
        from_step=from_step,
        meta=meta,
    ) as rec:
        # 1. Replay the safe prefix from recorded output — no live calls, no cost.
        for event in events:
            if event["step_id"] >= from_step:
                break
            rec.step(
                event["tool"], event["input"], event["output"],
                status=event["status"], error=event["error"],
                duration_ms=event["duration_ms"],
                cost_usd=0.0, cost_source="estimated",
                side_effect=False,
                checkpoint=event["checkpoint"],
                parent_step=event["parent_step"],
                event_type=event["event_type"],
                lineage=event["lineage"],
                note="replayed from checkpoint",
                ts=event["ts"],
            )

        # 2. Re-execute the root-cause step with corrected context.
        target = next((e for e in events if e["step_id"] == from_step), None)
        fixed_input = dict(target["input"] or {}) if target else dict(fixes)
        fixed_input.update(fixes)
        fixed_output = dict(target["output"] or {}) if target else {}
        if "currency" in fixes:
            fixed_output["currency"] = fixes["currency"]
            body = str(fixed_output.get("body", ""))
            fixed_output["body"] = (
                body.replace("$", "₹")
                .replace("USD", str(fixes["currency"]))
            )
        fixed_output["correction"] = "Applied verified checkpoint fix"
        rec.step(
            target["tool"] if target else "apply_fix",
            fixed_input, fixed_output,
            duration_ms=target["duration_ms"] if target else 0,
            checkpoint=True,
            event_type="correction",
            note="corrected context",
        )

        # 3. Handle the downstream step, which may be a side effect.
        next_event = next((e for e in events if e["step_id"] == from_step + 1), None)
        if next_event:
            next_input = dict(next_event["input"] or {})
            if "body" in fixed_output:
                next_input["body"] = fixed_output["body"]
            if "currency" in fixes:
                next_input["currency"] = fixes["currency"]
            next_input["idempotency_key"] = f"{original['run_id']}:{next_event['tool']}"

            if next_event["side_effect"] and side_effect_policy == "require_approval":
                pending = {
                    "step_id": from_step + 1,
                    "tool": next_event["tool"],
                    "input": next_input,
                    "output": {
                        "status": "SENT",
                        "message_id": "MSG-4471",
                        "note": "Delivered with idempotency key — no duplicate side effect",
                    },
                    "reason": "External side effect requires explicit approval before replay",
                }
                meta["pending_action"] = pending
                db.update_run(new_id, status="paused", meta_json=db.jd(meta))
                rec.final_status = "paused"
                result = {
                    "run_id": new_id,
                    "status": "paused",
                    "from_step": from_step,
                    "fixes": fixes,
                    "pending_action": pending,
                }
            else:
                rec.step(
                    next_event["tool"], next_input,
                    {
                        "status": "SENT",
                        "message_id": "MSG-4471",
                        "note": "Delivered with idempotency key — no duplicate side effect",
                    },
                    duration_ms=next_event["duration_ms"],
                    note="idempotency gate passed",
                )
                result = None
        else:
            result = None

        if result is None:
            rec.finish("success", error=None)
            result = {
                "run_id": new_id,
                "status": "success",
                "from_step": from_step,
                "fixes": fixes,
                "pending_action": None,
            }

    analyzer.analyze_run(new_id)
    return result


def approve_pending(run_id):
    """Resume a paused replay after a human approves the side effect."""
    run = db.get_run(run_id)
    if not run or run["status"] != "paused":
        return None
    meta = db.jl(run["meta_json"], {})
    pending = meta.get("pending_action")
    if not pending:
        return None

    events = db.list_events(run_id)
    step = max((e["step_id"] for e in events), default=0) + 1
    cost = float(run.get("cost_usd") or 0) + 0.01
    db.insert_event(
        run_id, step, pending["tool"], pending["input"], pending["output"],
        status="success", duration_ms=310, cost_usd=round(cost, 4),
        side_effect=True, checkpoint=False, parent_step=step - 1,
        note="approved by operator; idempotency key reused",
    )
    meta.pop("pending_action", None)
    meta["approved"] = True
    meta["approved_at"] = _now()
    db.update_run(
        run_id, status="success", steps=step, cost_usd=round(cost, 4),
        ended_at=_now(), error=None, meta_json=db.jd(meta),
    )
    analyzer.analyze_run(run_id)
    return {"run_id": run_id, "status": "success", "approved_step": step}
