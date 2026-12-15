"""WeCom (企业微信) web login: OAuth inside the WeCom client and QR login in ordinary browsers."""

import json
import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import uuid4

from app.iam import EmployeeProfile, IAMError, save_profile


API_BASE = "https://qyapi.weixin.qq.com/cgi-bin"
OAUTH_URL = "https://open.weixin.qq.com/connect/oauth2/authorize"
QR_URL = "https://login.work.weixin.qq.com/wwlogin/sso/login"
# The official SDK embeds its login panel from this origin only.
PANEL_ORIGIN = "https://login.work.weixin.qq.com"
CALLBACK_PATH = "/api/v1/auth/wecom/callback"
# Error codes that describe this server or the app setup rather than the person signing in:
# system busy, rate limit, IP not trusted, token missing/invalid/expired, bad corp id or secret.
SERVICE_ERRORS = {-1, 45009, 60020, 41001, 40001, 40014, 42001, 40013, 40091, 41004}
TOKEN_ERRORS = {40001, 40014, 42001}


class WeComError(Exception):
    def __init__(self, code: str, message: str, status: int = 503):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def local_address(url: str) -> bool:
    return urlsplit(url).hostname in ("127.0.0.1", "localhost")


@dataclass(frozen=True)
class WeComConfig:
    corp_id: str
    agent_id: str
    secret: str
    base_url: str
    # Overridable only so local tests can point the flow at a stand-in server.
    api_base: str = API_BASE
    oauth_url: str = OAUTH_URL
    qr_url: str = QR_URL

    @classmethod
    def from_file(cls, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValueError):
            raise WeComError("wecom_configuration", "无法读取企业微信配置文件") from None
        if not isinstance(data, dict):
            raise WeComError("wecom_configuration", "企业微信配置文件格式无效")
        values = {}
        for key in ("corp_id", "agent_id", "secret", "base_url"):
            value = data.get(key)
            if not isinstance(value, str | int) or not str(value).strip():
                raise WeComError("wecom_configuration", f"企业微信配置缺少 {key}")
            values[key] = str(value).strip()
        for key in ("api_base", "oauth_url", "qr_url"):
            if isinstance(data.get(key), str) and data[key].strip():
                values[key] = data[key].strip()
        config = cls(**values)
        for url in (config.base_url, config.api_base, config.oauth_url, config.qr_url):
            if not (url.startswith("https://") or (url.startswith("http://") and local_address(url))):
                raise WeComError("wecom_configuration", "企业微信配置中的地址必须使用 HTTPS")
        return config

    @property
    def redirect_uri(self) -> str:
        return self.base_url.rstrip("/") + CALLBACK_PATH


class WeComClient:
    def __init__(self, config: WeComConfig, opener=None):
        self.config = config
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect())
        self._lock = threading.Lock()
        self._token: str | None = None
        self._token_expires = 0.0

    @classmethod
    def from_environment(cls):
        path = os.environ.get("IT_ADMIN_WECOM_CONFIG")
        return cls(WeComConfig.from_file(Path(path))) if path else None

    @property
    def cookie_secure(self) -> bool:
        return self.config.base_url.startswith("https://")

    def authorize_url(self, state: str, qr: bool) -> str:
        config = self.config
        if qr:
            return config.qr_url + "?" + urlencode({
                "login_type": "CorpApp", "appid": config.corp_id, "agentid": config.agent_id,
                "redirect_uri": config.redirect_uri, "state": state,
            })
        return config.oauth_url + "?" + urlencode({
            "appid": config.corp_id, "redirect_uri": config.redirect_uri, "response_type": "code",
            "scope": "snsapi_base", "state": state, "agentid": config.agent_id,
        }) + "#wechat_redirect"

    def panel_params(self, state: str) -> dict:
        """Options of the official SDK's embedded QR panel, which hands the code back to the page."""
        config = self.config
        return {
            "login_type": "CorpApp", "appid": config.corp_id, "agentid": config.agent_id,
            "redirect_uri": config.redirect_uri, "state": state,
            "redirect_type": "callback", "panel_size": "small",
        }

    def _fetch(self, path: str, query: dict, body: dict | None = None) -> dict:
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        request = Request(self.config.api_base + path + "?" + urlencode(query), data=data,
                          headers=headers, method="GET" if body is None else "POST")
        try:
            with self.opener.open(request, timeout=8) as response:
                raw = response.read(256 * 1024 + 1)
        except HTTPError as error:
            error.close()
            raise WeComError("wecom_unavailable", "企业微信服务暂时不可用，请稍后重试") from None
        except (URLError, TimeoutError, OSError):
            raise WeComError("wecom_unavailable", "企业微信服务暂时无法连接，请稍后重试") from None
        if len(raw) > 256 * 1024:
            raise WeComError("wecom_invalid_response", "企业微信返回内容超过允许大小")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError):
            raise WeComError("wecom_invalid_response", "企业微信返回内容格式无效") from None
        if not isinstance(payload, dict):
            raise WeComError("wecom_invalid_response", "企业微信返回内容格式无效")
        return payload

    def _access_token(self, renew: bool = False) -> str:
        with self._lock:
            if not renew and self._token and time.monotonic() < self._token_expires:
                return self._token
            payload = self._fetch("/gettoken", {"corpid": self.config.corp_id, "corpsecret": self.config.secret})
            token = payload.get("access_token")
            if payload.get("errcode", 0) != 0 or not isinstance(token, str) or not token:
                raise WeComError("wecom_configuration", "企业微信应用凭证无效，请联系管理员")
            expires_in = payload.get("expires_in") if isinstance(payload.get("expires_in"), int) else 7200
            # Renew a few minutes early so a token never expires between check and use.
            self._token, self._token_expires = token, time.monotonic() + max(expires_in - 300, 60)
            return token

    def _call(self, path: str, query: dict, body: dict | None = None) -> dict:
        payload = self._fetch(path, {"access_token": self._access_token(), **query}, body)
        if payload.get("errcode") in TOKEN_ERRORS:
            payload = self._fetch(path, {"access_token": self._access_token(renew=True), **query}, body)
        return payload

    def ticket_url(self, ticket_id: str, staff: bool) -> str:
        area = "/workspace/tickets/" if staff else "/tickets/"
        return self.config.base_url.rstrip("/") + "/#" + area + quote(ticket_id, safe="")

    def send_card(self, user_id: str, title: str, description: str, url: str) -> None:
        """Send one text card from the app; raises WeComError with the reason when it is not delivered."""
        payload = self._call("/message/send", {}, {
            "touser": user_id, "msgtype": "textcard", "agentid": int(self.config.agent_id),
            "textcard": {"title": title, "description": description, "url": url, "btntxt": "查看详情"},
        })
        errcode = payload.get("errcode", 0)
        if errcode != 0:
            # Service-side codes are worth a retry; anything else (such as 81013, nobody reachable) is final.
            raise WeComError("wecom_send_failed", f"企业微信发送失败（{errcode}）",
                             503 if errcode in SERVICE_ERRORS else 422)
        # A member outside the app's visible range is reported here while errcode stays 0.
        if payload.get("invaliduser"):
            raise WeComError("wecom_recipient_invalid", "接收人不在应用可见范围内", 422)

    def user_id(self, code: str) -> str | None:
        """The member's WeCom userid, or None when WeCom does not vouch for a member of this company."""
        payload = self._call("/auth/getuserinfo", {"code": code})
        errcode = payload.get("errcode", 0)
        if errcode in SERVICE_ERRORS:
            raise WeComError("wecom_unavailable", "企业微信服务暂时不可用，请稍后重试")
        user_id = payload.get("userid") or payload.get("UserId")
        if errcode != 0 or not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 64:
            return None
        return user_id

    def display_name(self, user_id: str) -> str | None:
        """Best effort: a missing name must not block sign-in."""
        try:
            payload = self._call("/user/get", {"userid": user_id})
        except WeComError:
            return None
        name = payload.get("name")
        if payload.get("errcode", 0) != 0 or not isinstance(name, str) or not name.strip():
            return None
        return name.strip()[:64]


