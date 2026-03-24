"""CLI argument parsing and main execution logic."""

import argparse
import sys
from datetime import datetime

from . import __version__
from .defang import defang
from .errors import DefangError, InvalidInputError, handle_fatal_error
from .input_handler import load_input
from .output_handler import write_output
from .progress import ProgressBar


def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="defang",
        description=(
            "Defang (obfuscate) domains, URLs, FTP links, IPv4, and IPv6 addresses "
            "for safe sharing in cybersecurity reports."
        ),
        epilog=(
            "Examples:\n"
            "  python -m defang --values \"google.com,192.168.1.1\"\n"
            "  python -m defang --input iocs.csv --output-mode md --output-file results.md\n"
            "  python -m defang --input iocs.txt --verbose\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # --- Input ---
    input_group = parser.add_argument_group("Input")
    input_group.add_argument(
        "--input",
        metavar="FILE",
        help="Input CSV (.csv) or text (.txt) file with values to defang",
    )
    input_group.add_argument(
        "--values",
        metavar="\"a,b,c\"",
        help="Comma-separated values to defang",
    )

    # --- Output ---
    output_group = parser.add_argument_group("Output")
    output_group.add_argument(
        "--output-mode",
        choices=["stdio", "txt", "md"],
        default="stdio",
        help="Output mode (default: stdio)",
    )
    output_group.add_argument(
        "--output-file",
        metavar="FILE",
        help="Output filename or path (default: output/<type>/results_YYYYMMDD_HHMM.<ext>)",
    )

    # --- Display mode ---
    display_group = parser.add_mutually_exclusive_group()
    display_group.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose: show errors, process flow, and progress bar",
    )
    display_group.add_argument(
        "--light",
        action="store_true",
        help="Light: show progress bar only",
    )

    # --- Version ---
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser


def _log(message: str, verbose: bool) -> None:
    """Print a timestamped log message to stderr if verbose is enabled."""
    if verbose:
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"  [{ts}] {message}", file=sys.stderr)


def run(args: argparse.Namespace) -> None:
    """Execute the defang pipeline."""
    verbose = args.verbose
    light = args.light
    show_progress = verbose or light

    # --- Load input ---
    _log("Loading input...", verbose)
    values = load_input(filepath=args.input, cli_values=args.values)

    if not values:
        print("No input values provided. Use --help for usage information.", file=sys.stderr)
        sys.exit(1)

    _log(f"Loaded {len(values)} value(s)", verbose)

    # --- Process ---
    results: list[dict] = []
    errors: list[str] = []
    progress = ProgressBar(len(values)) if show_progress else None

    for value in values:
        try:
            _log(f"Processing: {value}", verbose)
            defanged, detected_type = defang(value)
            results.append({
                "original": value,
                "defanged": defanged,
                "type": detected_type,
            })
            _log(f"  --> {defanged} ({detected_type})", verbose)
        except InvalidInputError as exc:
            errors.append(str(exc))
            _log(f"  X Skipped: {exc.message}", verbose)

        if progress:
            progress.update()

    # --- Report errors ---
    if errors and verbose:
        print(f"\n  Warnings: {len(errors)} invalid input(s) skipped.", file=sys.stderr)
        for err in errors:
            print(f"    - {err}", file=sys.stderr)

    # --- Output results ---
    if not results:
        print("No valid inputs to defang.", file=sys.stderr)
        sys.exit(1)

    _log(f"Writing output ({args.output_mode})...", verbose)
    resolved_path = write_output(results, mode=args.output_mode, filepath=args.output_file)
    if resolved_path:
        print(f"  Output saved to: {resolved_path}", file=sys.stderr)
    _log("Done.", verbose)


def main() -> None:
    """Entry point — parse args and run."""
    parser = build_parser()

    # If no arguments, print help and exit
    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(0)

    args = parser.parse_args()

    # Validate: need at least one input source
    if not args.input and not args.values:
        parser.error("one of --input or --values is required")

    # (--output-file is optional; defaults are generated automatically)

    try:
        run(args)
    except DefangError as exc:
        handle_fatal_error(exc)
    except KeyboardInterrupt:
        print("\n  Interrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        handle_fatal_error(exc)
