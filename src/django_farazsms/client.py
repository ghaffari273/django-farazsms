"""HTTP client for the official Faraz SMS REST API.

Base URL: ``https://api.iranpayamak.com``
Authentication: ``Api-Key: <YOUR_API_KEY>`` header
Body: JSON (``Content-Type: application/json``)
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

from .exceptions import (
    FarazSmsAPIError,
    FarazSmsConfigurationError,
    FarazSmsNetworkError,
)

DEFAULT_BASE_URL = "https://api.iranpayamak.com"
DEFAULT_TIMEOUT = 30.0
DEFAULT_NUMBER_FORMAT = "english"
NUMBER_FORMATS = ("english", "persian")
USER_AGENT = "django-farazsms/1.0.0"

ENDPOINT_SIMPLE = "/ws/v1/sms/simple"
ENDPOINT_PATTERN = "/ws/v1/sms/pattern"
ENDPOINT_BALANCE = "/ws/v1/account/balance"
ENDPOINT_LINES = "/ws/v1/lines/accessible"

#: A transport receives (method, url, headers, body_bytes, timeout) and returns
#: (status_code, response_bytes). Used to inject fakes in tests.
Transport = Callable[[str, str, Dict[str, str], Optional[bytes], float], Tuple[int, bytes]]

RecipientInput = Union[str, Sequence[str]]


def _urllib_transport(
    method: str, url: str, headers: Dict[str, str], body: Optional[bytes], timeout: float
) -> Tuple[int, bytes]:
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        try:
            payload = exc.read()
        except Exception:  # pragma: no cover - defensive
            payload = b""
        return exc.code, payload


def normalize_recipients(recipients: RecipientInput) -> List[str]:
    """Accept a single number, a comma separated string, or a sequence of numbers."""
    if isinstance(recipients, str):
        items: Iterable[str] = recipients.split(",")
    elif isinstance(recipients, Iterable):
        items = recipients
    else:
        raise FarazSmsConfigurationError(
            "'recipients' must be a phone number or a list of phone numbers."
        )
    result = [str(item).strip() for item in items if str(item).strip()]
    if not result:
        raise FarazSmsConfigurationError("'recipients' must contain at least one phone number.")
    return result


class FarazSmsClient:
    """Client for the Faraz SMS web service.

    Args:
        api_key: API key created in the panel (sent as the ``Api-Key`` header).
        line_number: Default sender line used when a call omits ``line_number``.
        number_format: Default digit format, ``"english"`` or ``"persian"``.
        base_url: API base URL. Defaults to ``https://api.iranpayamak.com``.
        timeout: Request timeout in seconds.
        transport: Optional custom transport (for tests).
    """

    def __init__(
        self,
        api_key: str,
        line_number: Optional[str] = None,
        number_format: str = DEFAULT_NUMBER_FORMAT,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        transport: Optional[Transport] = None,
    ) -> None:
        if not api_key or not str(api_key).strip():
            raise FarazSmsConfigurationError(
                "Faraz SMS API key is required. Set FARAZSMS_API_KEY or pass api_key."
            )
        if number_format not in NUMBER_FORMATS:
            raise FarazSmsConfigurationError(
                "number_format must be one of: " + ", ".join(NUMBER_FORMATS)
            )
        self.api_key = str(api_key).strip()
        self.line_number = str(line_number) if line_number else None
        self.number_format = number_format
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self._transport: Transport = transport or _urllib_transport

    # ------------------------------------------------------------------ sends
    def send_simple(
        self,
        text: str,
        recipients: Optional[RecipientInput] = None,
        line_number: Optional[str] = None,
        number_format: Optional[str] = None,
        schedule: Optional[str] = None,
        selected_phone_books: Optional[Sequence[Mapping[str, Any]]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a plain text SMS — ``POST /ws/v1/sms/simple``.

        Provide exactly one of ``recipients`` or ``selected_phone_books``.
        """
        if not text:
            raise FarazSmsConfigurationError("send_simple: 'text' is required.")
        numbers = normalize_recipients(recipients) if recipients else []
        phone_books = list(selected_phone_books or [])
        if not numbers and not phone_books:
            raise FarazSmsConfigurationError(
                "send_simple: provide 'recipients' or 'selected_phone_books'."
            )
        body: Dict[str, Any] = {
            "text": text,
            "line_number": self._resolve_line(line_number, "send_simple"),
            "number_format": self._resolve_format(number_format),
        }
        if numbers:
            body["recipients"] = numbers
        if phone_books:
            body["selectedPhoneBooks"] = [dict(pb) for pb in phone_books]
        if schedule is not None:
            body["schedule"] = schedule
        return self.request("POST", ENDPOINT_SIMPLE, body, idempotency_key=idempotency_key)

    def send_pattern(
        self,
        code: str,
        recipient: str,
        attributes: Optional[Mapping[str, Any]] = None,
        line_number: Optional[str] = None,
        number_format: Optional[str] = None,
        schedule: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a pattern-based SMS (e.g. OTP) — ``POST /ws/v1/sms/pattern``."""
        if not code:
            raise FarazSmsConfigurationError("send_pattern: 'code' is required.")
        if not recipient:
            raise FarazSmsConfigurationError("send_pattern: 'recipient' is required.")
        body: Dict[str, Any] = {
            "code": str(code),
            "recipient": str(recipient).strip(),
            "attributes": {str(k): str(v) for k, v in (attributes or {}).items()},
            "line_number": self._resolve_line(line_number, "send_pattern"),
            "number_format": self._resolve_format(number_format),
        }
        if schedule is not None:
            body["schedule"] = schedule
        return self.request("POST", ENDPOINT_PATTERN, body, idempotency_key=idempotency_key)

    # ---------------------------------------------------------------- account
    def get_balance(self) -> Dict[str, Any]:
        """Get the account balance — ``GET /ws/v1/account/balance``."""
        return self.request("GET", ENDPOINT_BALANCE)

    def get_lines(
        self, search: Optional[str] = None, is_dedicated: Optional[bool] = None
    ) -> Dict[str, Any]:
        """List accessible sender lines — ``GET /ws/v1/lines/accessible``."""
        query: Dict[str, str] = {}
        if search is not None:
            query["search"] = search
        if is_dedicated is not None:
            query["is_dedicated"] = "1" if is_dedicated else "0"
        path = ENDPOINT_LINES
        if query:
            path += "?" + urllib.parse.urlencode(query)
        return self.request("GET", path)

    # -------------------------------------------------------------- low level
    def request(
        self,
        method: str,
        path: str,
        body: Optional[Mapping[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Perform a request against any Faraz SMS endpoint and return the parsed envelope."""
        url = self.base_url + (path if path.startswith("/") else "/" + path)
        headers = {
            "Api-Key": self.api_key,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        data: Optional[bytes] = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        try:
            status_code, raw = self._transport(method.upper(), url, headers, data, self.timeout)
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
            raise FarazSmsNetworkError("Faraz SMS request failed: %s" % exc) from exc

        if isinstance(raw, (bytes, bytearray)):
            text = raw.decode("utf-8", errors="replace")
        else:
            text = str(raw or "")
        parsed: Any = None
        if text.strip():
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = text

        api_status = parsed.get("status") if isinstance(parsed, dict) else None
        if not (200 <= int(status_code) < 300) or api_status == "error":
            message = None
            if isinstance(parsed, dict) and isinstance(parsed.get("message"), str):
                message = parsed.get("message") or None
            if not message:
                message = "Faraz SMS API error (HTTP %s)" % status_code
            raise FarazSmsAPIError(message, status_code=int(status_code), response=parsed)

        if isinstance(parsed, dict):
            return parsed
        return {"status": "success", "data": parsed, "message": None}

    # ---------------------------------------------------------------- helpers
    def _resolve_line(self, line_number: Optional[str], method: str) -> str:
        line = line_number or self.line_number
        if not line:
            raise FarazSmsConfigurationError(
                "%s: 'line_number' is required (pass it per call or set FARAZSMS_LINE_NUMBER)."
                % method
            )
        return str(line)

    def _resolve_format(self, number_format: Optional[str]) -> str:
        fmt = number_format or self.number_format
        if fmt not in NUMBER_FORMATS:
            raise FarazSmsConfigurationError(
                "number_format must be one of: " + ", ".join(NUMBER_FORMATS)
            )
        return fmt
