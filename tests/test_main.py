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


def test_translate_stub_returns_empty() -> None:
    """Stub translate returns an empty string."""
    assert translate("anything") == ""


def test_main_writes_empty_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """main() writes an empty TOML file and returns 0."""
    out = tmp_path / "out.toml"
    monkeypatch.setattr(
        "sys.stdin", _FakeStdin("var x := 1")
    )
    code = main(["--output", str(out)])
    assert code == 0
    assert out.is_file()
    assert out.read_text(encoding="utf-8") == ""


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


class _FakeStdin:
    """Minimal stdin stub for tests."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read(self) -> str:
        return self._text
