"""
--- Day 10: Icy Expanse ---
The train comes to rest alongside a large frozen lake. The thick layer of ice makes the lakebed an ideal location for harvesting time crystals, which are absolutely critical for... actually, nobody seems to know what they're for. But you apparently need a lot of them.

The time crystals are harvested by groups of robots; to prevent interference, each group of robots is isolated from the others. Before time crystals can be safely collected from a particular group of robots, all of the robots need to be simultaneously safe in specially-shielded shelters.

Each robot's area is mildly labyrinthian; after hearing stories of your adventures on Neptune, the Elves have asked if you can help navigate the robots to safety. They would like to minimize the amount of time that the delicate harvesting operations are disrupted.

Fortunately, the Elves already have a complete map of the region managed by each group of robots (your puzzle input). Regions are separated by blank lines; each region consists of paths (.), crystals (#), robots (@), and shelters (S). (Robots are shown in their starting position; each robot starts on a path tile.) For example:

###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
As many times as you need to, you can send any single robot an instruction to move up, down, left, or right. For each region, you need to determine the fewest instructions required to move all robots onto a shelter. Robots may only occupy paths or shelters; they will never move onto crystals, as doing so would disrupt them. Two robots may not simultaneously occupy the same path or shelter.

Consider the first region in the above example:

###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################
This region contains three robots and three shelters. The fewest instructions required to place all three robots in separate shelters is 28; one way to do this is:

The leftmost robot can move to a shelter in 8 instructions: DDDDRRRR
The middle robot can move to a shelter in 8 instructions: RRRRDDDD
The last robot can move to a shelter in 12 instructions: DDDDRRUURRDD
The second region contains four robots. The fewest instructions required to place all four robots in shelters is 36.

The third region contains three robots. The fewest instructions required to place all three robots in shelters is 48.

Due to issues with signal interference, the Elves need to know what you get if you multiply together the minimum instructions required for each region. In this example, this product is 28 * 36 * 48 = 48384.

For each region, determine the minimum number of instructions required to move every robot in that region into its own shelter. What do you get if you multiply these values together?
"""

from collections import deque
from collections.abc import Iterable, Iterator
from typing import override

from aoc2026 import challenge, example
from aoc2026.utils.assignment import CostMatrix


class Map:
    def __init__(self, lines: Iterable[str]):
        self._map: tuple[str, ...] = tuple(map(str.strip, lines))
        self.robots: tuple[tuple[int, int], ...] = tuple(
            (i, j) for i, row in enumerate(self._map) for j, c in enumerate(row) if c == "@"
        )
        self.shelters: tuple[tuple[int, int], ...] = tuple(
            (i, j) for i, row in enumerate(self._map) for j, c in enumerate(row) if c == "S"
        )

    def shortest_path_to_shelters(
        self, from_row: int, from_col: int
    ) -> tuple[tuple[tuple[int, int], ...] | None, ...]:
        # BFS
        result: list[tuple[tuple[int, int], ...] | None] = [None] * len(self.shelters)
        queue: deque[tuple[tuple[int, int], ...]] = deque()
        queue.append(((from_row, from_col),))
        while queue and sum(1 for r in result if r is not None) < len(self.shelters):
            path = queue.popleft()
            row, col = path[-1]
            if self._map[row][col] == "S":
                shelter_index = self.shelters.index((row, col))
                result[shelter_index] = path
                if len(result) == len(self.shelters):
                    return tuple(result)
                continue
            for row_delta, col_delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                next_row, next_col = row + row_delta, col + col_delta
                if (next_row, next_col) in path:
                    # don't backtrack or walk in loops
                    continue
                elif self._map[next_row][next_col] == "#":
                    # can't walk through crystals
                    continue
                queue.append(path + ((next_row, next_col),))
        return tuple(result)

    @override
    def __str__(self):
        return "\n".join(self._map)


def parse_maps(lines: list[str]) -> Iterator[Map]:
    map_start = 0
    num_lines = 0
    for i, line in enumerate(lines):
        num_lines += 1
        if not line.strip():
            yield Map(lines[map_start:i])
            map_start = i + 1
    if map_start < num_lines:
        yield Map(lines[map_start:])


@example(
    """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################
""",
    result=28,
)
@example(
    """\
#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################
""",
    result=36,
)
@example(
    """\
#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
""",
    result=48,
)
@example(
    """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
""",
    result=48384,
)
@challenge(day=10)
def min_instructions(lines: list[str]) -> int:
    product: int = 1
    for puzzle in parse_maps(lines):
        # print(str(puzzle))
        costs = CostMatrix[int, int, int](
            (
                (i, j, len(sp) - 1)
                for i, r in enumerate(puzzle.robots)
                for j, sp in enumerate(puzzle.shortest_path_to_shelters(*r))
                if sp is not None
            )
        )
        # print(str(costs))
        # print(costs.minimal_assignment())
        product *= sum(c[1] for c in costs.minimal_assignment().values() if c is not None)
    return product
