"""Exceptions raised by django-farazsms."""

from __future__ import annotations

from typing import Any


class FarazSmsError(Exception):
    """Base class for all Faraz SMS errors."""


class FarazSmsConfigurationError(FarazSmsError):
    """Raised when the client is misconfigured or call input is invalid."""


class FarazSmsAPIError(FarazSmsError):
    """Raised when the API returns an HTTP error or ``status: "error"``.

    Attributes:
        status_code: HTTP status code (0 when unknown).
        response: Parsed response body, when available.
        message: Human readable error message.
    """

    def __init__(self, message: str, status_code: int = 0, response: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response = response


class FarazSmsNetworkError(FarazSmsError):
    """Raised when the request fails at the network level or times out."""
