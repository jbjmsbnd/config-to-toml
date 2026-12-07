"""Tests for the CLI entry point in src.main."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.main import build_parser, main, translate


def test_parser_has_output_option() -> None:
    """--output is registered and required."""
    parser = build_parser()
    actions = {a.dest for a in parser._actions}
    assert "output" in actions


def test_parser_output_required() -> None:
    """Missing --output causes argparse to exit."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_translate_simple_dict() -> None:
    """translate produces TOML for a simple dict."""
    assert translate("{ a -> 1. }") == "a = 1\n"


def test_translate_with_const() -> None:
    """translate resolves constants before writing TOML."""
    src = "var n := 5 { a -> |n|. }"
    assert translate(src) == "a = 5\n"


def test_translate_lexer_error() -> None:
    """Lexer error propagates as LexError."""
    from src.lexer import LexError

    with pytest.raises(LexError):
        translate("@")


def test_translate_parse_error() -> None:
    """Parse error propagates as ParseError."""
    from src.parser import ParseError

    with pytest.raises(ParseError):
        translate("{ a -> 1 }")


def test_translate_root_not_dict() -> None:
    """Non-dict root raises TomlWriteError."""
    from src.toml_writer import TomlWriteError

    with pytest.raises(TomlWriteError):
        translate("42")


def test_main_writes_toml_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """main() writes TOML file and returns 0."""
    out = tmp_path / "out.toml"
    monkeypatch.setattr(
        "sys.stdin", _FakeStdin("{ a -> 1. b -> [[x]]. }")
    )
    code = main(["--output", str(out)])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert 'a = 1' in text
    assert 'b = "x"' in text


def test_main_empty_output_returns_2(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Empty --output returns exit code 2."""
    monkeypatch.setattr("sys.stdin", _FakeStdin(""))
    code = main(["--output", "  "])
    err = capsys.readouterr().err
    assert code == 2
    assert "output" in err


def test_main_lexer_error_returns_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Lexer error returns exit code 1 and prints message."""
    out = tmp_path / "out.toml"
    monkeypatch.setattr("sys.stdin", _FakeStdin("@"))
    code = main(["--output", str(out)])
    err = capsys.readouterr().err
    assert code == 1
    assert "Error:" in err


def test_main_parse_error_returns_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Parse error returns exit code 1."""
    out = tmp_path / "out.toml"
    monkeypatch.setattr("sys.stdin", _FakeStdin("{ a -> 1 }"))
    code = main(["--output", str(out)])
    err = capsys.readouterr().err
    assert code == 1
    assert "Error:" in err


class _FakeStdin:
    """Minimal stdin stub for tests."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read(self) -> str:
        return self._text
