"""Parser for the study configuration language.

Consumes a token list from src.lexer and builds a value tree of
Python objects: int, str, list, dict, and constant markers.
Constant markers are resolved in a later step.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.lexer import Token


@dataclass(frozen=True)
class ConstRef:
    """Unresolved reference to a constant declared with var."""

    name: str
    line: int
    col: int


class ParseError(ValueError):
    """Raised when the token stream does not match the grammar."""


class _Stream:
    """Token cursor with one-token lookahead."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def next(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def expect(self, kind: str) -> Token:
        tok = self.peek()
        if tok.kind != kind:
            raise ParseError(
                f"line {tok.line}, col {tok.col}: "
                f"expected {kind}, got {tok.kind}"
            )
        return self.next()


def _parse_value(st: _Stream) -> object:
    """Parse any value: number, string, array, dict or const."""
    tok = st.peek()
    if tok.kind == "NUMBER":
        st.next()
        return int(tok.value)
    if tok.kind == "STRING":
        st.next()
        return tok.value
    if tok.kind == "LPAREN":
        return _parse_array(st)
    if tok.kind == "LBRACE":
        return _parse_dict(st)
    if tok.kind == "PIPE":
        return _parse_const(st)
    raise ParseError(
        f"line {tok.line}, col {tok.col}: "
        f"unexpected token {tok.kind}"
    )


def _parse_array(st: _Stream) -> list[object]:
    """Parse ( value, value, ... ) or ()."""
    st.expect("LPAREN")
    items: list[object] = []
    if st.peek().kind == "RPAREN":
        st.next()
        return items
    items.append(_parse_value(st))
    while st.peek().kind == "COMMA":
        st.next()
        items.append(_parse_value(st))
    st.expect("RPAREN")
    return items


def _parse_dict(st: _Stream) -> dict[str, object]:
    """Parse { name -> value. ... } or {}."""
    st.expect("LBRACE")
    result: dict[str, object] = {}
    while st.peek().kind != "RBRACE":
        key_tok = st.expect("NAME")
        st.expect("ARROW")
        value = _parse_value(st)
        st.expect("DOT")
        if key_tok.value in result:
            raise ParseError(
                f"line {key_tok.line}, col {key_tok.col}: "
                f"duplicate key {key_tok.value!r}"
            )
        result[key_tok.value] = value
    st.expect("RBRACE")
    return result


def _parse_const(st: _Stream) -> ConstRef:
    """Parse |name| constant reference."""
    st.expect("PIPE")
    name_tok = st.expect("NAME")
    st.expect("PIPE")
    return ConstRef(name_tok.value, name_tok.line, name_tok.col)


def parse(tokens: list[Token]) -> object:
    """Parse a single top-level value from the token stream."""
    st = _Stream(tokens)
    value = _parse_value(st)
    st.expect("EOF")
    return value
