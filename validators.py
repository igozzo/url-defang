"""Regex-based validators for domains, URLs, IPv4, and IPv6 addresses.

All validation is performed locally — no network connections are made.
"""

import ipaddress
import re
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# Compiled regex patterns
# ---------------------------------------------------------------------------

DOMAIN_REGEX = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)

IPV4_REGEX = re.compile(
    r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$"
)

# ---------------------------------------------------------------------------
# Public validators
# ---------------------------------------------------------------------------


def is_valid_domain(value: str) -> bool:
    """Check if *value* is a valid domain or subdomain (no scheme, no path).

    Examples that return True:  google.com, chat.google.com
    Examples that return False: http://google.com, 192.168.1.1
    """
    if not value or len(value) > 253:
        return False
    return bool(DOMAIN_REGEX.match(value))


def is_valid_url(value: str) -> bool:
    """Check if *value* is a valid HTTP or HTTPS URL.

    The scheme must be ``http`` or ``https`` and the netloc (host) must be
    present.  No network connection is made.
    """
    try:
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https"):
            return False
        if not parsed.netloc:
            return False
        return True
    except Exception:
        return False


def is_valid_ftp_url(value: str) -> bool:
    """Check if *value* is a valid FTP URL.

    The scheme must be ``ftp`` and the netloc (host) must be present.
    No network connection is made.
    """
    try:
        parsed = urlparse(value)
        if parsed.scheme != "ftp":
            return False
        if not parsed.netloc:
            return False
        return True
    except Exception:
        return False


def is_valid_ipv4(value: str) -> bool:
    """Check if *value* is a valid IPv4 address (dotted-decimal, 0-255)."""
    match = IPV4_REGEX.match(value)
    if not match:
        return False
    return all(0 <= int(octet) <= 255 for octet in match.groups())


def is_valid_ipv6(value: str) -> bool:
    """Check if *value* is a valid IPv6 address.

    Uses the stdlib ``ipaddress`` module — no network call is made.
    """
    try:
        addr = ipaddress.ip_address(value)
        return isinstance(addr, ipaddress.IPv6Address)
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Type detection
# ---------------------------------------------------------------------------

# Detection order: URL → FTP → IPv4 → IPv6 → Domain  (most specific first)
DETECT_ORDER = [
    ("url", is_valid_url),
    ("ftp", is_valid_ftp_url),
    ("ipv4", is_valid_ipv4),
    ("ipv6", is_valid_ipv6),
    ("domain", is_valid_domain),
]


def detect_type(value: str) -> str | None:
    """Return the detected type string or ``None`` if no match.

    Returns one of: ``'url'``, ``'ftp'``, ``'ipv4'``, ``'ipv6'``,
    ``'domain'``, or ``None``.
    """
    for type_name, validator in DETECT_ORDER:
        if validator(value):
            return type_name
    return None
