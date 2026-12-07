"""Tests for src.lexer.tokenize."""

from __future__ import annotations

import pytest

from src.lexer import LexError, Token, tokenize


def kinds(tokens: list[Token]) -> list[str]:
    """Return token kinds without the trailing EOF."""
    return [t.kind for t in tokens if t.kind != "EOF"]


def values(tokens: list[Token]) -> list[str]:
    """Return token values without the trailing EOF."""
    return [t.value for t in tokens if t.kind != "EOF"]


def test_empty_source() -> None:
    """Empty source yields only EOF."""
    tokens = tokenize("")
    assert len(tokens) == 1
    assert tokens[0].kind == "EOF"


def test_number_positive() -> None:
    """Plain positive number is tokenized."""
    tokens = tokenize("42")
    assert kinds(tokens) == ["NUMBER"]
    assert values(tokens) == ["42"]


def test_number_negative() -> None:
    """Negative number keeps its sign."""
    tokens = tokenize("-7")
    assert values(tokens) == ["-7"]


def test_number_positive_sign() -> None:
    """Explicit plus sign is kept."""
    tokens = tokenize("+0")
    assert values(tokens) == ["+0"]


def test_number_zero() -> None:
    """Bare zero is valid."""
    tokens = tokenize("0")
    assert values(tokens) == ["0"]


def test_number_leading_zero_error() -> None:
    """Leading zero in a multi-digit number is an error."""
    with pytest.raises(LexError, match="leading zero"):
        tokenize("01")


def test_name_simple() -> None:
    """Lowercase identifier is a NAME."""
    tokens = tokenize("abc")
    assert kinds(tokens) == ["NAME"]
    assert values(tokens) == ["abc"]


def test_name_with_digits_underscore() -> None:
    """Digits and underscores allowed after first char."""
    tokens = tokenize("a1_b2")
    assert values(tokens) == ["a1_b2"]


def test_keyword_var() -> None:
    """var is a VAR keyword, not NAME."""
    tokens = tokenize("var")
    assert kinds(tokens) == ["VAR"]


def test_string() -> None:
    """[[...]] is a STRING token."""
    tokens = tokenize("[[hello world]]")
    assert kinds(tokens) == ["STRING"]
    assert values(tokens) == ["hello world"]


def test_string_empty() -> None:
    """Empty string is allowed."""
    tokens = tokenize("[[]]")
    assert values(tokens) == [""]


def test_string_unterminated() -> None:
    """Missing ]] raises LexError."""
    with pytest.raises(LexError, match="unterminated string"):
        tokenize("[[abc")


def test_symbol_assign() -> None:
    """:= is a single ASSIGN token."""
    tokens = tokenize(":=")
    assert kinds(tokens) == ["ASSIGN"]


def test_symbol_arrow() -> None:
    """-> is a single ARROW token."""
    tokens = tokenize("->")
    assert kinds(tokens) == ["ARROW"]


def test_symbol_pipe() -> None:
    """| is a PIPE token."""
    tokens = tokenize("|")
    assert kinds(tokens) == ["PIPE"]


def test_symbols_brackets() -> None:
    """Brackets, braces and separators are tokenized."""
    tokens = tokenize("( ) { } , .")
    assert kinds(tokens) == [
        "LPAREN",
        "RPAREN",
        "LBRACE",
        "RBRACE",
        "COMMA",
        "DOT",
    ]


def test_unexpected_char() -> None:
    """Unknown symbol raises LexError with position."""
    with pytest.raises(LexError, match="unexpected character"):
        tokenize("@")


def test_single_line_comment_dropped() -> None:
    """Comment from quote to end of line is dropped."""
    tokens = tokenize('42 " this is a comment\n7')
    assert values(tokens) == ["42", "7"]


def test_multiline_comment_dropped() -> None:
    """=begin ... =cut block is dropped."""
    src = "=begin\nignored\n=cut\n5"
    tokens = tokenize(src)
    assert values(tokens) == ["5"]


def test_multiline_comment_unterminated() -> None:
    """=begin without =cut raises LexError."""
    with pytest.raises(LexError, match="unterminated =begin"):
        tokenize("=begin\nno end")


def test_multiline_comment_not_at_line_start() -> None:
    """=begin not at line start is not a comment."""
    with pytest.raises(LexError):
        tokenize("x =begin")


def test_positions_line_and_col() -> None:
    """Tokens carry 1-based line and column."""
    tokens = tokenize("42\n  abc")
    num, name = tokens[0], tokens[1]
    assert (num.line, num.col) == (1, 1)
    assert (name.line, name.col) == (2, 3)


def test_full_declaration() -> None:
    """Full var declaration tokenizes correctly."""
    tokens = tokenize("var x := 42")
    assert kinds(tokens) == [
        "VAR",
        "NAME",
        "ASSIGN",
        "NUMBER",
    ]


def test_dictionary_snippet() -> None:
    """Dictionary snippet tokenizes correctly."""
    src = "{ a -> 1. b -> 2. }"
    tokens = tokenize(src)
    assert kinds(tokens) == [
        "LBRACE",
        "NAME",
        "ARROW",
        "NUMBER",
        "DOT",
        "NAME",
        "ARROW",
        "NUMBER",
        "DOT",
        "RBRACE",
    ]


def test_eof_position() -> None:
    """EOF token has the position after the last char."""
    tokens = tokenize("ab")
    eof = tokens[-1]
    assert eof.kind == "EOF"
    assert eof.line == 1
    assert eof.col == 3
