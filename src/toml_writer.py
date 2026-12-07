"""Serialize a parsed value tree to TOML text.

Supported top-level: dict. Values inside: int, str, list, dict.
Nested dicts become [section] headers. Lists of dicts become
[[section]] arrays of tables. Lists of scalars become inline
arrays. Strings are double-quoted with backslash escaping.
"""

from __future__ import annotations


class TomlWriteError(ValueError):
    """Raised when a value cannot be represented as TOML."""


def _quote_string(value: str) -> str:
    """Return a double-quoted TOML string with escapes."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _format_scalar(value: object) -> str:
    """Format a scalar (int or str) as a TOML value."""
    if isinstance(value, bool):
        raise TomlWriteError("booleans are not produced by the parser")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return _quote_string(value)
    raise TomlWriteError(
        f"unsupported scalar type: {type(value).__name__}"
    )


def _format_array(value: list[object]) -> str:
    """Format a list of scalars as an inline TOML array."""
    for item in value:
        if isinstance(item, (dict, list)):
            raise TomlWriteError(
                "nested arrays or dicts inside arrays "
                "are not supported"
            )
    parts = [_format_scalar(item) for item in value]
    return "[" + ", ".join(parts) + "]"


def _format_value(value: object) -> str:
    """Format any non-table value."""
    if isinstance(value, list):
        return _format_array(value)
    return _format_scalar(value)


def _is_table_array(value: object) -> bool:
    """True if value is a list of dicts."""
    return (
        isinstance(value, list)
        and len(value) > 0
        and all(isinstance(item, dict) for item in value)
    )


def _write_table(
    lines: list[str],
    table: dict[str, object],
    path: list[str],
) -> None:
    """Recursively write table keys, sections and arrays."""
    scalars: list[tuple[str, object]] = []
    subtables: list[tuple[str, dict]] = []
    arrays: list[tuple[str, list[dict]]] = []
    for key, value in table.items():
        if isinstance(value, dict):
            if value:
                subtables.append((key, value))
        elif _is_table_array(value):
            arrays.append((key, value))
        else:
            scalars.append((key, value))
    for key, value in scalars:
        lines.append(f"{key} = {_format_value(value)}")
    for key, value in arrays:
        _write_table_array(lines, value, path + [key])
    for key, value in subtables:
        _write_section(lines, value, path + [key])


def _write_table_array(
    lines: list[str],
    items: list[dict],
    path: list[str],
) -> None:
    """Write [[path]] blocks for a list of dicts."""
    header = "[[{}]]".format(".".join(path))
    for item in items:
        lines.append(header)
        _write_table(lines, item, path)


def _write_section(
    lines: list[str],
    table: dict[str, object],
    path: list[str],
) -> None:
    """Write a [path] header followed by the table body."""
    lines.append("")
    lines.append("[{}]".format(".".join(path)))
    _write_table(lines, table, path)


def to_toml(value: object) -> str:
    """Serialize a parsed program value to TOML text.

    Raises TomlWriteError if the root is not a dictionary.
    """
    if not isinstance(value, dict):
        raise TomlWriteError(
            "top-level value must be a dictionary"
        )
    lines: list[str] = []
    _write_table(lines, value, [])
    if not lines:
        return ""
    return "\n".join(lines) + "\n"
