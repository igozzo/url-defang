"""Output handling -- stdio, text file, and markdown file.

All output is plaintext.  No network access is performed.
"""

import os
import sys
from datetime import datetime, timezone

from .errors import OutputError


# ---------------------------------------------------------------------------
# Package root and default output directories
# ---------------------------------------------------------------------------

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))

_DEFAULT_DIRS = {
    "md": os.path.join(_PACKAGE_DIR, "output", "markdown"),
    "txt": os.path.join(_PACKAGE_DIR, "output", "text"),
}


# ---------------------------------------------------------------------------
# Type display labels and ordering for markdown grouping
# ---------------------------------------------------------------------------

_TYPE_SECTIONS = [
    ("ipv4", "IP ADDRESSES (v4)"),
    ("ipv6", "IP ADDRESSES (v6)"),
    ("url", "URLS"),
    ("domain", "Domains"),
    ("ftp", "FTP"),
]

_TYPE_ORDER = {t: i for i, (t, _) in enumerate(_TYPE_SECTIONS)}
_TYPE_LABELS = {t: label for t, label in _TYPE_SECTIONS}


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------


def _generate_default_filename(mode: str) -> str:
    """Generate a default filename like ``results_20260324_1530.md``."""
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    ext = "md" if mode == "md" else "txt"
    return f"results_{ts}.{ext}"


def resolve_output_path(filepath: str | None, mode: str) -> str:
    """Resolve the final output file path.

    Rules:
    - If *filepath* has a directory component (e.g. ``./out.md``,
      ``reports/file.txt``), use it as-is (user path respected).
    - If *filepath* is a bare filename (e.g. ``myfile.md``), place it
      in the default directory for *mode*.
    - If *filepath* is ``None``, generate a default filename and place
      it in the default directory for *mode*.
    """
    default_dir = _DEFAULT_DIRS[mode]

    if filepath is None:
        return os.path.join(default_dir, _generate_default_filename(mode))

    # Check if the user provided a path with directories
    dirname = os.path.dirname(filepath)
    if dirname:
        # User provided a path -- respect it as-is
        return filepath

    # Bare filename -- save to the default directory
    return os.path.join(default_dir, filepath)


# ---------------------------------------------------------------------------
# File writer
# ---------------------------------------------------------------------------


def _write_file(filepath: str, content: str) -> None:
    """Write *content* to *filepath*, raising ``OutputError`` on failure."""
    try:
        directory = os.path.dirname(filepath)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(content)
    except Exception as exc:
        raise OutputError(filepath, str(exc)) from exc


# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------


def output_stdio(results: list[dict]) -> None:
    """Print results to stdout, one per line.

    Each dict has keys: ``original``, ``defanged``, ``type``.
    """
    for r in results:
        print(f"{r['original']}  -->  {r['defanged']}  ({r['type']})")


def output_txt(results: list[dict], filepath: str) -> None:
    """Write defanged values to a text file, one per line.

    Only the defanged values are written -- no labels, types, or metadata.
    """
    lines = [r["defanged"] for r in results]
    _write_file(filepath, "\n".join(lines) + "\n")


def output_markdown(results: list[dict], filepath: str) -> None:
    """Write results as a grouped markdown document.

    Format:
    - H1: ``IOC OBFUSCATION YYYY-MM-DD HH:MM UTC+/-N``
    - H2 sections per type (IPv4, IPv6, URLs, Domains, FTP)
    - Defanged values listed one per line under each section
    """
    # --- Header with local UTC offset ---
    now = datetime.now(timezone.utc).astimezone()
    utc_offset = now.strftime("%z")  # e.g. "-0300"
    # Format as UTC-3 / UTC+5 etc.
    sign = utc_offset[0]
    hours = int(utc_offset[1:3])
    utc_label = f"UTC{sign}{hours}" if hours else "UTC"
    timestamp = now.strftime(f"%Y-%m-%d %H:%M {utc_label}")

    lines = [f"# IOC OBFUSCATION {timestamp}", ""]

    # --- Group results by type ---
    groups: dict[str, list[str]] = {}
    for r in results:
        t = r["type"]
        groups.setdefault(t, []).append(r["defanged"])

    # --- Write sections in defined order ---
    for type_key, section_title in _TYPE_SECTIONS:
        if type_key not in groups:
            continue
        lines.append(f"## {section_title}")
        lines.append("")
        for val in groups[type_key]:
            lines.append(val)
        lines.append("")

    _write_file(filepath, "\n".join(lines))


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------


def write_output(results: list[dict], mode: str = "stdio", filepath: str | None = None) -> str | None:
    """Dispatch output to the chosen mode.

    Parameters
    ----------
    results : list[dict]
        Each dict has keys ``original``, ``defanged``, ``type``.
    mode : str
        One of ``'stdio'``, ``'txt'``, ``'md'``.
    filepath : str or None
        Output file path.  For ``txt`` and ``md`` modes, if not provided
        or if a bare filename, the default output directory is used.

    Returns
    -------
    str or None
        The resolved output file path for file modes, or ``None`` for stdio.
    """
    if mode == "stdio":
        output_stdio(results)
        return None
    elif mode == "txt":
        resolved = resolve_output_path(filepath, mode)
        output_txt(results, resolved)
        return resolved
    elif mode == "md":
        resolved = resolve_output_path(filepath, mode)
        output_markdown(results, resolved)
        return resolved
    else:
        raise OutputError("<none>", f"unknown output mode '{mode}'")
