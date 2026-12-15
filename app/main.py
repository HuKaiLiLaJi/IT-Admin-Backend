import html
import logging
import os
import re
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict, Field

from app.auth import (
    SESSION_SECONDS, CurrentUser, Database, Principal, bearer, password_key,
    forbidden, require_group_scope, require_role, session_key, unauthorized,
)
from app.database import database_path, initialize_database
from app.seed import USERS
from app.tickets import router as tickets_router
from app.iam import IAMClient, IAMError, profile_status, refresh_profile, save_profile
from app.employee_test_api import router as employee_test_router
from app.sla import load_policy
from app.wecom import PANEL_ORIGIN, WeComClient, WeComError, find_account, iam_linked, link_account
from app.wecom_numbers import employee_number_for
from app.ai_dispatch import DispatchClient
from app.jobs import Worker


logger = logging.getLogger(__name__)
TEST_USERNAMES = tuple(user[0] for user in USERS)
# SQLITE_READONLY, SQLITE_BUSY, SQLITE_LOCKED, SQLITE_IOERR, SQLITE_FULL, SQLITE_CANTOPEN.
TRANSIENT_SQLITE_ERRORS = {5, 6, 8, 10, 13, 14}
WECOM_STATE_COOKIE = "wecom_login_state"
WECOM_COOKIE_PATH = "/api/v1/auth/wecom"
# Which page the WeCom round trip returns to: set only when sign-in started from the mobile pages.
WECOM_UI_COOKIE = "wecom_login_ui"
# A visitor's explicit choice between the desktop and mobile pages, written by the pages themselves.
UI_COOKIE = "it_admin_ui"
MOBILE_AGENT = re.compile(r"iPhone|iPod|Android|HarmonyOS|Mobile", re.IGNORECASE)
WECOM_STATE_SECONDS = 600
WECOM_STATE = re.compile(r"[A-Za-z0-9_-]{32}")
LOGIN_TICKET_SECONDS = 60


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    username: str = Field(min_length=1, max_length=64)
    password: str | None = Field(default=None, min_length=1, max_length=256)


class TicketExchangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    ticket: str = Field(min_length=20, max_length=128)


def seed_identity(user) -> bool:
    return user["username"] in TEST_USERNAMES and user["id"] == f"test-{user['username']}"


def wecom_page(status: int, title: str, message: str) -> HTMLResponse:
    """Plain page for the browser-navigated WeCom steps; the retry link stops automatic sign-in."""
    body = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>
