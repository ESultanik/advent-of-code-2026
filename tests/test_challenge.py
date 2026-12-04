from pathlib import Path

import pytest

from aoc2026 import challenge, example

pytestmark = pytest.mark.usefixtures("isolated_registry")

TEST_DAY = 1000


@pytest.fixture
def input_path(tmp_path: Path) -> Path:
    path = tmp_path / "input.txt"
    path.write_text("3\n1\n2\n")
    return path


def test_unannotated_data_parameter_receives_contents(input_path: Path) -> None:
    @challenge(day=TEST_DAY)
    def solve(data):  # The missing annotation is what this test checks.
        return data

    assert solve(input_path) == "3\n1\n2\n"


def test_str_data_parameter_receives_contents(input_path: Path) -> None:
    @challenge(day=TEST_DAY)
    def solve(data: str) -> str:
        return data

    assert solve(input_path) == "3\n1\n2\n"


def test_list_annotation_receives_lines_under_any_name(input_path: Path) -> None:
    @challenge(day=TEST_DAY)
    def solve(rows: list[str]) -> list[str]:
        return rows

    assert solve(input_path) == ["3\n", "1\n", "2\n"]


def test_parameter_named_lines_receives_lines(input_path: Path) -> None:
    @challenge(day=TEST_DAY)
    def solve(lines: list[str]) -> int:
        return len(lines)

    assert solve(input_path) == 3


def test_path_parameters_receive_the_path(input_path: Path) -> None:
    @challenge(day=TEST_DAY)
    def as_path(path: Path) -> Path:
        return path

    @challenge(day=TEST_DAY)
    def as_str(filename: str) -> str:
        return filename

    assert as_path(input_path) == input_path
    assert as_str(input_path) == str(input_path)


def test_unsupported_signature_raises() -> None:
    def solve(first: int, second: int) -> int:
        return first + second

    with pytest.raises(TypeError, match="Unexpected parameter"):
        challenge(day=TEST_DAY)(solve)


def test_parts_are_numbered_and_next_reuses_example_input() -> None:
    @example("3\n1\n2\n", result=6)
    @challenge(day=TEST_DAY)
    def total(lines: list[str]) -> int:
        return sum(int(line) for line in lines)

    @challenge.next_part(result=3)
    def count(lines: list[str]) -> int:
        return len(lines)

    assert (total.day, total.part, count.day, count.part) == (TEST_DAY, 0, TEST_DAY, 1)
    assert count.examples[0].input_str == "3\n1\n2\n"
    total.validate_examples()
    count.validate_examples()


def test_duplicate_part_raises() -> None:
    @challenge(day=TEST_DAY, part=0)
    def first(path: Path) -> Path:
        return path

    with pytest.raises(ValueError, match="already assigned to first"):
        challenge(day=TEST_DAY, part=0)


def test_wrong_example_result_raises() -> None:
    @example("1\n", result=2)
    @challenge(day=TEST_DAY)
    def parse(data: str) -> int:
        return int(data)

    with pytest.raises(ValueError, match="expected 2 but got 1"):
        parse.validate_examples()


def test_skipped_example_is_not_run() -> None:
    @example("1\n", result=2, skip=True)
    @challenge(day=TEST_DAY)
    def parse(data: str) -> int:
        return int(data)

    parse.validate_examples()


def test_example_kwargs_are_passed_to_the_solution() -> None:
    @example("1\n", result=11, offset=10)
    @challenge(day=TEST_DAY)
    def shifted(data: str, offset: int = 0) -> int:
        return int(data) + offset

    shifted.validate_examples()
