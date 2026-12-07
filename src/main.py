"""CLI entry point for config-to-toml.

Reads text on the study configuration language from stdin and
writes TOML to the file given by --output. Real parsing and
translation are implemented in later steps; for now the program
only reads stdin and writes an empty TOML file.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="config-to-toml",
        description=(
            "Transpile a study configuration language to TOML."
        ),
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output TOML file.",
    )
    return parser


def translate(source: str) -> str:
    """Translate configuration source text to TOML text.

    Stub: returns empty TOML. Real parsing is added in later steps.
    """
    return ""


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Return process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.output.strip():
        print("Error: --output must not be empty", file=sys.stderr)
        return 2
    source = sys.stdin.read()
    try:
        result = translate(source)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    Path(args.output).write_text(result, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
