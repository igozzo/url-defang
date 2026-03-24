"""Custom exceptions for the defang tool."""

import sys
from datetime import datetime


class DefangError(Exception):
    """Base exception for all defang errors."""

    def __init__(self, message: str) -> None:
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.message = message
        super().__init__(f"[{self.timestamp}] {message}")


class InvalidInputError(DefangError):
    """Raised when an input value fails validation."""

    def __init__(self, value: str, reason: str = "not a valid domain, URL, IPv4, or IPv6") -> None:
        self.value = value
        self.reason = reason
        super().__init__(f"Invalid input '{value}': {reason}")


class FileReadError(DefangError):
    """Raised when an input file cannot be read."""

    def __init__(self, filepath: str, reason: str = "") -> None:
        self.filepath = filepath
        detail = f": {reason}" if reason else ""
        super().__init__(f"Cannot read file '{filepath}'{detail}")


class OutputError(DefangError):
    """Raised when output cannot be written."""

    def __init__(self, filepath: str, reason: str = "") -> None:
        self.filepath = filepath
        detail = f": {reason}" if reason else ""
        super().__init__(f"Cannot write to '{filepath}'{detail}")


def handle_fatal_error(error: Exception) -> None:
    """Print a formatted fatal error message and exit."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n{'=' * 60}", file=sys.stderr)
    print(f"  FATAL ERROR — {timestamp}", file=sys.stderr)
    print(f"{'=' * 60}", file=sys.stderr)
    print(f"  {error}", file=sys.stderr)
    print(f"{'=' * 60}\n", file=sys.stderr)
    sys.exit(1)
