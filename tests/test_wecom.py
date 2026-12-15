import io
import json
import sqlite3
import tempfile
import time
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from app.database import connect, initialize_database
from app.iam import IAMError, save_profile
from app.wecom import WeComClient, WeComConfig, WeComError
from app.wecom_numbers import employee_number_for, read_pairs, replace_numbers
from tests.test_foundation import TEST_PASSWORD, HTTPTestCase
from tests.test_iam import PROFILE


CONFIG = WeComConfig("wwcorp", "1000124", "secret-value-not-for-logs", "https://tickets.example.invalid")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class FakeWeCom:
    """Stands in for WeComClient: codes map to WeCom userids, None means WeCom does not vouch."""

    cookie_secure = False

    def __init__(self):
        self.codes = {}
        self.names = {}

    def authorize_url(self, state, qr):
        return f"https://wecom.invalid/{'qr' if qr else 'oauth'}?state={state}"

    def panel_params(self, state):
        return {"state": state}

    def user_id(self, code):
        if code == "service-down":
            raise WeComError("wecom_unavailable", "企业微信服务暂时不可用，请稍后重试")
        return self.codes.get(code)

    def display_name(self, user_id):
        return self.names.get(user_id)


class ScriptedOpener:
    """Answers WeCom API calls in order and records the requested paths and queries."""

    def __init__(self, *payloads):
        self.payloads = list(payloads)
        self.calls = []

    def open(self, request, timeout):
        url = urlsplit(request.full_url)
        self.calls.append((url.path.rsplit("/cgi-bin", 1)[-1], parse_qs(url.query)))
        return io.BytesIO(json.dumps(self.payloads.pop(0)).encode("utf-8"))


