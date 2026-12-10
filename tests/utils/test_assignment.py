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
