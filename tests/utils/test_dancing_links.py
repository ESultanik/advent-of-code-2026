from aoc2026.utils.dancing_links import DancingLinks

KNUTH_ROWS = {
    "r1": "CEF",
    "r2": "ADG",
    "r3": "BCF",
    "r4": "AD",
    "r5": "BG",
    "r6": "DEG",
}


def knuth_example() -> DancingLinks[str]:
    matrix = DancingLinks[str]()
    for name in "ABCDEFG":
        matrix.add_column(name)
    for row, columns in KNUTH_ROWS.items():
        matrix.add_row(columns, row)
    return matrix


def solution_sets(matrix: DancingLinks[str]) -> set[frozenset[str]]:
    return {frozenset(solution) for solution in matrix.solve()}


def test_knuth_example_has_unique_solution() -> None:
    assert solution_sets(knuth_example()) == {frozenset({"r1", "r4", "r5"})}


def test_solving_twice_gives_same_result() -> None:
    matrix = knuth_example()
    assert solution_sets(matrix) == solution_sets(matrix)


def test_secondary_columns_are_covered_at_most_once() -> None:
    matrix = DancingLinks[str]()
    matrix.add_column("A")
    matrix.add_column("B")
    matrix.add_column("X", primary=False)
    matrix.add_row(["A", "X"], "ax")
    matrix.add_row(["B", "X"], "bx")
    matrix.add_row(["A"], "a")
    matrix.add_row(["B"], "b")
    assert solution_sets(matrix) == {
        frozenset({"ax", "b"}),
        frozenset({"a", "bx"}),
        frozenset({"a", "b"}),
    }


def test_no_solution() -> None:
    matrix = DancingLinks[str]()
    matrix.add_column("A")
    matrix.add_column("B")
    matrix.add_row(["A"], "a")
    assert list(matrix.solve()) == []
    assert not matrix.has_solution()


def test_add_row_returns_sequential_ids() -> None:
    matrix = DancingLinks[str]()
    matrix.add_column("A")
    assert matrix.add_row(["A"], "first") == 0
    assert matrix.add_row(["A"], "second") == 1
    assert matrix.rows == {0: "first", 1: "second"}


def test_has_solution_leaves_matrix_intact() -> None:
    matrix = knuth_example()
    assert matrix.has_solution()
    assert solution_sets(matrix) == {frozenset({"r1", "r4", "r5"})}


def test_stopping_after_first_solution_leaves_matrix_intact() -> None:
    matrix = DancingLinks[str]()
    matrix.add_column("A")
    matrix.add_column("B")
    matrix.add_row(["A"], "a")
    matrix.add_row(["B"], "b")
    matrix.add_row(["A", "B"], "ab")
    solutions = matrix.solve()
    assert next(solutions)
    solutions.close()
    assert solution_sets(matrix) == {frozenset({"a", "b"}), frozenset({"ab"})}