def find_account(connection: sqlite3.Connection, wecom_user_id: str) -> sqlite3.Row | None:
    """The local account bound to a WeCom userid, directly or through a saved IAM profile."""
    row = connection.execute(
        """SELECT users.* FROM wecom_identities JOIN users ON users.id = wecom_identities.user_id
           WHERE wecom_identities.wecom_user_id = ?""", (wecom_user_id,),
    ).fetchone()
    if row is None:
        row = connection.execute(
            "SELECT users.* FROM iam_profiles JOIN users ON users.id = iam_profiles.user_id WHERE iam_profiles.qywx_id = ?",
            (wecom_user_id,),
        ).fetchone()
    return row


def iam_linked(connection: sqlite3.Connection, user_id: str) -> bool:
    return connection.execute("SELECT 1 FROM iam_profiles WHERE user_id = ?", (user_id,)).fetchone() is not None


def link_account(connection: sqlite3.Connection, wecom_user_id: str, *,
                 profile: EmployeeProfile | None, display_name: str | None) -> str:
    """Caller owns the write transaction and has already looked the person up outside it.

    An IAM profile, when available, decides the account; otherwise the WeCom identity alone
    creates a submitter-only account that a later IAM profile is attached to.
    """
    account = find_account(connection, wecom_user_id)
    if account is not None:
        user_id = account["id"]
        if not iam_linked(connection, user_id):
            if profile is not None:
                # Enrichment is optional: a conflict keeps the existing account and sign-in goes on.
                connection.execute("SAVEPOINT attach_profile")
                try:
                    save_profile(connection, profile, attach_to=user_id)
                except (IAMError, sqlite3.IntegrityError):
                    connection.execute("ROLLBACK TO attach_profile")
                connection.execute("RELEASE attach_profile")
            elif display_name and display_name != account["display_name"]:
                connection.execute("UPDATE users SET display_name = ? WHERE id = ?", (display_name, user_id))
    elif profile is not None:
        user_id = save_profile(connection, profile)
    else:
        user_id = f"wecom-{uuid4()}"
        connection.execute(
            """INSERT INTO users (id, username, display_name, password_salt, password_hash)
               VALUES (?, ?, ?, x'', x'')""",
            (user_id, f"wecom:{wecom_user_id}", display_name or wecom_user_id),
        )
        connection.execute("INSERT INTO roles (code, name) VALUES ('submitter', '提交人') ON CONFLICT DO NOTHING")
        connection.execute("INSERT INTO user_roles (user_id, role) VALUES (?, 'submitter')", (user_id,))
    connection.execute(
        """INSERT INTO wecom_identities (wecom_user_id, user_id, created_at) VALUES (?, ?, ?)
           ON CONFLICT(wecom_user_id) DO NOTHING""",
        (wecom_user_id, user_id, int(time.time())),
    )
    return user_id
