import io
import json
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from app.ai_dispatch import DispatchClient, DispatchConfig
from app.database import connect
from app.jobs import Worker, close_overdue, dispatch_pending, run_once
from app.notifications import CONFIRMATION_WINDOW_SECONDS, REMINDER_LEAD_SECONDS, deliver_pending, description
from app.wecom import WeComClient, WeComConfig
from tests.test_tickets import TicketHTTPTestCase


WECOM = WeComConfig("wwcorp", "1000124", "secret", "https://tickets.example.invalid")
AI = DispatchConfig("https://model.example.invalid/v1", "model-key", "test-model")


class RecordingOpener:
    """Answers HTTP calls in order with JSON payloads or HTTP status codes, and records each request."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []

    def open(self, request, timeout):
        url = urlsplit(request.full_url)
        self.requests.append((url.path, parse_qs(url.query), json.loads(request.data) if request.data else None,
                              dict(request.header_items())))
        answer = self.answers.pop(0)
        if isinstance(answer, int):
            raise HTTPError(request.full_url, answer, "error", {}, io.BytesIO(b"{}"))
        return io.BytesIO(json.dumps(answer).encode("utf-8"))


def model_reply(content):
    return {"choices": [{"message": {"role": "assistant", "content": content}}]}


class JobTests(TicketHTTPTestCase):
    def setUp(self):
        super().setUp()
        self.submitter = self.login()
        self.manager = self.login("supervisor")
        self.handler = self.login("handler")

    def act(self, ticket, action, token, **fields):
        status, body, _ = self.request(f"/api/v1/tickets/{ticket['id']}/{action}", "POST",
                                       {"expected_version": ticket["version"], **fields}, token)
        self.assertEqual(status, 200, body)
        return body

    def named_ticket(self, assignee="test-handler"):
        conversation_id = self.conversation(self.submitter)
        status, ticket, _ = self.request(f"/api/v1/conversations/{conversation_id}/ticket", "POST", {
            "service_system_id": "test-office", "title": "VPN 无法连接", "description": "<b>在家</b>连不上",
            "assignee_id": assignee,
        }, self.submitter)
        self.assertEqual(status, 201)
        return ticket

    def notifications(self, ticket_id=None):
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT * FROM notifications" + (" WHERE ticket_id = ?" if ticket_id else "") + " ORDER BY id",
                (ticket_id,) if ticket_id else (),
            ).fetchall()
        return [dict(row) for row in rows]

    def link_wecom(self, user_id, wecom_id):
        with connect(self.path) as connection, connection:
            connection.execute("INSERT INTO wecom_identities VALUES (?, ?, 0)", (wecom_id, user_id))

    def test_actions_queue_messages_for_the_next_person(self):
        ticket = self.named_ticket()
        self.assertEqual([(n["recipient_id"], n["kind"], n["staff_link"]) for n in self.notifications(ticket["id"])],
                         [("test-handler", "assigned", 1)])
        ticket = self.act(ticket, "accept", self.handler)
        ticket = self.act(ticket, "notes", self.handler, note="请重启路由器")
        ticket = self.act(ticket, "results", self.handler, result="已重置 VPN 账号")
        self.assertEqual(ticket["auto_close_at"], ticket["result_submitted_at"] + CONFIRMATION_WINDOW_SECONDS)
        ticket = self.act(ticket, "confirmations", self.submitter, result_round=1, outcome="unresolved", note="还是不行")
        ticket = self.act(ticket, "supplements", self.submitter, description="补充截图说明")
        ticket = self.act(ticket, "cancellation-requests", self.submitter, reason="不需要了")
        request_id = self.request(f"/api/v1/tickets/{ticket['id']}", token=self.submitter)[1]["cancellation_requests"][0]["id"]
        self.act(ticket, f"cancellation-requests/{request_id}/decision", self.handler, decision="rejected", reason="快好了")
        sent = [(n["recipient_id"], n["kind"]) for n in self.notifications(ticket["id"])]
        self.assertEqual(sent, [
            ("test-handler", "assigned"), ("test-submitter", "note"), ("test-submitter", "result_submitted"),
            ("test-handler", "unresolved"), ("test-handler", "supplement"), ("test-handler", "cancellation_requested"),
            ("test-submitter", "cancellation_rejected"),
        ])
        result = self.notifications(ticket["id"])[2]
        self.assertIn("已重置 VPN 账号", result["body"])
        self.assertIn("逾期将自动关闭", result["body"])
        # Text from people is escaped inside the card markup.
        card = description("工单：<b>x</b>", 0)
        self.assertIn("&lt;b&gt;", card)
        self.assertLessEqual(len(description("长" * 1000, 0).encode("utf-8")), 512)

    def test_delivery_sends_cards_and_classifies_failures(self):
        ticket = self.named_ticket()
        self.named_ticket("test-handler_backup")
        third = self.named_ticket("test-engineer_a")
        self.link_wecom("test-handler", "zhangsan")
        self.link_wecom("test-engineer_a", "lisi")
        # Without a configured client nothing leaves the server; unreachable people are marked.
        self.assertEqual(deliver_pending(self.path, None), 0)
        self.assertEqual([n["status"] for n in self.notifications()], ["disabled", "no_recipient", "disabled"])
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE notifications SET status = 'pending', next_attempt_at = 0")
        opener = RecordingOpener(
            {"errcode": 0, "access_token": "token", "expires_in": 7200},
            {"errcode": 0, "errmsg": "ok", "invaliduser": ""},
            {"errcode": -1, "errmsg": "system busy"},
        )
        now = int(time.time())
        self.assertEqual(deliver_pending(self.path, WeComClient(WECOM, opener), now), 1)
        path, query, body, _ = opener.requests[1]
        self.assertEqual((path, query["access_token"]), ("/cgi-bin/message/send", ["token"]))
        self.assertEqual((body["touser"], body["agentid"], body["msgtype"]), ("zhangsan", 1000124, "textcard"))
        self.assertEqual(body["textcard"]["url"], f"https://tickets.example.invalid/#/workspace/tickets/{ticket['id']}")
        self.assertIn("有新的工单待处理", body["textcard"]["title"])
        statuses = [(n["status"], n["attempts"]) for n in self.notifications()]
        self.assertEqual(statuses, [("sent", 0), ("no_recipient", 0), ("pending", 1)])
        # A busy service is retried later; a recipient WeCom will not accept is final.
        self.assertEqual(deliver_pending(self.path, WeComClient(WECOM, RecordingOpener()), now), 0)
        opener = RecordingOpener({"errcode": 0, "access_token": "token"}, {"errcode": 81013, "invaliduser": "lisi"})
        self.assertEqual(deliver_pending(self.path, WeComClient(WECOM, opener), now + 3600), 0)
        last = self.notifications(third["id"])[0]
        self.assertEqual((last["status"], last["last_error"]), ("failed", "企业微信发送失败（81013）"))

    def test_ai_dispatch_assigns_or_hands_over_to_managers(self):
        picked = self.ticket(self.submitter)
        refused = self.ticket(self.submitter)
        manual = self.ticket(self.submitter)
        self.act(manual, "assignments", self.manager, assignee_id="test-handler")
        opener = RecordingOpener(
            model_reply('好的：```json\n{"assignee_id": "test-engineer_b", "reason": "负责打印机"}\n```'),
            model_reply('{"assignee_id": "test-handler_other", "reason": "行政"}'),
        )
        self.assertEqual(dispatch_pending(self.path, DispatchClient(AI, opener)), 1)
        path, _, body, headers = opener.requests[0]
        self.assertEqual((path, body["model"], headers["Authorization"]),
                         ("/v1/chat/completions", "test-model", "Bearer model-key"))
        sent = json.loads(body["messages"][1]["content"])
        self.assertEqual(sent["工单"]["标题"], "打印机故障")
        self.assertEqual({c["id"] for c in sent["候选工程师"]},
                         {"test-handler", "test-handler_backup", "test-engineer_a", "test-engineer_b", "test-engineer_c"})
        self.assertNotIn("提单人", body["messages"][1]["content"])
        detail = self.request(f"/api/v1/tickets/{picked['id']}", token=self.submitter)[1]
        event = detail["history"][-1]
        self.assertEqual((detail["status"], detail["assignee_id"]), ("pending_acceptance", "test-engineer_b"))
        self.assertEqual((event["actor_id"], event["note"], detail["people"]["system"]),
                         ("system", "AI 分派：负责打印机", "系统"))
        # A pick outside the group is refused; the group's managers are told to assign by hand.
        self.assertEqual(self.request(f"/api/v1/tickets/{refused['id']}", token=self.submitter)[1]["status"],
                         "pending_assignment")
        with connect(self.path) as connection:
            dispatches = dict(connection.execute("SELECT ticket_id, status FROM ai_dispatches").fetchall())
        self.assertEqual(dispatches, {picked["id"]: "assigned", refused["id"]: "failed", manual["id"]: "skipped"})
        self.assertEqual([(n["recipient_id"], n["kind"]) for n in self.notifications(refused["id"])],
                         [("test-supervisor", "manual_dispatch")])
        self.assertEqual([(n["recipient_id"], n["kind"]) for n in self.notifications(picked["id"])],
                         [("test-engineer_b", "assigned")])
        todo = self.request("/api/v1/tickets?scope=todo", token=self.manager)[1]["items"]
        self.assertEqual([item["id"] for item in todo], [refused["id"]])

    def test_ai_dispatch_retries_service_errors_and_runs_without_configuration(self):
        ticket = self.ticket(self.submitter)
        client = DispatchClient(AI, RecordingOpener(503, 503, 503))
        now = int(time.time())
        for attempt in range(3):
            dispatch_pending(self.path, client, now + 120 * attempt)
        with connect(self.path) as connection:
            row = connection.execute("SELECT * FROM ai_dispatches WHERE ticket_id = ?", (ticket["id"],)).fetchone()
        self.assertEqual((row["status"], row["attempts"], row["detail"]), ("failed", 3, "AI 接口返回 HTTP 503"))
        # A rejected key is not retried; without any configuration managers are told at once.
        bad_key = self.ticket(self.submitter)
        dispatch_pending(self.path, DispatchClient(AI, RecordingOpener(401)), now)
        unconfigured = self.ticket(self.submitter)
        dispatch_pending(self.path, None, now)
        with connect(self.path) as connection:
            statuses = dict(connection.execute("SELECT ticket_id, status FROM ai_dispatches").fetchall())
        self.assertEqual((statuses[bad_key["id"]], statuses[unconfigured["id"]]), ("failed", "skipped"))
        self.assertEqual([n["kind"] for n in self.notifications(unconfigured["id"])], ["manual_dispatch"])

    def test_overdue_results_are_reminded_once_then_closed(self):
        ticket = self.act(self.named_ticket(), "accept", self.handler)
        ticket = self.act(ticket, "results", self.handler, result="已处理")
        submitted = ticket["result_submitted_at"]
        self.act(ticket, "cancellation-requests", self.submitter, reason="想撤销")
        early = submitted + CONFIRMATION_WINDOW_SECONDS - REMINDER_LEAD_SECONDS - 1
        self.assertEqual(close_overdue(self.path, early), 0)
        self.assertEqual([n["kind"] for n in self.notifications(ticket["id"])][-1], "cancellation_requested")
        for moment in (early + 1, early + 3600):
            self.assertEqual(close_overdue(self.path, moment), 0)
        kinds = [n["kind"] for n in self.notifications(ticket["id"])]
        self.assertEqual(kinds.count("reminder"), 1)
        self.assertEqual(close_overdue(self.path, submitted + CONFIRMATION_WINDOW_SECONDS), 1)
        self.assertEqual(close_overdue(self.path, submitted + CONFIRMATION_WINDOW_SECONDS + 60), 0)
        detail = self.request(f"/api/v1/tickets/{ticket['id']}", token=self.submitter)[1]
        event = detail["history"][-1]
        self.assertEqual((detail["status"], event["action"], event["actor_id"], event["result_round"]),
                         ("closed", "auto_closed", "system", 1))
        self.assertEqual((detail["results"][0]["confirmation"], detail["results"][0]["confirmed_by"]),
                         ("resolved", "system"))
        self.assertEqual(detail["cancellation_requests"][0]["status"], "superseded")
        self.assertIsNone(detail["auto_close_at"])
        # The usual seven-day evaluation window starts at the automatic close.
        self.assertFalse(detail["evaluation_locked"])
        self.assertEqual(self.notifications(ticket["id"])[-1]["kind"], "auto_closed")
        status, _, _ = self.request(f"/api/v1/tickets/{ticket['id']}/evaluation", "PUT",
                                    {"expected_version": detail["version"], "stars": 5}, self.submitter)
        self.assertEqual(status, 200)

    def test_worker_runs_rounds_until_stopped(self):
        ticket = self.ticket(self.submitter)
        state = SimpleNamespace(ai_dispatch_client=None, wecom_client=None)
        run_once(self.path, state)
        self.assertEqual([n["status"] for n in self.notifications(ticket["id"])], ["no_recipient"])
        worker = Worker(self.path, state, interval=0.05)
        worker.start()
        second = self.ticket(self.submitter)
        deadline = time.monotonic() + 5
        while not self.notifications(second["id"]) and time.monotonic() < deadline:
            time.sleep(0.05)
        worker.stop()
        self.assertFalse(worker.is_alive())
        self.assertEqual([n["kind"] for n in self.notifications(second["id"])], ["manual_dispatch"])

    def test_dispatch_config_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ai.json"
            path.write_text(json.dumps({"base_url": "https://api.example.invalid/v1", "api_key": "k",
                                        "model": "m"}), encoding="utf-8")
            self.assertEqual(DispatchConfig.from_file(path).timeout_seconds, 20)
            for broken in ({"base_url": "http://api.example.invalid", "api_key": "k", "model": "m"},
                           {"base_url": "https://a", "api_key": "", "model": "m"},
                           {"base_url": "https://a", "api_key": "k", "model": "m", "timeout_seconds": 0}):
                path.write_text(json.dumps(broken), encoding="utf-8")
                with self.assertRaises(ValueError):
                    DispatchConfig.from_file(path)