class WeComClientTests(HTTPTestCase):
    def test_token_is_cached_renewed_on_expiry_and_errors_are_classified(self):
        opener = ScriptedOpener(
            {"errcode": 0, "access_token": "token-1", "expires_in": 7200},
            {"errcode": 0, "userid": "zhangsan"},
            {"errcode": 40029, "errmsg": "invalid code"},
            {"errcode": 42001, "errmsg": "access_token expired"},
            {"errcode": 0, "access_token": "token-2", "expires_in": 7200},
            {"errcode": 0, "OpenId": "external-person"},
            {"errcode": 60020, "errmsg": "not allow to access from your ip"},
            {"errcode": 0, "name": " 张三 "},
            {"errcode": 60011, "errmsg": "no privilege"},
        )
        client = WeComClient(CONFIG, opener)
        self.assertEqual(client.user_id("good-code"), "zhangsan")
        self.assertIsNone(client.user_id("used-code"))
        # An expired token is renewed once and the call repeated; a non-member is not vouched for.
        self.assertIsNone(client.user_id("external-code"))
        with self.assertRaises(WeComError) as raised:
            client.user_id("any-code")
        self.assertNotIn(CONFIG.secret, raised.exception.message)
        self.assertEqual(client.display_name("zhangsan"), "张三")
        self.assertIsNone(client.display_name("hidden"))
        paths = [path for path, _ in opener.calls]
        self.assertEqual(paths.count("/gettoken"), 2)
        self.assertEqual(opener.calls[0][1], {"corpid": ["wwcorp"], "corpsecret": [CONFIG.secret]})
        self.assertEqual(opener.calls[4][0], "/gettoken")
        self.assertEqual(opener.calls[5][1]["access_token"], ["token-2"])

    def test_bad_credentials_and_unreachable_service_are_service_errors(self):
        client = WeComClient(CONFIG, ScriptedOpener({"errcode": 40001, "errmsg": "invalid credential"}))
        with self.assertRaises(WeComError) as raised:
            client.user_id("code")
        self.assertEqual(raised.exception.code, "wecom_configuration")
        broken = Mock()
        broken.open.side_effect = OSError("connection refused")
        with self.assertRaises(WeComError) as raised:
            WeComClient(CONFIG, broken).user_id("code")
        self.assertEqual((raised.exception.code, raised.exception.status), ("wecom_unavailable", 503))

    def test_authorize_urls_and_config_file(self):
        client = WeComClient(CONFIG, ScriptedOpener())
        oauth = client.authorize_url("state-1", qr=False)
        self.assertTrue(oauth.startswith("https://open.weixin.qq.com/connect/oauth2/authorize?"))
        self.assertTrue(oauth.endswith("#wechat_redirect"))
        query = parse_qs(urlsplit(oauth.removesuffix("#wechat_redirect")).query)
        self.assertEqual((query["scope"], query["agentid"], query["state"]), (["snsapi_base"], ["1000124"], ["state-1"]))
        self.assertEqual(query["redirect_uri"], ["https://tickets.example.invalid/api/v1/auth/wecom/callback"])
        qr = parse_qs(urlsplit(client.authorize_url("state-2", qr=True)).query)
        self.assertEqual((qr["login_type"], qr["appid"], qr["state"]), (["CorpApp"], ["wwcorp"], ["state-2"]))
        # The embedded panel must return the code to the page, which then opens the same callback.
        self.assertEqual(client.panel_params("state-3"), {
            "login_type": "CorpApp", "appid": "wwcorp", "agentid": "1000124", "state": "state-3",
            "redirect_uri": "https://tickets.example.invalid/api/v1/auth/wecom/callback",
            "redirect_type": "callback", "panel_size": "small"})
        self.assertTrue(client.cookie_secure)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wecom.json"
            path.write_text(json.dumps({"corp_id": "wwcorp", "agent_id": 1000124, "secret": "s",
                                        "base_url": "https://tickets.example.invalid/"}), encoding="utf-8")
            config = WeComConfig.from_file(path)
            self.assertEqual((config.agent_id, config.redirect_uri),
                             ("1000124", "https://tickets.example.invalid/api/v1/auth/wecom/callback"))
            path.write_text(json.dumps({"corp_id": "wwcorp", "agent_id": "1", "secret": "s",
                                        "base_url": "http://tickets.example.invalid"}), encoding="utf-8")
            with self.assertRaises(WeComError):
                WeComConfig.from_file(path)
            path.write_text(json.dumps({"corp_id": "wwcorp", "agent_id": "1", "secret": "s",
                                        "base_url": "http://127.0.0.1:8000", "api_base": "http://127.0.0.1:9"}),
                            encoding="utf-8")
            self.assertEqual(WeComConfig.from_file(path).api_base, "http://127.0.0.1:9")
            path.write_text(json.dumps({"corp_id": "wwcorp", "secret": "very-secret"}), encoding="utf-8")
            with self.assertRaises(WeComError) as raised:
                WeComConfig.from_file(path)
            self.assertNotIn("very-secret", raised.exception.message)


