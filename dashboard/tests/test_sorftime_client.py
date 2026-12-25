"""离线验证 Sorftime 只读客户端。所有响应和连接设置均为模拟值。"""

import io
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from dashboard import sorftime_client as sf


HOST = "https://mcp.sorftime.com"
URL = HOST + "/?test=private-example"


def reply(number, result, *, stream=False, session=None):
    body = json.dumps({"jsonrpc": "2.0", "id": number, "result": result}).encode()
    if stream:
        body = (b': comment\n\ndata: {"method":"notifications/progress"}\n\n'
                b'event: message\r\ndata: ' + body + b'\r\n\r\n')
    response = io.BytesIO(body)
    response.headers = {"Content-Type": "text/event-stream; charset=utf-8" if stream else "application/json"}
    if session:
        response.headers["Mcp-Session-Id"] = session
    return response


def answer(number, data, **options):
    return reply(number, {"content": [{"type": "text", "text": json.dumps(data)}]}, **options)


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.opener = Mock()
        self.open = self.opener.open
        self.builder = self.enterContext(patch.object(sf, "build_opener", return_value=self.opener))
        self.config = self.enterContext(patch.object(sf.Path, "read_text", return_value=(
            '[mcp_servers.Sorftime]\nenabled = true\nurl = "' + URL + '"\n')))

    def client(self, *messages):
        self.open.side_effect = [
            reply(1, {"protocolVersion": "2025-03-26"}, session="local-session", stream=True),
            reply(None, {}), *messages,
        ]
        return sf.Client()

    def test_handshake_session_and_both_encodings(self):
        result = {"doc": {"keyword": "ABA"}, "data": {"keyword": "test"}}
        client = self.client(reply(2, {"tools": [{"name": "keyword_detail"}]}), answer(3, result, stream=True),
                             answer(4, {"data": []}))
        self.assertEqual(client.tool_names(), ["keyword_detail"])
        self.assertEqual(client.call("keyword_detail", keyword="test"), result)
        self.assertEqual(client.call("category_keywords", node_id="10"), {"data": []})
        requests = [c.args[0] for c in self.open.call_args_list]
        payloads = [json.loads(r.data) for r in requests]
        self.assertEqual([x["method"] for x in payloads],
                         ["initialize", "notifications/initialized", "tools/list", "tools/call", "tools/call"])
        self.assertNotIn("id", payloads[1])
        self.assertEqual(payloads[3]["params"]["arguments"], {"keyword": "test", "keyword_support_site": "US"})
        self.assertEqual(payloads[4]["params"]["arguments"]["amz_site"], "US")
        for request in requests[1:]:
            headers = {key.lower(): value for key, value in request.header_items()}
            self.assertEqual(headers["mcp-session-id"], "local-session")
            self.assertEqual(headers["mcp-protocol-version"], "2025-03-26")
        self.assertIsNone(self.builder.call_args.args[0].redirect_request(None))

    def test_reject_other_hosts_protocols_and_disabled_entries(self):
        for address in (HOST + ":444", HOST + ".example.com", "http://mcp.sorftime.com",
                        "https://other@mcp.sorftime.com", HOST + "@other.invalid"):
            with self.subTest(address=address):
                self.config.return_value = f'[mcp_servers.sorftime]\nurl = "{address}"'
                with self.assertRaisesRegex(ValueError, "配置"):
                    sf.Client()
        self.config.return_value = f'[mcp_servers.sorftime]\nenabled = false\nurl = "{URL}"'
        with self.assertRaisesRegex(ValueError, "配置"):
            sf.Client()
        self.open.assert_not_called()

    def test_reject_non_us_or_writer_without_transport(self):
        c = self.client()
        for name, args in [("favorite_keyword", {}), ("product_search", {"amz_site": "CA"}),
                           ("keyword_trend", {"keyword_support_site": "GB"}), ("get_time", {"site": "DE"})]:
            with self.assertRaises(ValueError):
                c.call(name, **args)
        self.assertEqual(self.open.call_count, 2)

    def test_name_is_also_a_search_parameter(self):
        c = self.client(answer(2, {"data": []}))
        self.assertEqual(c.call("keyword_search_from_name", name="hinge"), {"data": []})
        payload = json.loads(self.open.call_args.args[0].data)
        self.assertEqual(payload["params"]["arguments"], {"name": "hinge", "keyword_support_site": "US"})

    def test_error_messages_do_not_expose_url(self):
        cases = [HTTPError(URL, 302, URL, {}, None), TimeoutError(URL), OSError(URL),
                 reply(2, {"isError": True, "content": [{"text": URL}]}),
                 reply(2, {"content": [{"text": "积分不足" + URL}]}),
                 reply(3, {"data": URL}), reply(2, {"content": [{"text": URL}]})]
        for case in cases:
            client = self.client(case)
            with self.assertRaises(ValueError) as caught:
                client.call("common_usage_query")
            self.assertNotIn("private-example", str(caught.exception))
            self.assertNotIn("mcp.sorftime", str(caught.exception))

    def test_size_limit_and_stream_ending(self):
        for stream in (True, False):
            client = self.client(answer(2, {"data": "1234" * 25}, stream=stream))
            with patch.object(sf, "_MAX_BYTES", 64), self.assertRaisesRegex(ValueError, "过大"):
                client.call("get_time")
        client = self.client(answer(7, {"data": "out-of-order"}, stream=True))
        with self.assertRaisesRegex(ValueError, "提前结束"):
            client.call("get_time")
