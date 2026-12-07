"""End-to-end tests on the bundled examples.

Each example .conf file is translated and the result is parsed
back with tomllib to verify structural correctness.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from src.main import translate


EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def load_example(name: str) -> dict:
    """Translate one example and parse its TOML back."""
    source = (EXAMPLES / name).read_text(encoding="utf-8")
    toml_text = translate(source)
    return tomllib.loads(toml_text)


def test_web_server_constants_and_nesting() -> None:
    """web_server: constants resolved, nesting preserved."""
    data = load_example("web_server.conf")
    assert data["host"] == "0.0.0.0"
    assert data["port"] == 8080
    assert data["workers"] == 4
    assert data["routes"] == ["/", "/api", "/health"]
    assert data["limits"]["connections"] == 100
    assert data["limits"]["timeout"] == 30


def test_ci_pipeline_values() -> None:
    """ci_pipeline: scalars, arrays and nested table."""
    data = load_example("ci_pipeline.conf")
    assert data["image"] == "python"
    assert data["version"] == "3.12"
    assert data["steps"] == ["lint", "test", "build"]
    assert data["deploy"]["enabled"] == 0
    assert data["deploy"]["retries"] == 3
    assert data["deploy"]["targets"] == ["staging", "prod"]


def test_game_character_table_array() -> None:
    """game_character: array of dicts becomes list of dicts."""
    data = load_example("game_character.conf")
    assert data["name"] == "Hero"
    assert data["inventory"] == ["sword", "potion", "shield"]
    assert isinstance(data["skills"], list)
    assert len(data["skills"]) == 2
    assert data["skills"][0] == {"id": 1, "name": "fireball"}
    assert data["skills"][1] == {"id": 2, "name": "heal"}
    assert data["stats"] == {"hp": 100, "mp": 50, "level": 1}


def test_examples_dir_exists() -> None:
    """All three example .conf files are present."""
    for name in (
        "web_server.conf",
        "ci_pipeline.conf",
        "game_character.conf",
    ):
        assert (EXAMPLES / name).is_file()


def test_all_examples_are_valid_toml() -> None:
    """translate output for every example parses with tomllib."""
    for name in (
        "web_server.conf",
        "ci_pipeline.conf",
        "game_character.conf",
    ):
        source = (EXAMPLES / name).read_text(encoding="utf-8")
        text = translate(source)
        parsed = tomllib.loads(text)
        assert isinstance(parsed, dict)