class WeComLoginTests(HTTPTestCase):
    def setUp(self):
        super().setUp()
        self.raw_opener = build_opener(ProxyHandler({}), NoRedirect())
        self.wecom = FakeWeCom()
        self.app.state.wecom_client = self.wecom

    def raw(self, path, headers=None):
        try:
            response = self.raw_opener.open(Request(self.url + path, headers=headers or {}), timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read().decode("utf-8")

    def start(self, user_agent="Mozilla/5.0", mode=None):
        status, headers, _ = self.raw("/api/v1/auth/wecom/start" + (f"?mode={mode}" if mode else ""),
                                      {"User-Agent": user_agent})
        self.assertEqual(status, 302)
        location = headers["Location"]
        state = parse_qs(urlsplit(location).query)["state"][0]
        cookie = next(value for value in headers.get_all("Set-Cookie") if value.startswith("wecom_login_state="))
        return location, state, cookie

    def callback(self, code, state, cookie_state=None):
        cookie = {"Cookie": f"wecom_login_state={cookie_state or state}"} if cookie_state != "" else {}
        return self.raw(f"/api/v1/auth/wecom/callback?code={quote(code)}&state={quote(state)}", cookie)

    def sign_in(self, code):
        _, state, _ = self.start()
        status, headers, body = self.callback(code, state)
        self.assertEqual(status, 303, body)
        location = headers["Location"]
        self.assertTrue(location.startswith("/#/login?wecom_ticket="))
        cleared = [value for value in headers.get_all("Set-Cookie") if value.startswith("wecom_login_state=")]
        self.assertTrue(cleared and "Max-Age=0" in cleared[0])
        ticket = location.split("wecom_ticket=", 1)[1]
        status, body, _ = self.request("/api/v1/auth/wecom/exchange", "POST", {"ticket": ticket})
        self.assertEqual(status, 200)
        return ticket, body["access_token"]

    def me(self, token):
        status, body, _ = self.request("/api/v1/me", token=token)
        self.assertEqual(status, 200)
        return body

    def map_number(self, wecom_user_id, employee_number):
        with connect(self.path) as connection, connection:
            connection.execute("INSERT INTO wecom_employee_numbers VALUES (?, ?)", (wecom_user_id, employee_number))

    def test_start_redirects_with_browser_bound_state(self):
        self.assertTrue(self.request("/api/v1/auth/login-options")[1]["wecom"])
        location, state, cookie = self.start()
        self.assertTrue(location.startswith("https://wecom.invalid/qr?"))
        self.assertIn("HttpOnly", cookie)
        self.assertIn("Path=/api/v1/auth/wecom", cookie)
        self.assertIn("samesite=lax", cookie.lower())
        self.assertIn(f"wecom_login_state={state}", cookie)
        self.assertTrue(self.start("Mozilla/5.0 wxwork/4.1.30")[0].startswith("https://wecom.invalid/oauth?"))
        self.assertTrue(self.start("Mozilla/5.0 wxwork/4.1.30", mode="qr")[0].startswith("https://wecom.invalid/qr?"))
        self.assertTrue(self.start(mode="oauth")[0].startswith("https://wecom.invalid/oauth?"))
        self.app.state.wecom_client = None
        self.assertFalse(self.request("/api/v1/auth/login-options")[1]["wecom"])
        status, _, body = self.raw("/api/v1/auth/wecom/start")
        self.assertEqual(status, 404)
        self.assertIn("未启用企业微信登录", body)

    def test_embedded_panel_shares_state_between_tabs_and_signs_in(self):
        self.wecom.codes["p1"] = "zhangsan"

        def panel(path="", cookie=None):
            status, headers, body = self.raw("/api/v1/auth/wecom/panel" + path, {"Cookie": cookie} if cookie else {})
            self.assertEqual(status, 200)
            self.assertEqual(headers["Cache-Control"], "no-store")
            return json.loads(body), headers.get_all("Set-Cookie")

        first, cookies = panel("?ui=m")
        state = first["params"]["state"]
        self.assertEqual(first["expires_in"], 600)
        state_cookie = next(value for value in cookies if value.startswith("wecom_login_state="))
        self.assertIn(f"wecom_login_state={state}", state_cookie)
        self.assertIn("HttpOnly", state_cookie)
        self.assertTrue(any(value.startswith("wecom_login_ui=m") for value in cookies))
        # A second tab keeps the first tab's QR code valid; a malformed cookie is replaced, a new browser gets its own.
        self.assertEqual(panel(cookie=f"wecom_login_state={state}")[0]["params"]["state"], state)
        self.assertNotEqual(panel(cookie="wecom_login_state=short")[0]["params"]["state"], "short")
        self.assertNotEqual(panel()[0]["params"]["state"], state)
        status, headers, _ = self.raw(f"/api/v1/auth/wecom/callback?code=p1&state={quote(state)}",
                                      {"Cookie": f"wecom_login_state={state}; wecom_login_ui=m"})
        self.assertEqual(status, 303)
        self.assertTrue(headers["Location"].startswith("/m/#/login?wecom_ticket="))
        self.app.state.wecom_client = None
        self.assertEqual(self.request("/api/v1/auth/wecom/panel")[0], 404)

    def test_callback_rejects_forged_state_unknown_identity_and_service_failure(self):
        self.wecom.codes["good"] = "zhangsan"
        _, state, _ = self.start()
        self.assertEqual(self.callback("good", state, cookie_state="")[0], 400)
        self.assertEqual(self.callback("good", state, cookie_state="someone-else")[0], 400)
        self.assertEqual(self.callback("", state)[0], 400)
        status, headers, body = self.callback("unknown-code", state)
        self.assertEqual(status, 404)
        self.assertIn("未识别企业微信身份", body)
        self.assertIn("/#/login?wecom=failed", body)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.callback("service-down", state)[0], 503)
        self.assertEqual(self.callback("<script>", state)[0], 404)
        with connect(self.path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM wecom_identities").fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM login_tickets").fetchone()[0], 0)

    def test_sign_in_started_from_mobile_pages_returns_there(self):
        self.wecom.codes.update({"m1": "zhangsan", "m2": "zhangsan"})
        status, headers, _ = self.raw("/api/v1/auth/wecom/start?mode=oauth&ui=m", {"User-Agent": "Mozilla/5.0 wxwork/4.1.30"})
        self.assertEqual(status, 302)
        cookies = headers.get_all("Set-Cookie")
        state = parse_qs(urlsplit(headers["Location"]).query)["state"][0]
        ui_cookie = next(value for value in cookies if value.startswith("wecom_login_ui="))
        self.assertIn("wecom_login_ui=m", ui_cookie)
        self.assertIn("Path=/api/v1/auth/wecom", ui_cookie)
        status, headers, _ = self.raw(f"/api/v1/auth/wecom/callback?code=m1&state={quote(state)}",
                                      {"Cookie": f"wecom_login_state={state}; wecom_login_ui=m"})
        self.assertEqual(status, 303)
        self.assertTrue(headers["Location"].startswith("/m/#/login?wecom_ticket="))
        cleared = [value for value in headers.get_all("Set-Cookie") if value.startswith("wecom_login_ui=")]
        self.assertTrue(cleared and "Max-Age=0" in cleared[0])
        # A start without ui=m drops a leftover choice; the desktop return stays the default.
        _, headers, _ = self.raw("/api/v1/auth/wecom/start")
        self.assertTrue(any(value.startswith("wecom_login_ui=") and "Max-Age=0" in value for value in headers.get_all("Set-Cookie")))
        _, state, _ = self.start()
        status, headers, _ = self.callback("m2", state)
        self.assertTrue(headers["Location"].startswith("/#/login?wecom_ticket="))

    def test_first_sign_in_without_iam_creates_submitter_and_ticket_is_single_use(self):
        self.wecom.codes.update({"c1": "zhangsan", "c2": "zhangsan", "c3": "lisi"})
        self.wecom.names["zhangsan"] = "张三"
        ticket, token = self.sign_in("c1")
        me = self.me(token)
        self.assertEqual((me["username"], me["display_name"], me["roles"], me["iam_profile"]),
                         ("wecom:zhangsan", "张三", ["submitter"], None))
        self.assertEqual(self.request("/api/v1/auth/wecom/exchange", "POST", {"ticket": ticket})[0], 401)
        self.wecom.names["zhangsan"] = "张三丰"
        second = self.me(self.sign_in("c2")[1])
        self.assertEqual((second["id"], second["display_name"]), (me["id"], "张三丰"))
        # Without a name from WeCom the account falls back to the userid.
        self.assertEqual(self.me(self.sign_in("c3")[1])["display_name"], "lisi")
        # A WeCom-only account has no usable password and cannot use the passwordless employee login.
        self.app.state.iam_passwordless = True
        for body in ({"username": "wecom:zhangsan"}, {"username": "wecom:zhangsan", "password": TEST_PASSWORD}):
            self.assertEqual(self.request("/api/v1/auth/login", "POST", body)[0], 401)
        with connect(self.path) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM wecom_identities").fetchone()[0], 2)

    def test_iam_profile_is_used_when_available_and_attached_later(self):
        self.wecom.codes.update({"a": PROFILE.qywx_id, "b": PROFILE.qywx_id, "c": PROFILE.qywx_id})
        self.map_number(PROFILE.qywx_id, PROFILE.employee_number)
        self.app.state.iam_client = Mock()
        self.app.state.iam_client.lookup.side_effect = IAMError("iam_unavailable", "IAM 暂时无法连接", 503)
        first = self.me(self.sign_in("a")[1])
        self.assertEqual(first["username"], f"wecom:{PROFILE.qywx_id}")
        self.app.state.iam_client.lookup.assert_called_once_with(username=PROFILE.employee_number)
        # Once IAM answers, the same account gains the employee number and department.
        self.app.state.iam_client.lookup.side_effect = None
        self.app.state.iam_client.lookup.return_value = PROFILE
        second = self.me(self.sign_in("b")[1])
        self.assertEqual((second["id"], second["username"], second["department"]),
                         (first["id"], PROFILE.employee_number, PROFILE.department))
        self.assertEqual(second["iam_profile"]["employee_number"], PROFILE.employee_number)
        calls = self.app.state.iam_client.lookup.call_count
        self.assertEqual(self.me(self.sign_in("c")[1])["id"], first["id"])
        self.assertEqual(self.app.state.iam_client.lookup.call_count, calls)

    def test_first_sign_in_with_iam_and_existing_iam_account(self):
        other = replace(PROFILE, iam_user_id="iam-fixture-2", employee_number="fixture002",
                        display_name="测试员工乙", qywx_id="wx-fixture-2")
        with connect(self.path) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            imported = save_profile(connection, other, password="Personnel-Test-2026!")
        self.wecom.codes.update({"new": PROFILE.qywx_id, "old": other.qywx_id})
        self.map_number(PROFILE.qywx_id, PROFILE.employee_number)
        self.app.state.iam_client = Mock()
        self.app.state.iam_client.lookup.return_value = PROFILE
        created = self.me(self.sign_in("new")[1])
        self.assertEqual((created["username"], created["department"]), (PROFILE.employee_number, PROFILE.department))
        self.app.state.iam_client.lookup.reset_mock()
        existing = self.me(self.sign_in("old")[1])
        self.assertEqual(existing["id"], imported)
        self.app.state.iam_client.lookup.assert_not_called()

    def test_userid_is_mapped_to_employee_number_and_checked_against_iam(self):
        numeric = replace(PROFILE, iam_user_id="iam-numeric", employee_number="123456", qywx_id="123456")
        self.wecom.codes.update({"digits": "123456", "unmapped": "wangwu", "mismatch": "zhaoliu"})
        self.map_number("zhaoliu", "654321")
        self.app.state.iam_client = Mock()
        # A numeric userid is the employee number itself.
        self.app.state.iam_client.lookup.return_value = numeric
        self.assertEqual(self.me(self.sign_in("digits")[1])["username"], "123456")
        self.app.state.iam_client.lookup.assert_called_once_with(username="123456")
        # A pinyin userid missing from the export is not looked up at all.
        self.app.state.iam_client.lookup.reset_mock()
        self.assertEqual(self.me(self.sign_in("unmapped")[1])["username"], "wecom:wangwu")
        self.app.state.iam_client.lookup.assert_not_called()
        # IAM naming a different WeCom account for the mapped number keeps the account WeCom-only.
        self.app.state.iam_client.lookup.return_value = replace(PROFILE, employee_number="654321", qywx_id="someone")
        self.assertEqual(self.me(self.sign_in("mismatch")[1])["username"], "wecom:zhaoliu")
        self.app.state.iam_client.lookup.assert_called_once_with(username="654321")

    def test_inactive_account_conflict_and_expired_ticket(self):
        self.wecom.codes.update({"a": "zhangsan", "b": "zhangsan", "c": "wangwu"})
        user_id = self.me(self.sign_in("a")[1])["id"]
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE users SET active = 0 WHERE id = ?", (user_id,))
        _, state, _ = self.start()
        status, _, body = self.callback("b", state)
        self.assertEqual(status, 404)
        self.assertIn("已停用", body)
        # A username already taken by another account cannot be claimed by a WeCom-only sign-in.
        with connect(self.path) as connection, connection:
            connection.execute("""INSERT INTO users (id, username, display_name, password_salt, password_hash)
                                  VALUES ('squatter', 'wecom:wangwu', 'x', x'', x'')""")
        self.assertEqual(self.callback("c", self.start()[1])[0], 409)
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE users SET active = 1 WHERE id = ?", (user_id,))
        _, state, _ = self.start()
        ticket = self.callback("b", state)[1]["Location"].split("wecom_ticket=", 1)[1]
        with connect(self.path) as connection, connection:
            connection.execute("UPDATE login_tickets SET expires_at = ?", (int(time.time()) - 1,))
        self.assertEqual(self.request("/api/v1/auth/wecom/exchange", "POST", {"ticket": ticket})[0], 401)
        self.assertEqual(self.request("/api/v1/auth/wecom/exchange", "POST", {"ticket": "x" * 43})[0], 401)
        self.assertEqual(self.request("/api/v1/auth/wecom/exchange", "POST", {"ticket": "short"})[0], 422)

    def test_concurrent_first_sign_ins_create_one_account(self):
        self.wecom.codes.update({f"c{index}": "zhaoliu" for index in range(6)})
        states = [self.start()[1] for _ in range(6)]
        with ThreadPoolExecutor(max_workers=6) as pool:
            statuses = list(pool.map(lambda pair: self.callback(f"c{pair[0]}", pair[1])[0], enumerate(states)))
        self.assertEqual(statuses, [303] * 6)
        with connect(self.path) as connection:
            self.assertEqual(connection.execute(
                "SELECT COUNT(*) FROM users WHERE username = 'wecom:zhaoliu'").fetchone()[0], 1)

    def test_test_accounts_switch(self):
        self.assertTrue(self.request("/api/v1/auth/test-accounts")[1]["items"])
        self.app.state.test_accounts = False
        options = self.request("/api/v1/auth/login-options")[1]
        self.assertEqual((options["test_accounts"], options["wecom"]), (False, True))
        self.assertEqual(self.request("/api/v1/auth/test-accounts")[1]["items"], [])
        for body in ({"username": "submitter"}, {"username": "submitter", "password": TEST_PASSWORD}):
            self.assertEqual(self.request("/api/v1/auth/login", "POST", body)[0], 401)


