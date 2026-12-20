"""Convenience shortcuts that use the Django settings."""

from __future__ import annotations

import secrets
from typing import Any, Dict, Mapping, Optional, Sequence, Union

from .client import RecipientInput
from .conf import get_client


def send_sms(
    recipients: RecipientInput,
    text: str,
    line_number: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Send a plain text SMS using the configured client (``POST /ws/v1/sms/simple``)."""
    return get_client().send_simple(
        text=text, recipients=recipients, line_number=line_number, **kwargs
    )


def send_pattern(
    code: str,
    recipient: str,
    attributes: Optional[Mapping[str, Any]] = None,
    line_number: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Send a pattern SMS using the configured client (``POST /ws/v1/sms/pattern``)."""
    return get_client().send_pattern(
        code=code,
        recipient=recipient,
        attributes=attributes,
        line_number=line_number,
        **kwargs,
    )


def generate_otp(length: int = 5) -> str:
    """Generate a numeric one-time code of ``length`` digits using a secure RNG."""
    if length < 4 or length > 10:
        raise ValueError("OTP length must be between 4 and 10.")
    return "".join(secrets.choice("0123456789") for _ in range(length))


def send_otp(
    recipient: str,
    pattern_code: str,
    otp: Optional[Union[str, int]] = None,
    attribute: str = "code",
    extra_attributes: Optional[Mapping[str, Any]] = None,
    line_number: Optional[str] = None,
    length: int = 5,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Send a one-time code through an approved pattern (``POST /ws/v1/sms/pattern``).

    When ``otp`` is omitted a numeric code is generated. The returned dict is the API
    response with an extra ``"otp"`` key holding the code that was sent, so you can
    store it (hashed) and verify the user's input later.

    Pattern sending is the fastest and most reliable method; use a service line for OTP.
    """
    code = str(otp) if otp is not None else generate_otp(length)
    attributes: Dict[str, Any] = dict(extra_attributes or {})
    attributes[attribute] = code
    response = get_client().send_pattern(
        code=pattern_code,
        recipient=recipient,
        attributes=attributes,
        line_number=line_number,
        **kwargs,
    )
    result = dict(response)
    result["otp"] = code
    return result


def get_balance() -> Dict[str, Any]:
    """Get the account balance using the configured client."""
    return get_client().get_balance()


def get_lines(
    search: Optional[str] = None, is_dedicated: Optional[bool] = None
) -> Dict[str, Any]:
    """List accessible sender lines using the configured client."""
    return get_client().get_lines(search=search, is_dedicated=is_dedicated)
