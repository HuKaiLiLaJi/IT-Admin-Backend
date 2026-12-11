"""Background work for one service process: automatic dispatch, WeCom delivery and overdue sweeps.

Each step commits on its own and can be repeated safely, so a crash or restart only delays work.
"""

import logging
import threading
import time

from app.ai_dispatch import DispatchClient, DispatchError
from app.auth import Principal
from app.database import SYSTEM_USER_ID, connect
from app.evaluations import expire_evaluations
from app.notifications import (
    CONFIRMATION_WINDOW_SECONDS, REMINDER_LEAD_SECONDS, clip, deliver_pending, enqueue, notify_managers, time_text,
)
from app.tickets import TICKET_SELECT, save_action


logger = logging.getLogger(__name__)
SYSTEM = Principal(id=SYSTEM_USER_ID, username="__system__", display_name="系统", department=None,
                   email=None, location=None, roles=(), group_scopes={})
DISPATCH_ATTEMPTS = 3
BATCH = 50


def finish_dispatch(connection, ticket_id: str, status: str, detail: str, now: int) -> None:
    connection.execute(
        "UPDATE ai_dispatches SET status = ?, detail = ?, updated_at = ? WHERE ticket_id = ?",
        (status, detail, now, ticket_id),
    )


def dispatch_pending(path, client: DispatchClient | None, now: int | None = None) -> int:
    """Assign waiting tickets through the model; when that is not possible, tell the group's managers."""
    now = int(time.time()) if now is None else now
    assigned = 0
    with connect(path) as connection:
        jobs = connection.execute(
            """SELECT d.ticket_id, d.attempts FROM ai_dispatches d
               WHERE d.status = 'pending' AND d.next_attempt_at <= ? ORDER BY d.ticket_id LIMIT ?""",
            (now, BATCH),
        ).fetchall()
        for job in jobs:
            ticket = connection.execute(TICKET_SELECT + " WHERE t.id = ?", (job["ticket_id"],)).fetchone()
            if ticket["status"] != "pending_assignment":
                with connection:
                    finish_dispatch(connection, ticket["id"], "skipped", "已由人工处理", now)
                continue
            if client is None:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    finish_dispatch(connection, ticket["id"], "skipped", "未配置 AI 分派", now)
                    notify_managers(connection, ticket, "未配置 AI 自动分派，请手工分派", now)
                continue
            candidates = [dict(row) for row in connection.execute(
                """SELECT u.id, u.display_name AS name, (
                       SELECT COUNT(*) FROM tickets o WHERE o.assignee_id = u.id
                       AND o.status IN ('pending_acceptance', 'in_progress', 'awaiting_confirmation')
                   ) AS open_tickets FROM users u
                   JOIN user_group_scopes s ON s.user_id = u.id AND s.role = 'handler' AND s.group_id = ?
                   WHERE u.active = 1 ORDER BY u.id""", (ticket["group_id"],),
            )]
            suggestion, failure, retry = None, None, False
            if not candidates:
                failure = "处理组内没有可用的工程师"
            else:
                try:
                    # The model call runs without holding the database write lock.
                    suggestion = client.suggest({
                        "标题": ticket["title"], "描述": clip(ticket["description"], 2000),
                        "运维系统": ticket["system"], "Base地": ticket["location"],
                    }, [{"id": c["id"], "姓名": c["name"], "未完成工单数": c["open_tickets"]} for c in candidates])
                except DispatchError as error:
                    failure, retry = error.message, error.retry and job["attempts"] + 1 < DISPATCH_ATTEMPTS
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                current = connection.execute(TICKET_SELECT + " WHERE t.id = ?", (ticket["id"],)).fetchone()
                if current["status"] != "pending_assignment" or current["version"] != ticket["version"]:
                    finish_dispatch(connection, ticket["id"], "skipped", "已由人工处理", now)
                    continue
                if suggestion is not None and connection.execute(
                    """SELECT 1 FROM users u JOIN user_group_scopes s ON s.user_id = u.id
                       WHERE u.id = ? AND u.active = 1 AND s.role = 'handler' AND s.group_id = ?""",
                    (suggestion.assignee_id, current["group_id"]),
                ).fetchone() is None:
                    suggestion, failure = None, "AI 选择的人员已不可用"
                if suggestion is not None:
                    save_action(connection, current, SYSTEM, "assigned", "pending_acceptance",
                                suggestion.assignee_id, f"AI 分派：{suggestion.reason or '未说明理由'}")
                    finish_dispatch(connection, ticket["id"], "assigned", suggestion.reason, now)
                    assigned += 1
                elif retry:
                    connection.execute(
                        """UPDATE ai_dispatches SET attempts = attempts + 1, next_attempt_at = ?, detail = ?,
                           updated_at = ? WHERE ticket_id = ?""", (now + 60, failure, now, ticket["id"]),
                    )
                else:
                    connection.execute("UPDATE ai_dispatches SET attempts = attempts + 1 WHERE ticket_id = ?",
                                       (ticket["id"],))
                    finish_dispatch(connection, ticket["id"], "failed", failure, now)
                    notify_managers(connection, current, f"AI 自动分派未成功（{failure}），请手工分派", now)
    return assigned


