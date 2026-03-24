"""Input handling — CSV files, TXT files, and CLI comma-separated values.

All input is treated strictly as plaintext.  No code execution or network
access is performed.
"""

import csv
import os

from .errors import FileReadError


def read_csv(filepath: str) -> list[str]:
    """Read all cells from a CSV file, flatten, strip whitespace.

    Returns a list of non-empty stripped strings.
    """
    if not os.path.isfile(filepath):
        raise FileReadError(filepath, "file not found")
    try:
        values: list[str] = []
        with open(filepath, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            for row in reader:
                for cell in row:
                    stripped = cell.strip()
                    if stripped:
                        values.append(stripped)
        return values
    except Exception as exc:
        raise FileReadError(filepath, str(exc)) from exc


def read_txt(filepath: str) -> list[str]:
    """Read a text file with one value per line.

    Returns a list of non-empty stripped strings.
    """
    if not os.path.isfile(filepath):
        raise FileReadError(filepath, "file not found")
    try:
        with open(filepath, encoding="utf-8") as fh:
            return [line.strip() for line in fh if line.strip()]
    except Exception as exc:
        raise FileReadError(filepath, str(exc)) from exc


def parse_cli_values(raw: str) -> list[str]:
    """Split a comma-separated string into stripped, non-empty values."""
    return [v.strip() for v in raw.split(",") if v.strip()]


def load_input(filepath: str | None = None, cli_values: str | None = None) -> list[str]:
    """Load input values from the appropriate source.

    Exactly one of *filepath* or *cli_values* should be provided.

    - ``.csv`` files are parsed with :func:`read_csv`.
    - All other files are parsed with :func:`read_txt`.
    - CLI strings are parsed with :func:`parse_cli_values`.
    """
    if filepath:
        ext = os.path.splitext(filepath)[1].lower()
        if ext == ".csv":
            return read_csv(filepath)
        return read_txt(filepath)

    if cli_values:
        return parse_cli_values(cli_values)

    return []
