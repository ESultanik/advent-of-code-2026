"""
--- Day 3: Foggy Forest ---
The train comes to a stop in a large, misty forest. The Elves are here for petrichor, and they need the highest quality petrichor possible. The best petrichor comes from natural forests, but the Elves are having trouble remembering whether this part of the forest is natural or artificial.

The local afforestation protocols call for trees in artificial forests to be somewhat evenly spaced, causing them to sometimes appear in predictable arrangements. Even if the forest has been left unattended for a while, these predictable arrangements can sometimes still be detected.

That's where you come in. The Elves hand you a map of all of the trees in the area (your puzzle input).

The map is a grid where each position either contains a tree (#) or just ground (.). Your job is to count the number of times that four trees occur exactly at the four corners of a grid-aligned square.

For example, each of these small maps contains one square:

#...#
.....
.....
.....
#...#
.#..#
.....
.....
.#..#
.....
.....
.....
.##..
.##..
.....
#.###
.##.#
##.##
.#.#.
.##.#
These maps each contain two squares:

#..#
.##.
.##.
#..#
#...#
.....
..#.#
.....
#.#.#
#...#..
.......
..#...#
.......
#...#..
.......
..#...#
.##..
.##.#
.....
#.##.
..##.
This map contains 5 squares (four small and one large):

#.#.#
.....
#.#.#
.....
#.#.#
This map contains 30 squares:

#####
#####
#####
#####
#####
Analyze your map of all the trees in the area. How many squares does the map contain?
"""

from collections import defaultdict
from itertools import combinations

from aoc2026 import challenge, example


@example(
    """\
#...#
.....
.....
.....
#...#
""",
    result=1,
)
@example(
    """\
.#..#
.....
.....
.#..#
.....
""",
    result=1,
)
@example(
    """\
.....
.....
.##..
.##..
.....
""",
    result=1,
)
@example(
    """\
#.###
.##.#
##.##
.#.#.
.##.#
""",
    result=1,
)
@example(
    """\
#..#
.##.
.##.
#..#
""",
    result=2,
)
@example(
    """\
#...#
.....
..#.#
.....
#.#.#
""",
    result=2,
)
@example(
    """\
#...#..
.......
..#...#
.......
#...#..
.......
..#...#
""",
    result=2,
)
@example(
    """\
.##..
.##.#
.....
#.##.
..##.
""",
    result=2,
)
@example(
    """\
#.#.#
.....
#.#.#
.....
#.#.#
""",
    result=5,
)
@example(
    """\
#####
#####
#####
#####
#####
""",
    result=30,
)
@challenge(day=3)
def num_squares(lines: list[str]) -> int:
    tree_positions: dict[int, set[int]] = defaultdict(set)
    rows = 0
    cols = 0
    for row, line in enumerate(lines):
        for col, c in enumerate(line):
            if c == "#":
                tree_positions[row].add(col)
                rows = max(rows, row)
                cols = max(cols, col)
    squares = 0
    for row, rowdata in tree_positions.items():
        for c1, c2 in combinations(rowdata, 2):
            if c1 > c2:
                c1, c2 = c2, c1
            square_size = c2 - c1
            if row + square_size in tree_positions and tree_positions[row + square_size].issuperset(
                {c1, c2}
            ):
                squares += 1
    return squares