def sheet_file(path, rows):
    """A minimal xlsx: the first row uses shared strings, the rest inline strings, as exports mix both."""
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    shared = "".join(f"<si><t>{value}</t></si>" for value in rows[0])
    body = "<row r=\"1\">" + "".join(
        f"<c r=\"{column}1\" t=\"s\"><v>{index}</v></c>" for index, column in enumerate("AB")) + "</row>"
    for number, row in enumerate(rows[1:], start=2):
        body += f"<row r=\"{number}\">" + "".join(
            f"<c r=\"{column}{number}\" t=\"inlineStr\"><is><t>{value}</t></is></c>"
            for column, value in zip("AB", row)) + "</row>"
    with zipfile.ZipFile(path, "w") as book:
        book.writestr("xl/sharedStrings.xml", f"<sst xmlns=\"{main}\">{shared}</sst>")
        book.writestr("xl/worksheets/sheet1.xml", f"<worksheet xmlns=\"{main}\"><sheetData>{body}</sheetData></worksheet>")


class WeComNumberTests(unittest.TestCase):
    def test_export_is_read_and_replaces_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            export = Path(directory) / "export.xlsx"
            sheet_file(export, [("userId", "employeeNo"), ("企业微信账号ID", "工号"),
                                ("dingjian", "005809"), (" wuzimin ", "201892"), ("broken", "")])
            pairs, skipped = read_pairs(export)
            self.assertEqual((pairs, skipped), ([("dingjian", "005809"), ("wuzimin", "201892")], 3))
            database = Path(directory) / "numbers.sqlite3"
            initialize_database(database)
            with connect(database) as connection:
                with connection:
                    connection.execute("INSERT INTO wecom_employee_numbers VALUES ('former', '000001')")
                    replace_numbers(connection, pairs)
                self.assertEqual(employee_number_for(connection, "dingjian"), "005809")
                self.assertIsNone(employee_number_for(connection, "former"))
                self.assertIsNone(employee_number_for(connection, "lisi"))
                self.assertEqual(employee_number_for(connection, "010591"), "010591")
                with self.assertRaises(sqlite3.IntegrityError), connection:
                    replace_numbers(connection, [("a", "1"), ("b", "1")])
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM wecom_employee_numbers").fetchone()[0], 2)
