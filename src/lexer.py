"""Lexer for the study configuration language.

Splits source text into tokens with line and column positions.
Comments are dropped: single-line comments start with a quote
character and run to end of line; multi-line comments are
delimited by =begin (at line start) and =cut (anywhere).
"""

from __future__ import annotations

from dataclasses import dataclass


KEYWORDS = {"var": "VAR"}

SYMBOLS = {
    ":=": "ASSIGN",
    "->": "ARROW",
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    ",": "COMMA",
    ".": "DOT",
    "|": "PIPE",
}

TWO_CHAR_START = {s[0] for s in SYMBOLS if len(s) == 2}


@dataclass(frozen=True)
class Token:
    """A single lexical token with its position."""

    kind: str
    value: str
    line: int
    col: int


class LexError(ValueError):
    """Raised when the lexer cannot tokenize the source."""


class _Cursor:
    """Mutable cursor over source text."""

    def __init__(self, source: str) -> None:
        self.src = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def eof(self) -> bool:
        return self.pos >= len(self.src)

    def peek(self, offset: int = 0) -> str:
        i = self.pos + offset
        if i >= len(self.src):
            return ""
        return self.src[i]

    def advance(self, n: int = 1) -> str:
        chunk = self.src[self.pos:self.pos + n]
        for ch in chunk:
            if ch == "\n":
                self.line += 1
                self.col = 1
            else:
                self.col += 1
        self.pos += n
        return chunk

    def at_line_start(self) -> bool:
        """True if only whitespace precedes the cursor on its line."""
        i = self.pos - 1
        while i >= 0 and self.src[i] != "\n":
            if not self.src[i].isspace():
                return False
            i -= 1
        return True


def _skip_whitespace(cur: _Cursor) -> None:
    """Consume spaces, tabs and newlines."""
    while not cur.eof() and cur.peek().isspace():
        cur.advance()


def _skip_single_line_comment(cur: _Cursor) -> None:
    """Consume from a quote character to end of line."""
    cur.advance()
    while not cur.eof() and cur.peek() != "\n":
        cur.advance()


def _skip_multiline_comment(cur: _Cursor) -> bool:
    """Try to consume a =begin ... =cut block.

    =begin must stand at line start; =cut may appear anywhere.
    Returns True if a block was consumed, False otherwise.
    Raises LexError if =begin is not closed by =cut.
    """
    if cur.peek() != "=":
        return False
    if cur.src[cur.pos:cur.pos + 6] != "=begin":
        return False
    if not cur.at_line_start():
        return False
    start_line = cur.line
    cur.advance(6)
    while not cur.eof():
        if cur.peek() == "=":
            if cur.src[cur.pos:cur.pos + 4] == "=cut":
                cur.advance(4)
                return True
        cur.advance()
    raise LexError(
        f"line {start_line}: unterminated =begin comment"
    )


def _skip_trivia(cur: _Cursor) -> None:
    """Consume whitespace and both kinds of comments."""
    while True:
        _skip_whitespace(cur)
        if cur.peek() == '"':
            _skip_single_line_comment(cur)
            continue
        if _skip_multiline_comment(cur):
            continue
        break


def _read_number(cur: _Cursor) -> Token:
    """Read an integer literal [+-]?([1-9][0-9]*|0)."""
    line, col = cur.line, cur.col
    start = cur.pos
    if cur.peek() in "+-":
        cur.advance()
    if cur.peek() == "0":
        cur.advance()
        if cur.peek().isdigit():
            raise LexError(
                f"line {line}, col {col}: leading zero in number"
            )
    elif cur.peek().isdigit():
        while cur.peek().isdigit():
            cur.advance()
    else:
        raise LexError(
            f"line {line}, col {col}: malformed number"
        )
    return Token("NUMBER", cur.src[start:cur.pos], line, col)


def _read_name(cur: _Cursor) -> Token:
    """Read an identifier [a-z][a-z0-9_]*."""
    line, col = cur.line, cur.col
    start = cur.pos
    while not cur.eof():
        ch = cur.peek()
        if ch.islower() or ch.isdigit() or ch == "_":
            cur.advance()
        else:
            break
    value = cur.src[start:cur.pos]
    kind = KEYWORDS.get(value, "NAME")
    return Token(kind, value, line, col)


def _read_string(cur: _Cursor) -> Token:
    """Read a [[string]] literal."""
    line, col = cur.line, cur.col
    cur.advance(2)
    start = cur.pos
    while not cur.eof():
        if cur.src[cur.pos:cur.pos + 2] == "]]":
            value = cur.src[start:cur.pos]
            cur.advance(2)
            return Token("STRING", value, line, col)
        cur.advance()
    raise LexError(f"line {line}, col {col}: unterminated string")


def _read_symbol(cur: _Cursor) -> Token:
    """Read a punctuation token, two-char first."""
    line, col = cur.line, cur.col
    two = cur.src[cur.pos:cur.pos + 2]
    if two in SYMBOLS:
        cur.advance(2)
        return Token(SYMBOLS[two], two, line, col)
    one = cur.peek()
    if one in SYMBOLS:
        cur.advance()
        return Token(SYMBOLS[one], one, line, col)
    raise LexError(
        f"line {line}, col {col}: unexpected character {one!r}"
    )


def _starts_two_char(cur: _Cursor) -> bool:
    """True if cursor is at a two-char symbol like -> or :=."""
    two = cur.src[cur.pos:cur.pos + 2]
    return two in SYMBOLS and len(two) == 2


def tokenize(source: str) -> list[Token]:
    """Tokenize source text, returning tokens ending with EOF."""
    cur = _Cursor(source)
    tokens: list[Token] = []
    while True:
        _skip_trivia(cur)
        if cur.eof():
            tokens.append(Token("EOF", "", cur.line, cur.col))
            return tokens
        ch = cur.peek()
        if _starts_two_char(cur):
            tokens.append(_read_symbol(cur))
        elif ch.isdigit() or ch in "+-":
            tokens.append(_read_number(cur))
        elif ch.islower():
            tokens.append(_read_name(cur))
        elif ch == "[" and cur.peek(1) == "[":
            tokens.append(_read_string(cur))
        else:
            tokens.append(_read_symbol(cur))
