import os
import unittest
from unittest import mock

import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        SECRET_KEY="test",
        INSTALLED_APPS=[],
        FARAZSMS_API_KEY="settings-key",
        FARAZSMS_LINE_NUMBER="90008361",
        FARAZSMS_NUMBER_FORMAT="persian",
        USE_TZ=True,
    )
    django.setup()

from django.test import override_settings  # noqa: E402

import django_farazsms  # noqa: E402
from django_farazsms import FarazSmsConfigurationError, get_client, send_otp, send_sms  # noqa: E402


class SettingsTests(unittest.TestCase):
    def test_client_from_settings(self):
        client = get_client()
        self.assertEqual(client.api_key, "settings-key")
        self.assertEqual(client.line_number, "90008361")
        self.assertEqual(client.number_format, "persian")
        self.assertEqual(client.base_url, "https://api.iranpayamak.com")

    @override_settings(FARAZSMS_BASE_URL="https://example.test", FARAZSMS_TIMEOUT=5)
    def test_base_url_and_timeout_from_settings(self):
        client = get_client()
        self.assertEqual(client.base_url, "https://example.test")
        self.assertEqual(client.timeout, 5)

    @override_settings(FARAZSMS_API_KEY=None)
    def test_missing_api_key(self):
        with self.assertRaises(FarazSmsConfigurationError):
            get_client()

    def test_overrides(self):
        client = get_client(api_key="other", line_number="3000505")
        self.assertEqual(client.api_key, "other")
        self.assertEqual(client.line_number, "3000505")


class ShortcutTests(unittest.TestCase):
    def _patched_client(self):
        calls = []

        def transport(method, url, headers, data, timeout):
            import json

            calls.append((method, url, headers, json.loads(data) if data else None))
            return 200, b'{"status": "success", "data": {"id": 3}, "message": ""}'

        client = get_client(transport=transport)
        return client, calls

    def test_send_sms_shortcut(self):
        client, calls = self._patched_client()
        with mock.patch("django_farazsms.shortcuts.get_client", return_value=client):
            res = send_sms("09120000000", "hello")
        self.assertEqual(res["data"]["id"], 3)
        method, url, headers, body = calls[0]
        self.assertEqual(url, "https://api.iranpayamak.com/ws/v1/sms/simple")
        self.assertEqual(headers["Api-Key"], "settings-key")
        self.assertEqual(body["recipients"], ["09120000000"])
        self.assertEqual(body["number_format"], "persian")

    def test_send_otp_generates_code(self):
        client, calls = self._patched_client()
        with mock.patch("django_farazsms.shortcuts.get_client", return_value=client):
            res = send_otp("09120000000", "PATTERN1")
        self.assertEqual(len(res["otp"]), 5)
        self.assertTrue(res["otp"].isdigit())
        method, url, headers, body = calls[0]
        self.assertEqual(url, "https://api.iranpayamak.com/ws/v1/sms/pattern")
        self.assertEqual(body["code"], "PATTERN1")
        self.assertEqual(body["attributes"], {"code": res["otp"]})
        self.assertEqual(body["line_number"], "90008361")

    def test_send_otp_custom_code_and_attribute(self):
        client, calls = self._patched_client()
        with mock.patch("django_farazsms.shortcuts.get_client", return_value=client):
            res = send_otp("09120000000", "PATTERN1", otp=4321, attribute="token", extra_attributes={"name": "Ali"})
        self.assertEqual(res["otp"], "4321")
        self.assertEqual(calls[0][3]["attributes"], {"name": "Ali", "token": "4321"})

    def test_generate_otp_length_bounds(self):
        self.assertEqual(len(django_farazsms.generate_otp(6)), 6)
        with self.assertRaises(ValueError):
            django_farazsms.generate_otp(2)

    def test_version(self):
        self.assertEqual(django_farazsms.__version__, "1.0.0")
