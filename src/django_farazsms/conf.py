"""Django settings integration.

Settings (all optional except ``FARAZSMS_API_KEY``):

* ``FARAZSMS_API_KEY`` — API key sent as the ``Api-Key`` header (required).
* ``FARAZSMS_LINE_NUMBER`` — default sender line.
* ``FARAZSMS_NUMBER_FORMAT`` — ``"english"`` (default) or ``"persian"``.
* ``FARAZSMS_BASE_URL`` — defaults to ``https://api.iranpayamak.com``.
* ``FARAZSMS_TIMEOUT`` — request timeout in seconds (default 30).
"""

from __future__ import annotations

from typing import Any, Optional

from .client import DEFAULT_BASE_URL, DEFAULT_NUMBER_FORMAT, DEFAULT_TIMEOUT, FarazSmsClient
from .exceptions import FarazSmsConfigurationError


def get_setting(name: str, default: Any = None) -> Any:
    """Read a Django setting, falling back to ``default`` when Django is not configured."""
    try:
        from django.conf import settings

        return getattr(settings, name, default)
    except Exception:  # Django missing or settings not configured
        return default


def get_client(
    api_key: Optional[str] = None,
    line_number: Optional[str] = None,
    **overrides: Any,
) -> FarazSmsClient:
    """Build a :class:`FarazSmsClient` from Django settings, with optional overrides."""
    key = api_key or get_setting("FARAZSMS_API_KEY")
    if not key:
        raise FarazSmsConfigurationError(
            "FARAZSMS_API_KEY is not set. Add it to your Django settings."
        )
    kwargs = {
        "line_number": line_number or get_setting("FARAZSMS_LINE_NUMBER"),
        "number_format": get_setting("FARAZSMS_NUMBER_FORMAT", DEFAULT_NUMBER_FORMAT)
        or DEFAULT_NUMBER_FORMAT,
        "base_url": get_setting("FARAZSMS_BASE_URL", DEFAULT_BASE_URL) or DEFAULT_BASE_URL,
        "timeout": get_setting("FARAZSMS_TIMEOUT", DEFAULT_TIMEOUT) or DEFAULT_TIMEOUT,
    }
    kwargs.update(overrides)
    return FarazSmsClient(api_key=key, **kwargs)
