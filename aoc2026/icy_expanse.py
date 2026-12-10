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

import heapq
from collections import deque
from collections.abc import Iterable, Iterator
from enum import Enum
from typing import Self, override

from aoc2026 import challenge, example
from aoc2026.utils.assignment import CostMatrix


class Broadcast(Enum):
    UP = "U", -1, 0
    DOWN = "D", 1, 0
    LEFT = "L", 0, -1
    RIGHT = "R", 0, 1

    def __init__(self, symbol: str, row_delta: int, col_delta: int):
        self.symbol = symbol
        self.row_delta = row_delta
        self.col_delta = col_delta

    @override
    def __str__(self) -> str:
        return self.symbol


class _SearchNode:
    __slots__ = "_heuristic", "broadcast", "path_cost", "prev", "puzzle", "robots"

    def __init__(
        self,
        puzzle: Map,
        robots: tuple[tuple[int, int], ...],
        broadcast: Broadcast | None = None,
        prev: Self | None = None,
    ):
        self.puzzle = puzzle
        self.robots: tuple[tuple[int, int], ...] = robots
        self.broadcast: Broadcast | None = broadcast
        self.prev: Self | None = prev
        if prev is None:
            self.path_cost = 0
        else:
            self.path_cost = prev.path_cost + 1
        self._heuristic: int | None = None

    def sequence(self) -> tuple[Broadcast, ...]:
        sn: Self | None = self
        result: list[Broadcast] = []
        while sn is not None:
            if sn.broadcast is not None:
                result.append(sn.broadcast)
            sn = sn.prev
        return tuple(reversed(result))

    @property
    def heuristic(self) -> int:
        """The fewest broadcasts that could still move every robot onto its own shelter.

        One broadcast moves each robot at most one step, so no sequence is shorter than the
        longest walk in the best assignment of robots to shelters.
        """
        if self._heuristic is None:
            costs = CostMatrix[int, tuple[int, int], int](
                (i, shelter, distances[robot])
                for i, robot in enumerate(self.robots)
                for shelter, distances in self.puzzle.shelter_distances.items()
                if robot in distances
            )
            self._heuristic = max(cost for _, cost in costs.bottleneck_assignment().values())
        return self._heuristic

    @property
    def f_cost(self) -> int:
        return self.path_cost + self.heuristic

    @property
    def is_goal(self) -> bool:
        return frozenset(self.robots) == frozenset(self.puzzle.shelters)

    def apply(self, broadcast: Broadcast) -> Self | None:
        new_robot_positions: list[tuple[int, int]] = []
        for row, col in self.robots:
            new_row, new_col = row + broadcast.row_delta, col + broadcast.col_delta
            if (new_row, new_col) in new_robot_positions or self.puzzle.is_crystal(
                new_row, new_col
            ):
                new_robot_positions.append((row, col))
            else:
                new_robot_positions.append((new_row, new_col))
        ret = tuple(new_robot_positions)
        if ret == self.robots:
            # nothing changed!
            return None
        return self.__class__(self.puzzle, ret, broadcast, self)

    def successors(self) -> Iterator[Self]:
        for b in Broadcast:
            sn = self.apply(b)
            if sn is not None:
                yield sn

    def __lt__(self, other: Self) -> bool:
        return (self.f_cost, -self.path_cost) < (other.f_cost, -other.path_cost)