def close_overdue(path, now: int | None = None) -> int:
    """Remind once a day before the deadline, then close unconfirmed results as resolved."""
    now = int(time.time()) if now is None else now
    closed = 0
    with connect(path) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            for ticket in connection.execute(
                TICKET_SELECT + """ WHERE t.status = 'awaiting_confirmation' AND t.result_submitted_at <= ?
                AND t.result_submitted_at > ?""",
                (now - CONFIRMATION_WINDOW_SECONDS + REMINDER_LEAD_SECONDS, now - CONFIRMATION_WINDOW_SECONDS),
            ).fetchall():
                deadline = ticket["result_submitted_at"] + CONFIRMATION_WINDOW_SECONDS
                enqueue(connection, ticket, ticket["submitter_id"], "reminder", "工单即将自动关闭，请确认",
                        [f"如问题仍未解决，请在 {time_text(deadline)} 前驳回解决方案", "逾期系统将按已解决关闭"],
                        staff=False, now=now, dedupe_key=f"reminder:{ticket['id']}:{ticket['result_round']}")
        while True:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                tickets = connection.execute(
                    TICKET_SELECT + """ WHERE t.status = 'awaiting_confirmation' AND t.result_submitted_at <= ?
                    ORDER BY t.result_submitted_at, t.id LIMIT ?""", (now - CONFIRMATION_WINDOW_SECONDS, BATCH),
                ).fetchall()
                for ticket in tickets:
                    updated = save_action(connection, ticket, SYSTEM, "auto_closed", "closed", ticket["assignee_id"],
                                          f"解决方案提交后 {CONFIRMATION_WINDOW_SECONDS // 86400} 天未确认，系统自动关闭")
                    connection.execute(
                        """UPDATE ticket_results SET confirmation = 'resolved', confirmed_by = ?, confirmed_at = ?
                           WHERE ticket_id = ? AND round = ?""",
                        (SYSTEM_USER_ID, updated["confirmed_at"], ticket["id"], ticket["result_round"]),
                    )
            closed += len(tickets)
            if not tickets:
                return closed


def run_once(path, state, now: int | None = None, sweep: bool = True) -> None:
    dispatch_pending(path, state.ai_dispatch_client, now)
    if sweep:
        close_overdue(path, now)
        expire_evaluations(path)
    deliver_pending(path, state.wecom_client, now)


class Worker(threading.Thread):
    """Polls every few seconds; sweeps for overdue tickets and evaluations once a minute."""

    def __init__(self, path, state, interval: float = 5, sweep_interval: float = 60):
        super().__init__(name="it-admin-jobs", daemon=True)
        self.path, self.state = path, state
        self.interval, self.sweep_interval = interval, sweep_interval
        self.stopped = threading.Event()

    def run(self):
        last_sweep = 0.0
        while not self.stopped.is_set():
            sweep = time.monotonic() - last_sweep >= self.sweep_interval
            try:
                run_once(self.path, self.state, sweep=sweep)
                if sweep:
                    last_sweep = time.monotonic()
            except Exception:
                # A failing round must not end the thread; the next round retries the same work.
                logger.exception("Background job round failed")
            self.stopped.wait(self.interval)

    def stop(self):
        self.stopped.set()
        self.join(timeout=30)
