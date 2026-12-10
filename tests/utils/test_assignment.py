from itertools import permutations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aoc2026.utils.assignment import CostMatrix


def test_construction():
    cost = CostMatrix.from_mapping(
        {
            0: {0: 4, 1: 9, 2: 2, 3: 7, 4: 5},
            1: {0: 3, 1: 1, 2: 8, 3: 6, 4: 4},
            2: {0: 5, 1: 7, 2: 6, 3: 2, 4: 9},
        }
    )
    cost2 = CostMatrix.from_matrix([[4, 9, 2, 7, 5], [3, 1, 8, 6, 4], [5, 7, 6, 2, 9]])
    assert cost == cost2


def test_assignment():
    cost = CostMatrix.from_matrix([[4, 9, 2, 7, 5], [3, 1, 8, 6, 4], [5, 7, 6, 2, 9]])
    asmt = cost.minimal_assignment()
    assert len(asmt) == 3
    assert asmt[0] == (2, 2)
    assert asmt[1] == (1, 1)
    assert asmt[2] == (3, 2)


def test_bottleneck_assignment_minimizes_largest_cost():
    cost = CostMatrix.from_matrix([[1, 4], [4, 6]])
    assert cost.minimal_assignment() == {0: (0, 1), 1: (1, 6)}
    assert cost.bottleneck_assignment() == {0: (1, 4), 1: (0, 4)}


def test_bottleneck_assignment_skips_missing_costs():
    cost = CostMatrix([(0, "a", 5), (1, "a", 1), (1, "b", 9)])
    assert cost.bottleneck_assignment() == {0: ("a", 5), 1: ("b", 9)}


def test_bottleneck_assignment_of_nothing():
    assert CostMatrix[int, int, int]([]).bottleneck_assignment() == {}


def test_bottleneck_assignment_without_a_full_matching():
    cost = CostMatrix([(0, "a", 1), (1, "a", 2), (2, "b", 3), (2, "c", 4)])
    with pytest.raises(ValueError, match="cannot assign each of the 3 rows"):
        cost.bottleneck_assignment()


def test_bottleneck_assignment_with_more_rows_than_columns():
    cost = CostMatrix.from_matrix([[1], [2]])
    with pytest.raises(ValueError, match="cannot assign each of the 2 rows"):
        cost.bottleneck_assignment()


@given(
    st.integers(min_value=1, max_value=5).flatmap(
        lambda n: st.lists(
            st.lists(st.integers(min_value=0, max_value=20), min_size=n, max_size=n),
            min_size=n,
            max_size=n,
        )
    )
)
def test_bottleneck_assignment_matches_brute_force(matrix: list[list[int]]):
    assignment = CostMatrix.from_matrix(matrix).bottleneck_assignment()
    assert sorted(assignment) == list(range(len(matrix)))
    assert len({col for col, _ in assignment.values()}) == len(matrix)
    assert all(matrix[row][col] == cost for row, (col, cost) in assignment.items())
    best = min(
        max(matrix[row][col] for row, col in enumerate(perm))
        for perm in permutations(range(len(matrix)))
    )
    assert max(cost for _, cost in assignment.values()) == best
