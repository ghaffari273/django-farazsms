"""Official Django / Python client for the Faraz SMS web service.

https://farazsms.com · https://docs.farazsms.com
"""

from .client import DEFAULT_BASE_URL, FarazSmsClient
from .conf import get_client
from .exceptions import (
    FarazSmsAPIError,
    FarazSmsConfigurationError,
    FarazSmsError,
    FarazSmsNetworkError,
)
from .shortcuts import generate_otp, get_balance, get_lines, send_otp, send_pattern, send_sms

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_BASE_URL",
    "FarazSmsClient",
    "FarazSmsAPIError",
    "FarazSmsConfigurationError",
    "FarazSmsError",
    "FarazSmsNetworkError",
    "generate_otp",
    "get_balance",
    "get_client",
    "get_lines",
    "send_otp",
    "send_pattern",
    "send_sms",
    "__version__",
]
