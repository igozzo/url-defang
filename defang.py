"""Core defanging (obfuscation) logic.

Each public function accepts a validated string and returns its defanged
representation.  The top-level ``defang()`` function auto-detects the type
and dispatches to the correct handler.
"""

from urllib.parse import urlparse

from .errors import InvalidInputError
from .validators import detect_type


# ---------------------------------------------------------------------------
# Individual defanging functions
# ---------------------------------------------------------------------------


def defang_domain(domain: str) -> str:
    """Defang a domain or subdomain by wrapping dots.

    ``google.com`` -> ``google[.]com``
    ``chat.google.com`` -> ``chat[.]google[.]com``
    """
    return domain.replace(".", "[.]")


def defang_ipv4(ip: str) -> str:
    """Defang an IPv4 address by wrapping dots.

    ``192.168.1.254`` -> ``192[.]168[.]1[.]254``
    """
    return ip.replace(".", "[.]")


def defang_ipv6(ip: str) -> str:
    """Defang an IPv6 address by wrapping colons.

    Double-colon ``::`` is replaced with ``[::]``, and remaining single
    colons are replaced with ``[:]``.

    ``2001:0db8:0001:0000:0000:0ab9:C0A8:0102``
      -> ``2001[:]0db8[:]0001[:]0000[:]0000[:]0ab9[:]C0A8[:]0102``

    ``::1`` -> ``[::]1``
    ``fe80::1`` -> ``fe80[::]1``
    """
    # Use a sentinel to protect :: from the single-colon replacement pass.
    _SENTINEL = "\x00DOUBLE_COLON\x00"
    result = ip.replace("::", _SENTINEL)
    result = result.replace(":", "[:]")
    result = result.replace(_SENTINEL, "[::]")
    return result


def _defang_url_common(url: str, scheme_map: dict[str, str]) -> str:
    """Shared defanging logic for HTTP/HTTPS and FTP URLs.

    Transformations applied:
    - Scheme replaced via *scheme_map* (e.g. ``http`` -> ``hxxp``)
    - ``://`` -> ``[://]``
    - Dots in hostname -> ``[.]``
    - Dots in path -> ``[.]``
    - ``?`` -> ``[?]``
    - ``=`` -> ``[=]``
    """
    parsed = urlparse(url)

    # --- Scheme ---
    scheme = parsed.scheme
    for original, replacement in scheme_map.items():
        if scheme == original:
            scheme = replacement
            break

    # --- Host (defang dots) ---
    host = parsed.netloc.replace(".", "[.]")

    # --- Path (defang dots) ---
    path = parsed.path.replace(".", "[.]")

    # --- Query string (defang ? and =) ---
    query = ""
    if parsed.query:
        query = "[?]" + parsed.query.replace("=", "[=]")

    # --- Fragment ---
    fragment = ""
    if parsed.fragment:
        fragment = "#" + parsed.fragment

    return f"{scheme}[://]{host}{path}{query}{fragment}"


def defang_url(url: str) -> str:
    """Defang an HTTP or HTTPS URL.

    ``http://`` -> ``hxxp[://]``, ``https://`` -> ``hxxps[://]``
    Dots in host and path are wrapped.
    """
    return _defang_url_common(url, {"http": "hxxp", "https": "hxxps"})


def defang_ftp(url: str) -> str:
    """Defang an FTP URL.

    ``ftp://`` -> ``fxp[://]``
    Dots in host and path are wrapped.
    """
    return _defang_url_common(url, {"ftp": "fxp"})


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

# Maps detected type names to handler functions.
_HANDLERS = {
    "domain": defang_domain,
    "url": defang_url,
    "ftp": defang_ftp,
    "ipv4": defang_ipv4,
    "ipv6": defang_ipv6,
}


def defang(value: str) -> tuple[str, str]:
    """Auto-detect the input type and return ``(defanged_value, type_name)``.

    Raises ``InvalidInputError`` if the value doesn't match any known type.
    """
    detected = detect_type(value)
    if detected is None:
        raise InvalidInputError(value)
    handler = _HANDLERS[detected]
    return handler(value), detected
