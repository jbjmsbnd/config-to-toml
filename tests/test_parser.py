"""Tests for src.parser.parse and parse_program."""

from __future__ import annotations

import pytest

from src.lexer import tokenize
from src.parser import ConstRef, ParseError, parse, parse_program


def run(src: str) -> object:
    """Tokenize and parse a single value."""
    return parse(tokenize(src))


def run_prog(src: str) -> object:
    """Tokenize and parse a full program."""
    return parse_program(tokenize(src))


def test_number() -> None:
    """Plain number parses to int."""
    assert run("42") == 42


def test_number_negative() -> None:
    """Negative number parses to negative int."""
    assert run("-7") == -7


def test_string() -> None:
    """String literal parses to str."""
    assert run("[[hello]]") == "hello"


def test_empty_array() -> None:
    """Empty array parses to empty list."""
    assert run("()") == []


def test_array_of_numbers() -> None:
    """Array of numbers parses to list of ints."""
    assert run("(1, 2, 3)") == [1, 2, 3]


def test_array_nested() -> None:
    """Nested arrays parse correctly."""
    assert run("(1, (2, 3), 4)") == [1, [2, 3], 4]


def test_array_mixed() -> None:
    """Mixed types inside array are allowed."""
    assert run("(1, [[s]], ())") == [1, "s", []]


def test_array_missing_comma() -> None:
    """Missing comma between elements raises error."""
    with pytest.raises(ParseError, match="expected RPAREN"):
        run("(1 2)")


def test_array_unclosed() -> None:
    """Unclosed array raises error at EOF."""
    with pytest.raises(ParseError):
        run("(1, 2")


def test_empty_dict() -> None:
    """Empty dict parses to empty dict."""
    assert run("{}") == {}


def test_dict_simple() -> None:
    """Single pair parses to dict."""
    assert run("{ a -> 1. }") == {"a": 1}


def test_dict_multiple() -> None:
    """Multiple pairs parse to dict."""
    src = "{ a -> 1. b -> [[x]]. c -> (1, 2). }"
    assert run(src) == {"a": 1, "b": "x", "c": [1, 2]}


def test_dict_nested() -> None:
    """Nested dict parses correctly."""
    src = "{ outer -> { inner -> 5. }. }"
    assert run(src) == {"outer": {"inner": 5}}


def test_dict_missing_dot() -> None:
    """Missing dot after pair raises error."""
    with pytest.raises(ParseError, match="expected DOT"):
        run("{ a -> 1 }")


def test_dict_missing_arrow() -> None:
    """Missing arrow between name and value raises error."""
    with pytest.raises(ParseError, match="expected ARROW"):
        run("{ a 1. }")


def test_dict_duplicate_key() -> None:
    """Duplicate key in one dict raises error."""
    with pytest.raises(ParseError, match="duplicate key"):
        run("{ a -> 1. a -> 2. }")


def test_dict_non_name_key() -> None:
    """Dictionary key must be a NAME."""
    with pytest.raises(ParseError, match="expected NAME"):
        run("{ 1 -> 2. }")


def test_const_ref() -> None:
    """|name| parses to ConstRef marker."""
    result = run("|my_const|")
    assert isinstance(result, ConstRef)
    assert result.name == "my_const"


def test_const_ref_has_position() -> None:
    """ConstRef carries the position of the name."""
    result = run("|abc|")
    assert isinstance(result, ConstRef)
    assert (result.line, result.col) == (1, 2)


def test_const_ref_inside_array() -> None:
    """ConstRef can appear inside an array."""
    result = run("(1, |x|)")
    assert isinstance(result, list)
    assert isinstance(result[1], ConstRef)


def test_trailing_tokens_rejected() -> None:
    """Extra tokens after a value raise error."""
    with pytest.raises(ParseError, match="expected EOF"):
        run("1 2")


def test_unexpected_token() -> None:
    """Token that cannot start a value raises error."""
    with pytest.raises(ParseError, match="unexpected token"):
        run("->")


def test_program_no_vars() -> None:
    """Program without declarations parses the value."""
    assert run_prog("42") == 42


def test_program_one_var_used() -> None:
    """Var is substituted into the final value."""
    assert run_prog("var x := 42 |x|") == 42


def test_program_var_in_dict() -> None:
    """Var used inside dict value."""
    src = "var n := 7 { a -> |n|. }"
    assert run_prog(src) == {"a": 7}


def test_program_var_in_array() -> None:
    """Var used inside array."""
    src = "var s := [[hi]] (|s|, 1)"
    assert run_prog(src) == ["hi", 1]


def test_program_two_vars() -> None:
    """Two vars, second used in value."""
    src = "var a := 1 var b := 2 { x -> |a|. y -> |b|. }"
    assert run_prog(src) == {"x": 1, "y": 2}


def test_program_var_refers_to_earlier() -> None:
    """A var may reference an earlier var."""
    src = "var a := 5 var b := (|a|, |a|) |b|"
    assert run_prog(src) == [5, 5]


def test_program_unknown_const() -> None:
    """Referencing undeclared constant raises error."""
    with pytest.raises(ParseError, match="unknown constant"):
        run_prog("|nope|")


def test_program_duplicate_var() -> None:
    """Redeclaring a constant raises error."""
    with pytest.raises(ParseError, match="duplicate constant"):
        run_prog("var x := 1 var x := 2 |x|")


def test_program_only_vars_no_value() -> None:
    """Program with only var declarations raises error."""
    with pytest.raises(ParseError, match="expected value"):
        run_prog("var x := 1")


def test_program_empty() -> None:
    """Empty program raises error."""
    with pytest.raises(ParseError, match="expected value"):
        run_prog("")


def test_program_var_value_resolved_immediately() -> None:
    """Var value is resolved at declaration time."""
    src = "var a := 1 var b := |a| |b|"
    assert run_prog(src) == 1
