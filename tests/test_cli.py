import io
import sys
from pathlib import Path

import pytest

from aoc2026 import challenge, example
from aoc2026.cli import main

TEST_DAY = 1000


@pytest.fixture
def test_day(isolated_registry: None) -> int:
    """Register a two-part day after every real day, so --latest picks it."""

    @challenge(day=TEST_DAY)
    def echo(data: str) -> str:
        return data.strip()

    @challenge(day=TEST_DAY)
    def shout(data: str) -> str:
        return data.strip().upper()

    return TEST_DAY


@pytest.fixture
def input_file(tmp_path: Path) -> Path:
    path = tmp_path / "input.txt"
    path.write_text("hello\n")
    return path


def test_main_parses_argv_instead_of_sys_argv(
    test_day: int, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["aoc2026", "--not-an-option"])
    assert main(["--list"]) == 0
    assert f"Day {test_day}:\n\tPart 0:\techo\n\tPart 1:\tshout\n" in capsys.readouterr().out


def test_runs_every_part_of_a_day(
    test_day: int, input_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--day", str(test_day), str(input_file)]) == 0
    assert capsys.readouterr().out == "hello\nHELLO\n"


def test_runs_one_part_into_an_output_file(test_day: int, input_file: Path) -> None:
    output = input_file.with_name("output.txt")
    assert main(["--day", str(test_day), "--part", "0", "-o", str(output), str(input_file)]) == 0
    assert output.read_text() == "hello\n"


def test_reads_stdin_by_default(
    test_day: int, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("from stdin\n"))
    assert main(["--day", str(test_day), "--part", "1"]) == 0
    assert capsys.readouterr().out == "FROM STDIN\n"


def test_unknown_part_is_an_error(
    test_day: int, input_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--day", str(test_day), "--part", "5", str(input_file)]) == 1
    assert f"Day {test_day} does not have part 5" in capsys.readouterr().err


@pytest.mark.parametrize("input_dir", [".", "inputs"])
def test_latest_finds_day_input(
    test_day: int,
    input_dir: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / input_dir).mkdir(exist_ok=True)
    (tmp_path / input_dir / f"day{test_day}.txt").write_text("latest\n")
    monkeypatch.chdir(tmp_path)
    assert main(["--latest"]) == 0
    assert capsys.readouterr().out == "LATEST\n"


def test_latest_validates_examples_without_input(
    isolated_registry: None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    @example("abc\n", result="ABC")
    @challenge(day=TEST_DAY)
    def shout(data: str) -> str:
        return data.strip().upper()

    monkeypatch.chdir(tmp_path)
    assert main(["--latest"]) == 0
    assert "Example 1: ✅" in capsys.readouterr().out


def test_validate_fails_when_an_example_fails(
    isolated_registry: None, capsys: pytest.CaptureFixture[str]
) -> None:
    @example("abc\n", result="wrong")
    @challenge(day=TEST_DAY)
    def shout(data: str) -> str:
        return data.strip().upper()

    assert main(["--validate"]) == 1
    assert "Example 1: ❌" in capsys.readouterr().out