<style>body{{font-family:system-ui,sans-serif;background:#f5f7fa;color:#1f2329;display:flex;
min-height:100vh;align-items:center;justify-content:center;margin:0}}main{{background:#fff;padding:32px 36px;
border-radius:8px;max-width:420px;box-shadow:0 2px 12px rgba(0,0,0,.08)}}h1{{font-size:20px;margin:0 0 12px}}
p{{line-height:1.6;color:#4e5969}}a{{color:#0052d9}}</style></head><body><main>
<h1>{status} · {html.escape(title)}</h1><p>{html.escape(message)}</p>
<p><a href="/#/login?wecom=failed">返回登录页</a></p></main></body></html>"""
    response = HTMLResponse(body, status_code=status)
    response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"
    response.delete_cookie(WECOM_STATE_COOKIE, path=WECOM_COOKIE_PATH)
    response.delete_cookie(WECOM_UI_COOKIE, path=WECOM_COOKIE_PATH)
    return response


def prefers_mobile(request: Request) -> bool:
    choice = request.cookies.get(UI_COOKIE)
    if choice in ("web", "m"):
        return choice == "m"
    return bool(MOBILE_AGENT.search(request.headers.get("user-agent", "")))


def create_app(path: Path | None = None) -> FastAPI:
    load_policy()
    selected_path = path if path is not None else database_path()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        initialize_database(selected_path)
        worker = Worker(selected_path, application.state) if application.state.background_jobs else None
        if worker is not None:
            worker.start()
        try:
            yield
        finally:
            if worker is not None:
                worker.stop()

    application = FastAPI(title="内部 IT／行政工单后端", version="0.1.0", lifespan=lifespan)
    application.state.database_path = selected_path
    application.state.iam_client = IAMClient.from_environment()
    application.state.iam_passwordless = os.environ.get("IT_ADMIN_IAM_PASSWORDLESS") == "1"
    application.state.employee_test_api = os.environ.get("IT_ADMIN_TEST_EMPLOYEE_API") == "1"
    # Seed test accounts sign in without a password, so a deployment must turn them on explicitly.
    application.state.test_accounts = os.environ.get("IT_ADMIN_TEST_ACCOUNTS") == "1"
    application.state.wecom_client = WeComClient.from_environment()
    application.state.ai_dispatch_client = DispatchClient.from_environment()
    # Dispatch, notifications and overdue sweeps run in this process unless turned off (tests, one-off tools).
    application.state.background_jobs = os.environ.get("IT_ADMIN_BACKGROUND_JOBS", "1") != "0"
    application.include_router(tickets_router)
    application.include_router(employee_test_router)
    static_directory = Path(__file__).with_name("static")
    application.mount("/static", StaticFiles(directory=static_directory), name="static")

    @application.get("/", include_in_schema=False)
    def local_interface(request: Request):
        # Phones get the mobile pages; the browser carries the #/... route over the redirect.
        if prefers_mobile(request):
            return RedirectResponse("/m/", status_code=302)
        return FileResponse(static_directory / "index.html")

    @application.get("/m", include_in_schema=False)
    def mobile_interface_slash():
        return RedirectResponse("/m/", status_code=301)

    @application.get("/m/", include_in_schema=False)
    def mobile_interface():
        return FileResponse(static_directory / "m" / "index.html")

    @application.middleware("http")
    async def prevent_auth_caching(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        # Built assets carry content hashes in their names, so they never change in place.
        if path.startswith("/static/assets/") and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif path in ("/", "/m/") or path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"
            if path == "/":
                response.headers["Vary"] = "User-Agent, Cookie"
        else:
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if path in ("/", "/m/") or path.startswith("/static/"):
            # The component library positions and sizes elements with inline styles; scripts stay same-origin only.
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                f"connect-src 'self'; frame-src {PANEL_ORIGIN}; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
            )
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        # Validation responses must not echo submitted credentials.
        fields = [
            {"loc": item["loc"], "type": item["type"], "msg": item["msg"]}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": {
            "code": "invalid_request", "message": "请求字段无效", "fields": fields,
        }})

    @application.exception_handler(sqlite3.OperationalError)
    async def database_unavailable(request: Request, error: sqlite3.OperationalError):
        # The 503 contract stays for every storage failure, but errors a retry cannot clear
        # (missing tables or columns, failing triggers) are defects and must reach the log.
        if (getattr(error, "sqlite_errorcode", 0) & 0xFF) not in TRANSIENT_SQLITE_ERRORS:
            logger.error("Unexpected database error on %s %s", request.method, request.url.path, exc_info=error)
        return JSONResponse(status_code=503, content={"detail": {
            "code": "storage_unavailable", "message": "数据库暂时不可用，请稍后重试",
        }})

    @application.exception_handler(Exception)
    async def internal_error(request: Request, error: Exception):
        # Starlette logs the traceback after this response is sent.
        return JSONResponse(status_code=500, content={"detail": {
            "code": "internal_error", "message": "服务内部错误，请联系管理员",
        }})

    @application.exception_handler(WeComError)
    async def wecom_error(request: Request, error: WeComError):
        return JSONResponse(status_code=error.status, content={"detail": {
            "code": error.code, "message": error.message,
        }})

    @application.exception_handler(IAMError)
    async def iam_error(request: Request, error: IAMError):
        return JSONResponse(status_code=error.status, content={"detail": {
            "code": error.code, "message": error.message,
        }})

    @application.get("/health")
    def health(connection: Database):
        connection.execute("SELECT 1").fetchone()
        return {"status": "ok"}

    @application.get("/api/v1/auth/test-accounts")
    def test_accounts(connection: Database):
        if not application.state.test_accounts:
            return {"items": []}
        placeholders = ', '.join('?' for _ in TEST_USERNAMES)
        rows = connection.execute(
            f"""SELECT username, display_name FROM users
                WHERE active = 1 AND username IN ({placeholders})
                AND id = 'test-' || username ORDER BY username""", TEST_USERNAMES,
        ).fetchall()
        return {"items": [dict(row) for row in rows]}

    @application.get("/api/v1/auth/login-options")
    def login_options():
        return {"employee_passwordless": application.state.iam_passwordless,
                "test_accounts": application.state.test_accounts,
                "wecom": application.state.wecom_client is not None}

    def complete_login(connection: sqlite3.Connection, user) -> dict:
        profile_warning = None
        linked = profile_status(connection, user["id"], application.state.iam_client is not None)
        if linked and linked["stale"] and application.state.iam_client is not None:
            try:
                refresh_profile(connection, user["id"], application.state.iam_client)
            except IAMError as error:
                profile_warning = error.message + "，当前使用上次保存的人员资料"
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        with connection:
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
            connection.execute(
                "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (session_key(token), user["id"], now, now + SESSION_SECONDS),
            )
        return {"access_token": token, "token_type": "bearer", "expires_in": SESSION_SECONDS,
                "profile_warning": profile_warning}

    @application.post("/api/v1/auth/login")
    def login(body: LoginRequest, connection: Database):
        user = connection.execute("SELECT * FROM users WHERE username = ?", (body.username,)).fetchone()
        if body.password is None and user is None and application.state.iam_passwordless:
            client = application.state.iam_client
            if client is None:
                raise IAMError("iam_not_configured", "当前服务尚未配置 IAM 连接", 503)
            profile = client.lookup(username=body.username)
            try:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    user_id = save_profile(connection, profile)
            except sqlite3.IntegrityError:
                raise IAMError("iam_identity_conflict", "工号与已有账号冲突，请联系管理员核实", 409) from None
            user = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is not None and seed_identity(user) and not application.state.test_accounts:
            raise unauthorized()
        if body.password is None:
            seed = user is not None and seed_identity(user)
            iam_identity = user is not None and application.state.iam_passwordless and connection.execute(
                "SELECT 1 FROM iam_profiles WHERE user_id = ? AND employee_number = ?",
                (user["id"], body.username),
            ).fetchone() is not None
            matches = seed or iam_identity
        else:
            salt = user["password_salt"] if user is not None else bytes(16)
            expected = user["password_hash"] if user is not None else bytes(32)
            matches = secrets.compare_digest(password_key(body.password, salt), expected)
        if not matches or user is None or not user["active"]:
            raise unauthorized()
        return complete_login(connection, user)

    def remember_wecom_attempt(response: Response, client: WeComClient, state: str, ui: str) -> None:
        # The state is bound to this browser, so a callback started elsewhere cannot sign it in.
        response.set_cookie(WECOM_STATE_COOKIE, state, max_age=WECOM_STATE_SECONDS, path=WECOM_COOKIE_PATH,
                            httponly=True, samesite="lax", secure=client.cookie_secure)
        if ui == "m":
            response.set_cookie(WECOM_UI_COOKIE, "m", max_age=WECOM_STATE_SECONDS, path=WECOM_COOKIE_PATH,
                                httponly=True, samesite="lax", secure=client.cookie_secure)
        else:
            response.delete_cookie(WECOM_UI_COOKIE, path=WECOM_COOKIE_PATH)

    @application.get("/api/v1/auth/wecom/panel")
    def wecom_panel(request: Request, response: Response, ui: str = ""):
        """Parameters of the QR code embedded in the login page; scanning it ends at the same callback."""
        client = application.state.wecom_client
        if client is None:
            raise WeComError("wecom_not_configured", "当前服务没有配置企业微信登录", 404)
        # The login page asks on every load: login pages open in several tabs share one state.
        state = request.cookies.get(WECOM_STATE_COOKIE, "")
        if not WECOM_STATE.fullmatch(state):
            state = secrets.token_urlsafe(24)
        remember_wecom_attempt(response, client, state, ui)
        return {"params": client.panel_params(state), "expires_in": WECOM_STATE_SECONDS}

    @application.get("/api/v1/auth/wecom/start", include_in_schema=False)
    def wecom_start(request: Request, mode: str = "auto", ui: str = ""):
        client = application.state.wecom_client
        if client is None:
            return wecom_page(404, "未启用企业微信登录", "当前服务没有配置企业微信登录。")
        qr = mode == "qr" or (mode != "oauth" and "wxwork" not in request.headers.get("user-agent", "").lower())
        state = secrets.token_urlsafe(24)
        response = RedirectResponse(client.authorize_url(state, qr), status_code=302)
        remember_wecom_attempt(response, client, state, ui)
        return response

    @application.get("/api/v1/auth/wecom/callback", include_in_schema=False)
    def wecom_callback(request: Request, connection: Database, code: str = "", state: str = ""):
        client = application.state.wecom_client
        if client is None:
            return wecom_page(404, "未启用企业微信登录", "当前服务没有配置企业微信登录。")
        expected = request.cookies.get(WECOM_STATE_COOKIE, "")
        if not code or len(code) > 512 or not state or not expected or not secrets.compare_digest(state, expected):
            return wecom_page(400, "登录请求已失效", "请返回登录页重新发起企业微信登录。")
        try:
            wecom_user_id = client.user_id(code)
        except WeComError as error:
            return wecom_page(error.status, "企业微信暂时不可用", error.message)
        if wecom_user_id is None:
            return wecom_page(404, "未识别企业微信身份", "企业微信未确认你是本企业成员，或你不在本应用的可见范围内。")
        # External lookups happen before the write lock; the transaction re-checks the binding.
        account = find_account(connection, wecom_user_id)
        linked = account is not None and iam_linked(connection, account["id"])
        profile = None
        employee_number = employee_number_for(connection, wecom_user_id) if not linked else None
        if employee_number is not None and application.state.iam_client is not None:
            try:
                profile = application.state.iam_client.lookup(username=employee_number)
            except IAMError:
                profile = None
            # The mapping only points the way; IAM must not tie that number to another WeCom account.
            if profile is not None and profile.qywx_id not in (None, wecom_user_id):
                profile = None
        display_name = client.display_name(wecom_user_id) if not linked and profile is None else None
        try:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                user_id = link_account(connection, wecom_user_id, profile=profile, display_name=display_name)
        except (IAMError, sqlite3.IntegrityError):
            return wecom_page(409, "账号绑定冲突", "该企业微信身份与已有账号的绑定不一致，请联系管理员核实。")
        user = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None or not user["active"]:
            return wecom_page(404, "无法登录", "该账号已停用，请联系管理员。")
        ticket = secrets.token_urlsafe(32)
        now = int(time.time())
        with connection:
            connection.execute("DELETE FROM login_tickets WHERE expires_at <= ?", (now,))
            connection.execute("INSERT INTO login_tickets (ticket_hash, user_id, expires_at) VALUES (?, ?, ?)",
                               (session_key(ticket), user_id, now + LOGIN_TICKET_SECONDS))
        # The ticket rides in the fragment, which browsers never send to servers or in Referer headers.
        page = "/m/" if request.cookies.get(WECOM_UI_COOKIE) == "m" else "/"
        response = RedirectResponse(f"{page}#/login?wecom_ticket={ticket}", status_code=303)
        response.delete_cookie(WECOM_STATE_COOKIE, path=WECOM_COOKIE_PATH)
        response.delete_cookie(WECOM_UI_COOKIE, path=WECOM_COOKIE_PATH)
        return response

    @application.post("/api/v1/auth/wecom/exchange")
    def wecom_exchange(body: TicketExchangeRequest, connection: Database):
        now = int(time.time())
        key = session_key(body.ticket)
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT user_id FROM login_tickets WHERE ticket_hash = ? AND expires_at > ?", (key, now),
            ).fetchone()
            connection.execute("DELETE FROM login_tickets WHERE ticket_hash = ? OR expires_at <= ?", (key, now))
        user = row and connection.execute(
            "SELECT * FROM users WHERE id = ? AND active = 1", (row["user_id"],),
        ).fetchone()
        if not user:
            raise unauthorized()
        return complete_login(connection, user)

    @application.post("/api/v1/auth/logout", status_code=204)
    def logout(
        user: CurrentUser,
        connection: Database,
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    ):
        with connection:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (session_key(credentials.credentials),))
        return Response(status_code=204)

    @application.get("/api/v1/me")
    def me(user: CurrentUser, connection: Database):
        return {**asdict(user), "iam_profile": profile_status(
            connection, user.id, application.state.iam_client is not None,
        )}

    @application.post("/api/v1/me/profile/refresh")
    def refresh_own_profile(user: CurrentUser, connection: Database):
        refresh_profile(connection, user.id, application.state.iam_client, force=True)
        return {"status": "ok"}

    @application.get("/api/v1/service-systems")
    def service_systems(user: CurrentUser, connection: Database):
        rows = connection.execute(
            """SELECT systems.id, systems.name, systems.group_id FROM service_systems AS systems
               JOIN support_groups AS groups ON groups.id = systems.group_id
               WHERE systems.active = 1 AND groups.active = 1 ORDER BY systems.id"""
        ).fetchall()
        return {"items": [dict(row) for row in rows]}

    @application.get("/api/v1/support-groups")
    def support_groups(
        user: Annotated[Principal, Depends(require_role("manager"))], connection: Database,
    ):
        rows = connection.execute("SELECT id, name FROM support_groups WHERE active = 1 ORDER BY id").fetchall()
        groups = user.group_scopes.get("manager", ())
        return {"items": [dict(row) for row in rows if row["id"] in groups]}

    @application.get("/api/v1/support-groups/{group_id}")
    def support_group(
        group_id: str, user: Annotated[Principal, Depends(require_role("manager"))], connection: Database,
    ):
        require_group_scope(user, "manager", group_id)
        row = connection.execute("SELECT id, name FROM support_groups WHERE id = ? AND active = 1", (group_id,)).fetchone()
        if row is None:
            raise forbidden()
        return dict(row)

    return application


app = create_app()
