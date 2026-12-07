"""Tests for src.toml_writer.to_toml."""

from __future__ import annotations

import pytest

from src.toml_writer import TomlWriteError, to_toml


def test_scalar_int() -> None:
    """Integer key-value is written as-is."""
    assert to_toml({"a": 42}) == "a = 42\n"


def test_scalar_negative() -> None:
    """Negative integer is written with sign."""
    assert to_toml({"a": -7}) == "a = -7\n"


def test_scalar_string() -> None:
    """String is wrapped in double quotes."""
    assert to_toml({"a": "hi"}) == 'a = "hi"\n'


def test_string_escape_quote() -> None:
    """Double quotes inside string are escaped."""
    assert to_toml({"a": 'he said "x"'}) == 'a = "he said \\"x\\""\n'


def test_string_escape_backslash() -> None:
    """Backslash inside string is escaped."""
    assert to_toml({"a": "a\\b"}) == 'a = "a\\\\b"\n'


def test_array_of_ints() -> None:
    """Array of ints is inline."""
    assert to_toml({"a": [1, 2, 3]}) == "a = [1, 2, 3]\n"


def test_array_of_strings() -> None:
    """Array of strings is inline, quoted."""
    assert to_toml({"a": ["x", "y"]}) == 'a = ["x", "y"]\n'


def test_empty_array() -> None:
    """Empty array is written as []."""
    assert to_toml({"a": []}) == "a = []\n"


def test_nested_array_rejected() -> None:
    """Array of arrays is not supported."""
    with pytest.raises(TomlWriteError, match="nested arrays"):
        to_toml({"a": [[1, 2]]})


def test_nested_dict_becomes_section() -> None:
    """Nested dict becomes [section]."""
    assert to_toml({"a": {"b": 1}}) == "\n[a]\nb = 1\n"


def test_nested_dict_deep() -> None:
    """Deep nesting produces dotted section names."""
    src = {"a": {"b": {"c": 1}}}
    assert to_toml(src) == "\n[a]\n\n[a.b]\nc = 1\n"


def test_two_sections() -> None:
    """Two sibling nested dicts produce two sections."""
    src = {"a": {"x": 1}, "b": {"y": 2}}
    text = to_toml(src)
    assert "[a]" in text
    assert "[b]" in text
    assert "x = 1" in text
    assert "y = 2" in text


def test_table_array() -> None:
    """List of dicts becomes [[section]] blocks."""
    src = {"items": [{"a": 1}, {"a": 2}]}
    text = to_toml(src)
    assert text.count("[[items]]") == 2
    assert text.count("a = 1") == 1
    assert text.count("a = 2") == 1


def test_table_array_nested() -> None:
    """Nested table arrays keep dotted path."""
    src = {"outer": {"items": [{"a": 1}]}}
    text = to_toml(src)
    assert "[[outer.items]]" in text


def test_empty_dict_skipped() -> None:
    """Empty nested dict is not emitted."""
    assert to_toml({"a": {}}) == ""


def test_root_not_dict_rejected() -> None:
    """Non-dict root raises TomlWriteError."""
    with pytest.raises(TomlWriteError, match="must be a dictionary"):
        to_toml(42)


def test_empty_root() -> None:
    """Empty dict produces empty output."""
    assert to_toml({}) == ""


def test_mixed_scalars_and_sections() -> None:
    """Scalars come before sections."""
    src = {"a": 1, "b": {"c": 2}}
    text = to_toml(src)
    assert text.index("a = 1") < text.index("[b]")
