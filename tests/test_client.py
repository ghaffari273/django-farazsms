import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from django_farazsms import (
    FarazSmsAPIError,
    FarazSmsClient,
    FarazSmsConfigurationError,
    FarazSmsNetworkError,
)

from .helpers import FakeTransport


class SendSimpleTests(unittest.TestCase):
    def test_send_simple_posts_json_with_api_key(self):
        t = FakeTransport()
        client = FarazSmsClient("test-key", line_number="90008361", transport=t)
        res = client.send_simple("hello", ["09120000000", "09120000002"])
        call = t.last
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], "https://api.iranpayamak.com/ws/v1/sms/simple")
        self.assertEqual(call["headers"]["Api-Key"], "test-key")
        self.assertEqual(call["headers"]["Content-Type"], "application/json")
        self.assertEqual(call["headers"]["Accept"], "application/json")
        self.assertEqual(
            call["body"],
            {
                "text": "hello",
                "recipients": ["09120000000", "09120000002"],
                "line_number": "90008361",
                "number_format": "english",
            },
        )
        self.assertEqual(res["data"]["id"], 42)

    def test_send_simple_accepts_single_and_comma_separated_numbers(self):
        t = FakeTransport()
        client = FarazSmsClient("k", line_number="90008361", transport=t)
        client.send_simple("x", "09120000000")
        self.assertEqual(t.last["body"]["recipients"], ["09120000000"])
        client.send_simple("x", "09120000000, 09120000002")
        self.assertEqual(t.last["body"]["recipients"], ["09120000000", "09120000002"])

    def test_send_simple_phonebooks_schedule_and_overrides(self):
        t = FakeTransport()
        client = FarazSmsClient("k", line_number="90008361", transport=t)
        client.send_simple(
            "x",
            selected_phone_books=[{"id": 1, "offset": 0, "limit": 10}],
            line_number="3000505",
            number_format="persian",
            schedule="2026-03-20T10:00:00Z",
            idempotency_key="abc-123",
        )
        self.assertEqual(
            t.last["body"],
            {
                "text": "x",
                "selectedPhoneBooks": [{"id": 1, "offset": 0, "limit": 10}],
                "line_number": "3000505",
                "number_format": "persian",
                "schedule": "2026-03-20T10:00:00Z",
            },
        )
        self.assertEqual(t.last["headers"]["Idempotency-Key"], "abc-123")

    def test_send_simple_validation(self):
        client = FarazSmsClient("k", line_number="90008361", transport=FakeTransport())
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_simple("", "09120000000")
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_simple("x")
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_simple("x", [])

    def test_missing_line_number(self):
        client = FarazSmsClient("k", transport=FakeTransport())
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_simple("x", "09120000000")


class SendPatternTests(unittest.TestCase):
    def test_send_pattern_body(self):
        t = FakeTransport()
        client = FarazSmsClient("k", line_number="50002178584000", number_format="persian", transport=t)
        client.send_pattern("SJ3FgPrE0C", "09120000000", {"var1": 1, "var2": "2"})
        self.assertEqual(t.last["url"], "https://api.iranpayamak.com/ws/v1/sms/pattern")
        self.assertEqual(t.last["method"], "POST")
        self.assertEqual(
            t.last["body"],
            {
                "code": "SJ3FgPrE0C",
                "recipient": "09120000000",
                "attributes": {"var1": "1", "var2": "2"},
                "line_number": "50002178584000",
                "number_format": "persian",
            },
        )

    def test_send_pattern_validation(self):
        client = FarazSmsClient("k", line_number="90008361", transport=FakeTransport())
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_pattern("", "09120000000")
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_pattern("c", "")

    def test_warnings_are_returned(self):
        t = FakeTransport(
            body={
                "status": "success",
                "data": {"id": 1},
                "message": "",
                "warnings": [{"code": "service_pattern_on_non_service_line"}],
            }
        )
        client = FarazSmsClient("k", line_number="90008361", transport=t)
        res = client.send_pattern("c", "09120000000")
        self.assertEqual(res["warnings"][0]["code"], "service_pattern_on_non_service_line")


