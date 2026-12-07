"""Parser for the study configuration language.

Consumes a token list from src.lexer and builds a value tree of
Python objects: int, str, list, dict. Constant declarations of the
form `var name := value` are collected first; references `|name|`
inside the final value are resolved against that table.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.lexer import Token


@dataclass(frozen=True)
class ConstRef:
    """Reference to a constant declared with var."""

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


def _resolve(value: object, consts: dict[str, object]) -> object:
    """Replace every ConstRef in value with its declared value."""
    if isinstance(value, ConstRef):
        if value.name not in consts:
            raise ParseError(
                f"line {value.line}, col {value.col}: "
                f"unknown constant {value.name!r}"
            )
        return consts[value.name]
    if isinstance(value, list):
        return [_resolve(v, consts) for v in value]
    if isinstance(value, dict):
        return {k: _resolve(v, consts) for k, v in value.items()}
    return value


def _parse_var(st: _Stream, consts: dict[str, object]) -> None:
    """Parse one `var name := value` and register the constant."""
    st.expect("VAR")
    name_tok = st.expect("NAME")
    st.expect("ASSIGN")
    raw = _parse_value(st)
    resolved = _resolve(raw, consts)
    if name_tok.value in consts:
        raise ParseError(
            f"line {name_tok.line}, col {name_tok.col}: "
            f"duplicate constant {name_tok.value!r}"
        )
    consts[name_tok.value] = resolved


def parse(tokens: list[Token]) -> object:
    """Parse a single top-level value (no var declarations)."""
    st = _Stream(tokens)
    value = _parse_value(st)
    st.expect("EOF")
    return value


def parse_program(tokens: list[Token]) -> object:
    """Parse var declarations followed by one final value.

    Constants are resolved in declaration order: a later var may
    reference an earlier one. The returned value has no ConstRef.
    """
    st = _Stream(tokens)
    consts: dict[str, object] = {}
    while st.peek().kind == "VAR":
        _parse_var(st, consts)
    if st.peek().kind == "EOF":
        raise ParseError(
            f"line {st.peek().line}, col {st.peek().col}: "
            "expected value after declarations"
        )
    value = _parse_value(st)
    st.expect("EOF")
    return _resolve(value, consts)
