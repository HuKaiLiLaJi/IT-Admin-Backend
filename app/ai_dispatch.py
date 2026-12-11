"""Engineer suggestions from any model service that speaks the OpenAI-compatible chat/completions format."""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

from app.wecom import NoRedirect, local_address


SYSTEM_PROMPT = """你是企业内部 IT 工单的分派助手。根据工单内容，从候选工程师中选出最合适处理的一位。
优先考虑工程师负责的系统与工单是否相符，其次让当前未完成工单较少的人多承担一些。
只输出一个 JSON 对象，不要输出其他内容：{"assignee_id": "候选工程师的 id", "reason": "不超过 50 字的理由"}。
无法判断时输出 {"assignee_id": null, "reason": "原因"}。"""


class DispatchError(Exception):
    def __init__(self, message: str, retry: bool = True):
        super().__init__(message)
        self.message = message
        self.retry = retry


@dataclass(frozen=True)
class Suggestion:
    assignee_id: str
    reason: str


@dataclass(frozen=True)
class DispatchConfig:
    base_url: str
    api_key: str
    model: str
    timeout_seconds: int = 20

    @classmethod
    def from_file(cls, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValueError):
            raise ValueError("无法读取 AI 分派配置文件") from None
        if not isinstance(data, dict):
            raise ValueError("AI 分派配置文件格式无效")
        values = {}
        for key in ("base_url", "api_key", "model"):
            value = data.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"AI 分派配置缺少 {key}")
            values[key] = value.strip()
        timeout = data.get("timeout_seconds", 20)
        if type(timeout) is not int or not 1 <= timeout <= 120:
            raise ValueError("AI 分派配置的 timeout_seconds 须为 1～120 的整数")
        url = values["base_url"]
        if not (url.startswith("https://") or (url.startswith("http://") and local_address(url))):
            raise ValueError("AI 分派接口地址必须使用 HTTPS")
        return cls(**values, timeout_seconds=timeout)


class DispatchClient:
    def __init__(self, config: DispatchConfig, opener=None):
        self.config = config
        self.opener = opener or build_opener(ProxyHandler({}), NoRedirect())

    @classmethod
    def from_environment(cls):
        path = os.environ.get("IT_ADMIN_AI_DISPATCH_CONFIG")
        return cls(DispatchConfig.from_file(Path(path))) if path else None

    def suggest(self, ticket: dict, candidates: list[dict]) -> Suggestion:
        """Ask the model to pick one of `candidates`; the caller still checks the pick before assigning."""
        content = json.dumps({"工单": ticket, "候选工程师": candidates}, ensure_ascii=False)
        body = json.dumps({
            "model": self.config.model, "temperature": 0,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": content}],
        }, ensure_ascii=False).encode("utf-8")
        request = Request(self.config.base_url.rstrip("/") + "/chat/completions", data=body, method="POST", headers={
            "Content-Type": "application/json", "Accept": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        })
        try:
            with self.opener.open(request, timeout=self.config.timeout_seconds) as response:
                raw = response.read(1024 * 1024 + 1)
        except HTTPError as error:
            error.close()
            # Bad key, unknown model or malformed request will not heal by retrying.
            raise DispatchError(f"AI 接口返回 HTTP {error.code}",
                                retry=error.code == 429 or error.code >= 500) from None
        except (URLError, TimeoutError, OSError):
            raise DispatchError("AI 接口暂时无法连接") from None
        try:
            text = json.loads(raw.decode("utf-8"))["choices"][0]["message"]["content"]
            # Some models wrap the object in prose or a code fence; take the outermost braces.
            answer = json.loads(text[text.index("{"):text.rindex("}") + 1])
        except (ValueError, KeyError, IndexError, TypeError, UnicodeError):
            raise DispatchError("AI 返回内容无法解析") from None
        if not isinstance(answer, dict):
            raise DispatchError("AI 返回内容无法解析")
        choice = answer.get("assignee_id")
        reason = answer.get("reason") if isinstance(answer.get("reason"), str) else ""
        if choice is None:
            raise DispatchError(f"AI 未给出人选：{reason[:100] or '未说明原因'}", retry=False)
        if choice not in {candidate["id"] for candidate in candidates}:
            raise DispatchError("AI 选择的人员不在候选名单内", retry=False)
        return Suggestion(choice, reason.strip()[:200])
