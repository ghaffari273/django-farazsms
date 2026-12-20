# django-farazsms

Official **Django** integration and Python client for the [Faraz SMS](https://farazsms.com) web service.

- `FarazSmsClient` with `send_simple`, `send_pattern`, `get_balance`, `get_lines`
- Django settings integration (`FARAZSMS_API_KEY`, `FARAZSMS_LINE_NUMBER`, `FARAZSMS_NUMBER_FORMAT`, `FARAZSMS_BASE_URL`)
- Shortcuts: `send_sms`, `send_pattern`, `send_otp`, `get_balance`, `get_lines`
- No HTTP dependency (standard-library `urllib`), typed exceptions, Python 3.9+, Django 4.2+

The package talks to the official Faraz SMS REST API at `https://api.iranpayamak.com`
using the `Api-Key: <YOUR_API_KEY>` header and JSON bodies.

## Installation

```bash
pip install django-farazsms
```

## Get an API key

Sign in to your Faraz SMS panel and create a key under **«خدمات و وب‌سرویس» → «لیست کلیدهای دسترسی»**.

## Django settings

```python
# settings.py
FARAZSMS_API_KEY = os.environ["FARAZSMS_API_KEY"]
FARAZSMS_LINE_NUMBER = "90008361"      # default sender line
FARAZSMS_NUMBER_FORMAT = "english"     # "english" (default) or "persian"
FARAZSMS_BASE_URL = "https://api.iranpayamak.com"  # optional
FARAZSMS_TIMEOUT = 30                  # optional, seconds
```

Adding the app to `INSTALLED_APPS` is not required.

## Quickstart (Django shortcuts)

```python
from django_farazsms import send_sms, send_otp, get_balance

# Plain text SMS
send_sms("09120000000", "سفارش شما ثبت شد")
send_sms(["09120000000", "09120000002"], "پیام گروهی")

# One-time code via an approved pattern (fastest and most reliable method)
result = send_otp("09120000000", pattern_code="YOUR_PATTERN_CODE")
otp = result["otp"]   # store it (hashed) and compare with the user's input

balance = get_balance()["data"]
```

## Using the client directly

```python
from django_farazsms import FarazSmsClient

client = FarazSmsClient(api_key="YOUR_API_KEY", line_number="90008361")

# Simple SMS — POST /ws/v1/sms/simple
client.send_simple("متن پیام شما", ["09120000000", "09120000002"])
client.send_simple("متن پیام شما", selected_phone_books=[{"id": 123}])

# Pattern SMS — POST /ws/v1/sms/pattern
client.send_pattern(
    code="SJ3FgPrE0C",
    recipient="09120000000",
    attributes={"var1": "1", "var2": "2"},
)

# Balance — GET /ws/v1/account/balance
client.get_balance()

# Lines — GET /ws/v1/lines/accessible
client.get_lines(is_dedicated=True)
```

## API

| Method | Endpoint | Notes |
| --- | --- | --- |
| `send_simple(text, recipients=None, ..., selected_phone_books=None)` | `POST /ws/v1/sms/simple` | Provide `recipients` or `selected_phone_books`. `schedule` and `idempotency_key` supported. |
| `send_pattern(code, recipient, attributes=None, ...)` | `POST /ws/v1/sms/pattern` | Pattern variables are sent as strings. |
| `get_balance()` | `GET /ws/v1/account/balance` | `data`: `balanceAmount`, `balanceCount`, `details`. |
| `get_lines(search=None, is_dedicated=None)` | `GET /ws/v1/lines/accessible` | Optional filters. |
| `request(method, path, body=None)` | any | Low-level helper. |

Responses are the API envelope `{"status": "success" | "error", "data": ..., "message": ...}`.
Pattern responses may include an optional top-level `warnings` list (for example when a
service/OTP pattern is sent from a non-service line).

## Errors

| Exception | When |
| --- | --- |
| `FarazSmsConfigurationError` | Missing API key, missing line number, invalid input. |
| `FarazSmsAPIError` | Non-2xx HTTP response or `status: "error"`. Has `status_code` and `response`. |
| `FarazSmsNetworkError` | Network failure or timeout. |

All inherit from `FarazSmsError`.

```python
from django_farazsms import FarazSmsAPIError, send_sms

try:
    send_sms("09120000000", "hello")
except FarazSmsAPIError as exc:
    print(exc.status_code, exc.message)
```

## Development

```bash
pip install -e ".[dev]"
python -m unittest discover -v
pytest
python -m build
```

## Links

- Website: <https://farazsms.com>
- Documentation: <https://docs.farazsms.com>
- Web service reference: <https://panel.iranpayamak.com/web-service/docs>

## License

MIT © Faraz SMS