class Map:
    def __init__(self, lines: Iterable[str]):
        self._map: tuple[str, ...] = tuple(map(str.strip, lines))
        self.robots: tuple[tuple[int, int], ...] = tuple(
            (i, j) for i, row in enumerate(self._map) for j, c in enumerate(row) if c == "@"
        )
        self.shelters: tuple[tuple[int, int], ...] = tuple(
            (i, j) for i, row in enumerate(self._map) for j, c in enumerate(row) if c == "S"
        )
        self.shelter_distances: dict[tuple[int, int], dict[tuple[int, int], int]] = {
            shelter: self._distances_from(shelter) for shelter in self.shelters
        }

    def _distances_from(self, source: tuple[int, int]) -> dict[tuple[int, int], int]:
        distances: dict[tuple[int, int], int] = {source: 0}
        queue = deque([source])
        while queue:
            row, col = queue.popleft()
            for b in Broadcast:
                neighbor = (row + b.row_delta, col + b.col_delta)
                if neighbor not in distances and not self.is_crystal(*neighbor):
                    distances[neighbor] = distances[(row, col)] + 1
                    queue.append(neighbor)
        return distances

    def is_crystal(self, row: int, col: int) -> bool:
        return (
            row < 0
            or row >= len(self._map)
            or col < 0
            or col >= len(self._map[0])
            or self._map[row][col] == "#"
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

    def broadcast_sequence(self) -> tuple[Broadcast, ...]:
        queue: list[_SearchNode] = [_SearchNode(self, self.robots)]
        best_cost: dict[tuple[tuple[int, int], ...], int] = {self.robots: 0}
        while queue:
            node = heapq.heappop(queue)
            if node.path_cost > best_cost[node.robots]:
                # a cheaper path to this state was found after this node was queued
                continue
            if node.is_goal:
                return node.sequence()
            for s in node.successors():
                if s.path_cost < best_cost.get(s.robots, s.path_cost + 1):
                    best_cost[s.robots] = s.path_cost
                    heapq.heappush(queue, s)
        raise ValueError("No solution!")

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


"""
--- Part Two ---
Unfortunately, transmitting the instruction sequences you've proposed would generate too much interference and risk destabilizing the time crystals.

There is an alternative that could reduce the amount of transmitted data, but it's experimental and harder to use: broadcast mode.

In broadcast mode, you can no longer send instructions to a single robot. Instead, you can only send an instruction to all robots in a group. So, if you send a group an instruction to move right, every robot in the group will move right if it is able to do so (and will otherwise do nothing).

For each group, you need to find the minimum number of instructions required so that every robot is in a shelter at the same time. Robots don't all need to enter the shelter at the same time; robots can wait in shelters while other robots in the group finish their journey. However, robots still follow instructions while in a shelter; if a robot is in a shelter but receives an instruction it can follow, it will leave the shelter, and will need to be instructed to return to it.

Using broadcast mode, the group of robots in the first region of the above example can be moved into shelters after only 21 instructions. One way to achieve this is via RRRRDLLLLDDDDRRUURRDD:

Initial state:
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 1 (right):
###################
#@#...#.@...#.@...#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 2 (right):
###################
#@#...#..@..#..@..#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 3 (right):
###################
#@#...#...@.#...@.#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 4 (right):
###################
#@#...#....@#....@#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 5 (down):
###################
#.#...#.....#....@#
#@#.#.#.###@#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 6 (left):
###################
#.#...#.....#...@.#
#@#.#.#.###@#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 7 (left):
###################
#.#...#.....#..@..#
#@#.#.#.###@#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 8 (left):
###################
#.#...#.....#.@...#
#@#.#.#.###@#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 9 (left):
###################
#.#...#.....#@....#
#@#.#.#.###@#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 10 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#@#####
#@..#.#.#.#@#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

After instruction 11 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#@#...#
#@#####.#.#@#.#.#.#
#....S#...#S#...#S#
###################

After instruction 12 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#@#.#.#
#@...S#...#@#...#S#
###################

After instruction 13 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#@...S#...#@#@..#S#
###################

After instruction 14 (right):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#.@..S#...#@#.@.#S#
###################

After instruction 15 (right):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#..@.S#...#@#..@#S#
###################

After instruction 16 (up):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#@#.#@#.#
#..@.S#...#S#...#S#
###################

After instruction 17 (up):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#@#.#@..#
#.#####.#.#.#.#.#.#
#..@.S#...#S#...#S#
###################

After instruction 18 (right):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#@#.#.@.#
#.#####.#.#.#.#.#.#
#...@S#...#S#...#S#
###################

After instruction 19 (right):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#@#.#..@#
#.#####.#.#.#.#.#.#
#....@#...#S#...#S#
###################

After instruction 20 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#@#.#.#@#
#....@#...#S#...#S#
###################

After instruction 21 (down):
###################
#.#...#.....#.....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....@#...#@#...#@#
###################
In the second region of the example, the fewest instructions required to place all four robots in shelters is 16; one way to do this is by broadcasting the instruction sequence DDRRRRDDLLDRDRRR.

In the third region of the example, the fewest instructions required to place all three robots in shelters is 34; one way to do this is by broadcasting the instruction sequence RRRLDLLDDDDRRDDRRRRUULLLUURRRRDDDD.

Using broadcast mode, for each region, determine the minimum number of instructions required to move every robot in that region into its own shelter. What do you get if you multiply these values together?
"""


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
    result=21,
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
    result=16,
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
    result=34,
)
@challenge.next_part()
def broadcast_mode(lines: list[str]) -> int:
    product: int = 1
    for puzzle in parse_maps(lines):
        product *= len(puzzle.broadcast_sequence())
    return product
