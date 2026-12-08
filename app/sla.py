"""Continuous SLA clocks with per-ticket policy snapshots."""

import json
from functools import lru_cache
from pathlib import Path


URGENCY_NAMES = {"MORE_HIGH": "最紧急", "HIGH": "高", "MEDIUM": "中", "LOW": "低"}


@lru_cache(maxsize=1)
def load_policy():
    policy = json.loads(Path(__file__).with_name("sla-policy.json").read_text(encoding="utf-8"))
    if set(policy) != set(URGENCY_NAMES):
        raise ValueError("SLA policy must define all four urgency levels")
    for limits in policy.values():
        if set(limits) != {"response_minutes", "resolution_hours"} or any(
            type(value) is not int or value <= 0 for value in limits.values()
        ):
            raise ValueError("SLA limits must be positive integer minutes and hours")
    return policy


def create_sla(connection, ticket_id, urgency, now):
    limits = load_policy()[urgency]
    connection.execute(
        """INSERT INTO ticket_sla (ticket_id, response_seconds, resolution_seconds,
           resolution_started_at) VALUES (?, ?, ?, ?)""",
        (ticket_id, limits["response_minutes"] * 60, limits["resolution_hours"] * 3600, now),
    )


def update_sla(connection, ticket, action, status, now):
    sla = connection.execute("SELECT * FROM ticket_sla WHERE ticket_id = ?", (ticket["id"],)).fetchone()
    if sla is None:
        return
    first_response = sla["first_response_at"]
    if action == "accepted" and first_response is None:
        first_response = now
    elapsed = sla["resolution_elapsed_seconds"]
    started = sla["resolution_started_at"]
    if started is not None and status in ("awaiting_confirmation", "closed", "cancelled"):
        elapsed += now - started
        started = None
    if action == "confirmed_unresolved":
        started = now
    connection.execute(
        """UPDATE ticket_sla SET first_response_at = ?, resolution_elapsed_seconds = ?,
           resolution_started_at = ? WHERE ticket_id = ?""",
        (first_response, elapsed, started, ticket["id"]),
    )


def metric(limit, elapsed, state, deadline):
    return {"limit_seconds": limit, "elapsed_seconds": elapsed,
            "remaining_seconds": max(0, limit - elapsed), "breached": elapsed > limit,
            "state": state, "deadline_at": deadline}


def sla_response(ticket, sla, now):
    if sla is None:
        return {"enabled": False}
    first_response = sla["first_response_at"]
    response_end = first_response if first_response is not None else ticket["cancelled_at"] or now
    response_state = "completed" if first_response is not None else (
        "cancelled" if ticket["status"] == "cancelled" else "running")
    elapsed = sla["resolution_elapsed_seconds"]
    started = sla["resolution_started_at"]
    resolution_state = {"awaiting_confirmation": "paused", "closed": "completed",
                        "cancelled": "cancelled"}.get(ticket["status"], "running")
    deadline = None
    if started is not None:
        elapsed += now - started
        deadline = started + sla["resolution_seconds"] - sla["resolution_elapsed_seconds"]
    return {
        "enabled": True, "calendar": "24x7", "urgency": ticket["urgency"],
        "urgency_name": URGENCY_NAMES[ticket["urgency"]], "as_of": now,
        "first_response_at": first_response,
        "response": metric(sla["response_seconds"], response_end - ticket["created_at"],
                           response_state, ticket["created_at"] + sla["response_seconds"]),
        "resolution": metric(sla["resolution_seconds"], elapsed, resolution_state, deadline),
    }
