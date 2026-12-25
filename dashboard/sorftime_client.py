"""只读访问本机配置的 Sorftime MCP。服务地址含凭证，不能回传给浏览器或写入日志。"""

import json
from pathlib import Path
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


_TIMEOUT = 24
_MAX_BYTES = 8 * 1024 * 1024
_SITE = {
    "common_usage_query": None, "get_time": None,
    "keyword_detail": "keyword_support_site", "keyword_trend": "keyword_support_site",
    "keyword_search_from_name": "keyword_support_site",
    "category_keywords": "amz_site", "search_categories_broadly": "amz_site",
    "product_search": "amz_site", "product_detail": "amz_site",
    "product_trend": "amz_site", "product_variations": "amz_site",
    "product_traffic_terms": "amz_site",
}


class _Failure(ValueError):
    """只使用本地定义的报错信息，不拼接远端文本或异常。"""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _configured_url():
    try:
        import tomllib

        path = Path.home() / ".codex" / "config.toml"
        servers = tomllib.loads(path.read_text(encoding="utf-8-sig"))["mcp_servers"]
        url = next(s["url"] for k, s in servers.items()
                   if "sorftime" in k.lower() and s.get("enabled", True) is True and s.get("url"))
        address = urlsplit(url)
        if (address.scheme == "https" and address.netloc.lower() in ("mcp.sorftime.com", "mcp.sorftime.com:443")
                and not address.fragment and not any(ord(c) <= 32 for c in url)):
            return url
    except ImportError:
        raise _Failure("Sorftime 本机连接需要 Python 3.11 或更高版本。") from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, StopIteration):
        pass
    raise _Failure("请检查本机 Codex 中启用的 Sorftime HTTPS 连接配置。")


def _read_reply(response, request_id, deadline):
    if "text/event-stream" not in response.headers.get("Content-Type", "").lower():
        body = response.read(_MAX_BYTES + 1)
        if len(body) > _MAX_BYTES:
            raise _Failure("Sorftime 返回的数据过大，请缩小查询范围。")
        return json.loads(body)
    remaining = _MAX_BYTES
    fields = []
    while monotonic() < deadline:
        line = response.readline(remaining + 1)
        remaining -= len(line)
        if remaining < 0:
            raise _Failure("Sorftime 返回的数据过大，请缩小查询范围。")
        if line.startswith(b"data:"):
            fields.append(line[5:].strip())
        elif not line.strip() and fields:
            message = json.loads(b"\n".join(fields))
            fields.clear()
            if message.get("id") == request_id:
                return message
        if not line:
            raise _Failure("Sorftime 的数据流提前结束，请重新查询。")
    raise TimeoutError


class Client:
    """每次查询任务创建一个客户端，任务内复用 MCP 会话。"""

    def __init__(self, market="US"):
        if market not in ("US", "JP"):
            raise _Failure("Sorftime 只支持本工作台的美国站和日本站。")
        # 同时打开两个工作台时，每个查询任务独立绑定站点，不修改全局状态。
        self._market = market
        self._url = _configured_url()
        self._opener = build_opener(_NoRedirect())
        self._headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        self._counter = 0
        hello = self._rpc("initialize", {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "blueocean-local", "version": "1.0"},
        })
        version = hello.get("protocolVersion")
        if not isinstance(version, str) or not version.isascii() or not version.isprintable() or not version:
            raise _Failure("Sorftime 未确认 MCP 协议版本。")
        self._headers["MCP-Protocol-Version"] = version
        self._rpc("notifications/initialized", {}, notify=True)

    def _rpc(self, method, params, notify=False):
        payload = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            self._counter += 1
            payload["id"] = self._counter
        try:
            request = Request(self._url, json.dumps(payload, allow_nan=False).encode(), self._headers)
            deadline = monotonic() + _TIMEOUT
            with self._opener.open(request, timeout=_TIMEOUT) as response:
                session = response.headers.get("Mcp-Session-Id")
                if session:
                    if not session.isascii() or not session.isprintable():
                        raise _Failure("Sorftime 返回的会话无效。")
                    self._headers["Mcp-Session-Id"] = session
                if notify:
                    return
                reply = _read_reply(response, payload["id"], deadline)
            if (reply.get("id") != payload["id"] or "error" in reply
                    or not isinstance(reply.get("result"), dict)):
                raise _Failure("Sorftime 未返回对应的查询结果，请检查连接或查询条件。")
            return reply["result"]
        except _Failure:
            raise
        except HTTPError as exc:
            exc.close()
            raise _Failure("Sorftime 拒绝请求，请检查本机连接和服务权限。") from None
        except TimeoutError:
            raise _Failure("Sorftime 请求超时，请稍后重试。") from None
        except Exception:
            raise _Failure("Sorftime 连接异常或响应格式无效，请检查本机配置和网络。") from None

    def tool_names(self):
        tools = self._rpc("tools/list", {}).get("tools")
        if not isinstance(tools, list):
            raise _Failure("Sorftime 未返回接口清单。")
        return [t["name"] for t in tools if isinstance(t, dict) and isinstance(t.get("name"), str)]

    def call(self, name, /, **args):
        # keyword_search_from_name 同时有名为 name 的业务参数。
        if not isinstance(name, str) or name not in _SITE:
            raise _Failure("仅支持已启用的 Sorftime 只读查询。")
        site = _SITE[name]
        for key in args:
            if key.lower().endswith("site") and (key != site or args[key] != self._market):
                raise _Failure("Sorftime 查询参数与当前站点不一致。")
        if site:
            args[site] = self._market
        result = self._rpc("tools/call", {"name": name, "arguments": args})
        try:
            text = result["content"][0]["text"]
            if not isinstance(text, str):
                raise _Failure("Sorftime 返回的数据格式无效。")
            if (result.get("isError") or not text.lstrip().startswith("{")) and (
                    "积分不足" in text or "额度不足" in text):
                raise _Failure("Sorftime 积分不足，请检查账户额度。")
            if result.get("isError"):
                raise _Failure("Sorftime 查询失败，请检查权限和查询条件。")
            document = json.loads(text)
            if isinstance(document, dict) and "data" in document:
                return document
        except _Failure:
            raise
        except (KeyError, IndexError, TypeError, ValueError, RecursionError):
            pass
        raise _Failure("Sorftime 未返回可识别的数据，请核实接口和查询条件。")