class AccountTests(unittest.TestCase):
    def test_get_balance(self):
        t = FakeTransport(
            body={
                "status": "success",
                "message": None,
                "data": {"balanceAmount": 5000, "balanceCount": 25, "details": []},
            }
        )
        client = FarazSmsClient("k", transport=t)
        res = client.get_balance()
        self.assertEqual(t.last["method"], "GET")
        self.assertEqual(t.last["url"], "https://api.iranpayamak.com/ws/v1/account/balance")
        self.assertIsNone(t.last["body"])
        self.assertNotIn("Content-Type", t.last["headers"])
        self.assertEqual(res["data"]["balanceAmount"], 5000)

    def test_get_lines_with_filters(self):
        t = FakeTransport(body={"status": "success", "data": [], "message": ""})
        client = FarazSmsClient("k", transport=t)
        client.get_lines()
        self.assertEqual(t.last["url"], "https://api.iranpayamak.com/ws/v1/lines/accessible")
        client.get_lines(search="021 000", is_dedicated=True)
        self.assertEqual(
            t.last["url"],
            "https://api.iranpayamak.com/ws/v1/lines/accessible?search=021+000&is_dedicated=1",
        )

    def test_custom_base_url(self):
        t = FakeTransport()
        FarazSmsClient("k", base_url="https://example.test/", transport=t).get_balance()
        self.assertEqual(t.last["url"], "https://example.test/ws/v1/account/balance")


class ConfigAndErrorTests(unittest.TestCase):
    def test_api_key_required(self):
        with self.assertRaises(FarazSmsConfigurationError):
            FarazSmsClient("")

    def test_invalid_number_format(self):
        with self.assertRaises(FarazSmsConfigurationError):
            FarazSmsClient("k", number_format="arabic")
        client = FarazSmsClient("k", line_number="90008361", transport=FakeTransport())
        with self.assertRaises(FarazSmsConfigurationError):
            client.send_simple("x", "09120000000", number_format="latin")

    def test_http_401(self):
        t = FakeTransport(status=401, body={"status": "error", "data": None, "message": "Unauthorized"})
        client = FarazSmsClient("bad", transport=t)
        with self.assertRaises(FarazSmsAPIError) as ctx:
            client.get_balance()
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.message, "Unauthorized")

    def test_status_error_on_http_200(self):
        t = FakeTransport(body={"status": "error", "data": None, "message": "Invalid line"})
        client = FarazSmsClient("k", line_number="1", transport=t)
        with self.assertRaisesRegex(FarazSmsAPIError, "Invalid line"):
            client.send_simple("x", "09120000000")

    def test_non_json_error(self):
        t = FakeTransport(status=502, body="<html>Bad gateway</html>")
        client = FarazSmsClient("k", transport=t)
        with self.assertRaisesRegex(FarazSmsAPIError, "HTTP 502"):
            client.get_balance()

    def test_network_error(self):
        def broken(*args):
            raise OSError("connection refused")

        client = FarazSmsClient("k", transport=broken)
        with self.assertRaises(FarazSmsNetworkError):
            client.get_balance()


class _Handler(BaseHTTPRequestHandler):
    received = []

    def _reply(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        _Handler.received.append(
            {"path": self.path, "api_key": self.headers.get("Api-Key"), "body": body, "method": self.command}
        )
        if self.headers.get("Api-Key") == "bad":
            self.send_response(401)
            payload = {"status": "error", "data": None, "message": "Unauthorized"}
        else:
            self.send_response(200)
            payload = {"status": "success", "data": {"id": 9}, "message": ""}
        data = json.dumps(payload).encode("utf-8")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _reply
    do_POST = _reply

    def log_message(self, *args):  # silence
        pass


class UrllibTransportTests(unittest.TestCase):
    """Exercise the real urllib transport against a local HTTP server."""

    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_real_post(self):
        client = FarazSmsClient("good", line_number="90008361", base_url=self.base)
        res = client.send_simple("سلام", "09120000000")
        self.assertEqual(res["data"]["id"], 9)
        last = _Handler.received[-1]
        self.assertEqual(last["path"], "/ws/v1/sms/simple")
        self.assertEqual(last["api_key"], "good")
        self.assertEqual(json.loads(last["body"].decode("utf-8"))["text"], "سلام")

    def test_real_401(self):
        client = FarazSmsClient("bad", base_url=self.base)
        with self.assertRaises(FarazSmsAPIError) as ctx:
            client.get_balance()
        self.assertEqual(ctx.exception.status_code, 401)

    def test_connection_refused(self):
        client = FarazSmsClient("k", base_url="http://127.0.0.1:9", timeout=2)
        with self.assertRaises(FarazSmsNetworkError):
            client.get_balance()


if __name__ == "__main__":
    unittest.main()
