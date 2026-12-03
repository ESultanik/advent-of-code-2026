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


"""
--- Part Two ---
As you're finishing your analysis, one of the Elves points out that the local afforestation protocols don't actually require that the trees be planted in a grid-aligned way. The resulting squares might be rotated!

Your job is once again to count squares, but now, you'll need to include squares at any rotation. For example, these maps each contain one square:

#...#
.....
.....
.....
#...#
.#...
....#
.....
#....
...#.
..#..
.....
#...#
.....
..#..
....#..
.......
#......
.......
......#
.......
..#....
These maps each contain 6 squares (four small squares, a medium square, and a large square):

#..#..#
.......
.......
#..#..#
.......
.......
#..#..#
..#....
....#..
.#....#
...#...
#....#.
..#....
....#..
This map contains 5 squares:

#.###
.##.#
##.##
.#.#.
.##.#
This map contains 196 squares:

#######
#######
#######
#######
#######
#######
#######
Analyze your map again. Allowing for rotated squares, how many squares does the map contain?
"""


def square_points(r1: int, c1: int, r2: int, c2: int) -> tuple[tuple[int, int], tuple[int, int]]:
    if c1 > c2:
        r1, c1, r2, c2 = r2, c2, r1, c1

    dx = c2 - c1
    dy = r2 - r1

    return (r1 + dx, c1 - dy), (r2 + dx, c2 - dy)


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
.#...
....#
.....
#....
...#.
""",
    result=1,
)
@example(
    """\
..#..
.....
#...#
.....
..#..
""",
    result=1,
)
@example(
    """\
....#..
.......
#......
.......
......#
.......
..#....
""",
    result=1,
)
@example(
    """\
#..#..#
.......
.......
#..#..#
.......
.......
#..#..#
""",
    result=6,
)
@example(
    """\
..#....
....#..
.#....#
...#...
#....#.
..#....
....#..
""",
    result=6,
)
@example(
    """\
#.###
.##.#
##.##
.#.#.
.##.#
""",
    result=5,
)
@example(
    """\
#######
#######
#######
#######
#######
#######
#######
""",
    result=196,
)
@challenge(day=3, part=2)
def rotated_squares(lines: list[str]) -> int:
    tree_positions: set[tuple[int, int]] = set()
    rows = 0
    cols = 0
    for row, line in enumerate(lines):
        for col, c in enumerate(line):
            if c == "#":
                tree_positions.add((row, col))
                rows = max(rows, row)
                cols = max(cols, col)
    squares: set[frozenset[tuple[int, int]]] = set()
    for (r1, c1), (r2, c2) in combinations(tree_positions, 2):
        points = square_points(r1, c1, r2, c2)
        if all(p in tree_positions for p in points):
            square = frozenset(((r1, c1), (r2, c2)) + points)
            if square not in squares:
                squares.add(square)
    return len(squares)
