"""WeCom notifications: queued in the same transaction as the action, delivered later by the worker."""

import html
import sqlite3
import time
from datetime import datetime, timedelta, timezone

from app.database import connect
from app.wecom import WeComClient, WeComError


BEIJING = timezone(timedelta(hours=8))
# Unconfirmed results close on their own; the submitter is reminded a day before.
CONFIRMATION_WINDOW_SECONDS = 5 * 86400
REMINDER_LEAD_SECONDS = 86400
MAX_ATTEMPTS = 5
BATCH = 50
DESCRIPTION_BYTES = 512


def time_text(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, BEIJING).strftime("%Y-%m-%d %H:%M")


def clip(text: str | None, limit: int = 80) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit] + "…"


def enqueue(connection: sqlite3.Connection, ticket, recipient_id: str | None, kind: str, title: str,
            lines: list[str], *, staff: bool, now: int, actor_id: str | None = None,
            dedupe_key: str | None = None) -> None:
    """Caller owns the transaction. Nobody is told about their own action."""
    if recipient_id is None or recipient_id == actor_id:
        return
    body = "\n".join([f"工单：{ticket['id']} {clip(ticket['title'], 40)}", *lines])
    connection.execute(
        """INSERT INTO notifications (ticket_id, recipient_id, kind, dedupe_key, title, body, staff_link,
           next_attempt_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(dedupe_key) DO NOTHING""",
        (ticket["id"], recipient_id, kind, dedupe_key, title, body, int(staff), now, now),
    )


def notify_managers(connection: sqlite3.Connection, ticket, reason: str, now: int) -> None:
    managers = connection.execute(
        """SELECT s.user_id FROM user_group_scopes s JOIN users u ON u.id = s.user_id
           WHERE s.role = 'manager' AND s.group_id = ? AND u.active = 1 ORDER BY s.user_id""",
        (ticket["group_id"],),
    ).fetchall()
    for manager in managers:
        enqueue(connection, ticket, manager["user_id"], "manual_dispatch", "有工单需要人工分派",
                [reason, f"提单时间：{time_text(ticket['created_at'])}"], staff=True, now=now)


def notify_assignee(connection, ticket, assignee_id, actor_id, now, note=None) -> None:
    lines = [f"描述：{clip(ticket['description'])}"]
    if note:
        lines.append(f"说明：{clip(note)}")
    enqueue(connection, ticket, assignee_id, "assigned", "有新的工单待处理", lines,
            staff=True, now=now, actor_id=actor_id)


def notify_action(connection: sqlite3.Connection, ticket, action: str, assignee_id: str | None,
                  actor_id: str, note: str | None, now: int) -> None:
    """Messages for one ticket action; `ticket` is the row as it was before the action."""
    submitter = ticket["submitter_id"]
    if action in ("assigned", "reassigned", "transferred"):
        notify_assignee(connection, ticket, assignee_id, actor_id, now, note)
    elif action in ("supplement_added", "attachments_added"):
        enqueue(connection, ticket, assignee_id, "supplement", "提单人补充了信息",
                [clip(note)], staff=True, now=now, actor_id=actor_id)
    elif action == "confirmed_unresolved":
        enqueue(connection, ticket, assignee_id, "unresolved", "提单人驳回了解决方案",
                [f"原因：{clip(note) or '未填写'}"], staff=True, now=now, actor_id=actor_id)
    elif action == "cancellation_requested":
        enqueue(connection, ticket, assignee_id, "cancellation_requested", "提单人申请撤销，请审批",
                [f"原因：{clip(note)}"], staff=True, now=now, actor_id=actor_id)
    elif action == "result_submitted":
        enqueue(connection, ticket, submitter, "result_submitted", "您的工单已解决，请确认",
                [f"解决方案：{clip(note)}",
                 f"如问题仍未解决，请在 {time_text(now + CONFIRMATION_WINDOW_SECONDS)} 前驳回，逾期将自动关闭"],
                staff=False, now=now, actor_id=actor_id)
    elif action == "note_added":
        enqueue(connection, ticket, submitter, "note", "工程师回复了您的工单",
                [clip(note)], staff=False, now=now, actor_id=actor_id)
    elif action in ("cancellation_approved", "cancellation_rejected"):
        outcome = "已批准，工单已撤销" if action == "cancellation_approved" else "已驳回，工单继续处理"
        enqueue(connection, ticket, submitter, action, f"撤销申请{outcome[:3]}",
                [f"结果：{outcome}", f"意见：{clip(note)}"], staff=False, now=now, actor_id=actor_id)
    elif action == "auto_closed":
        enqueue(connection, ticket, submitter, "auto_closed", "您的工单已自动关闭",
                [f"解决方案提交后 {CONFIRMATION_WINDOW_SECONDS // 86400} 天内未确认，系统已按已解决关闭", "可在 7 天内评价"],
                staff=False, now=now, actor_id=actor_id)


def description(body: str, created_at: int) -> str:
    """WeCom text-card markup, cut to the platform's 512-byte limit on whole lines."""
    parts = [f'<div class="gray">{time_text(created_at)}</div>']
    size = len(parts[0].encode("utf-8"))
    for line in body.split("\n"):
        part = f'<div class="normal">{html.escape(line)}</div>'
        if size + len(part.encode("utf-8")) > DESCRIPTION_BYTES:
            break
        parts.append(part)
        size += len(part.encode("utf-8"))
    return "".join(parts)


def recipient_wecom_id(connection: sqlite3.Connection, user_id: str) -> str | None:
    row = connection.execute(
        """SELECT w.wecom_user_id AS id FROM wecom_identities w JOIN users u ON u.id = w.user_id
           WHERE w.user_id = ?1 AND u.active = 1
           UNION ALL SELECT p.qywx_id FROM iam_profiles p JOIN users u ON u.id = p.user_id
           WHERE p.user_id = ?1 AND u.active = 1 AND p.qywx_id IS NOT NULL LIMIT 1""", (user_id,),
    ).fetchone()
    return row["id"] if row else None


def deliver_pending(path, client: WeComClient | None, now: int | None = None) -> int:
    """Send due messages one by one. The HTTP call runs outside any transaction."""
    now = int(time.time()) if now is None else now
    sent = 0
    with connect(path) as connection:
        rows = connection.execute(
            """SELECT * FROM notifications WHERE status = 'pending' AND next_attempt_at <= ?
               ORDER BY id LIMIT ?""", (now, BATCH),
        ).fetchall()
        for row in rows:
            wecom_id = recipient_wecom_id(connection, row["recipient_id"])
            status, error = "sent", None
            if wecom_id is None:
                status = "no_recipient"
            elif client is None:
                status = "disabled"
            else:
                try:
                    client.send_card(wecom_id, row["title"], description(row["body"], row["created_at"]),
                                     client.ticket_url(row["ticket_id"], bool(row["staff_link"])))
                    sent += 1
                except WeComError as failure:
                    error = failure.message
                    retry = failure.status != 422 and row["attempts"] + 1 < MAX_ATTEMPTS
                    status = "pending" if retry else "failed"
            with connection:
                connection.execute(
                    """UPDATE notifications SET status = ?, attempts = attempts + ?, last_error = ?,
                       next_attempt_at = ?, sent_at = ? WHERE id = ?""",
                    (status, int(error is not None), error, now + 60 * 2 ** row["attempts"],
                     now if status == "sent" else None, row["id"]),
                )
    return sent
