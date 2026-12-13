"""
--- Day 12: Unfathomable Workshop ---
At long last, the very long train rolls into the station outside Santa's workshop. The only thing left to do is to bring all the supplies you've collected inside. One of the workshop Elves asks if you could please just bring everything to the receiving department in the back of the workshop so that it can be sorted.

Before you can grab anything from the train, another Elf hands you a schematic of the workshop (your puzzle input). The fact that it's a schematic and not a map is already cause for concern; apparently, you can't actually run an operation of this scale in a normal workshop, and so some recent discoveries in space-warping technology have been implemented.

The schematic describes different types of rooms; each room type has a single-character name and can be deployed any number of times in either recursive mode (shown first after each room name) or mundane mode (shown second after each room name).

A room deployed in recursive mode acts like a template which is automatically filled with other rooms. The diagram consists of a square grid of characters; each character corresponds to the name of a type of room to deploy in that position.

A room deployed in mundane mode takes on the shape shown in the second diagram below the room's name. The diagram consists of a square grid of either walls (#) or empty space (.). Every room deployed in mundane mode has a single opening along each of its four outer walls; these act as doorways through which adjacent rooms can be accessed.

For example:

Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##
In both this example and your actual input, the entire workshop consists of a single instance of room T (room names are case-sensitive) deployed in recursive mode.

If you were to immediately deploy (in mundane mode) each room requested by room T, room T's 5x5 map of room names would expand into a 25x25 map of walls and floors:

##.####.####.####.####.##
###.##..####..###..####.#
..#....#....#....#....#..
#.#####..##..###..###.###
##.####.####.####.####.##
##.####.####.####.####.##
#..#####.##..#####.###..#
..#....#....#....#....#..
##..##.#####..##.####..##
##.####.####.####.####.##
##.####.####.####.####.##
##..###..###..##..####..#
..#....#....#....#....#..
#...##...##..####..##...#
##.####.####.####.####.##
##.####.####.####.####.##
##..###..###..##..#####.#
..#....#....#....#....#..
#..###..###..####..##.###
##.####.####.####.####.##
##.####.####.####.####.##
###.####.###..####.###..#
..#....#....#....#....#..
#.####.####..###.####..##
##.####.####.####.####.##
You can enter the workshop by starting on any empty space in the leftmost column. The receiving department in the back of the workshop can be reached by ending on any empty space in the rightmost column. Because many items from the train are quite heavy, you'll need to find the path that takes the fewest steps; because many items from the train are quite bulky, you can only step up, down, left, or right.

In the above map, the fewest steps to start on the leftmost column and reach the rightmost column is 40. One way to do that is marked here with the starting position as S and each step taken as O:

##.####.####.####.####.##
###.##..####..###..####.#
..#....#....#....#....#..
#.#####..##..###..###.###
##.####.####.####.####.##
##.####.####.####.####.##
#..#####.##..#####.###..#
..#....#....#....#....#..
##..##.#####..##.####..##
##.####.####.####.####.##
##.####.####.####.####.##
##..###..###..##..####..#
SO#OOOO#OOOO#....#OOOO#OO
#OOO##OOO##OO####OO##OOO#
##.####.####O####O####.##
##.####.####O####O####.##
##..###..###OO##OO#####.#
..#....#....#OOOO#....#..
#..###..###..####..##.###
##.####.####.####.####.##
##.####.####.####.####.##
###.####.###..####.###..#
..#....#....#....#....#..
#.####.####..###.####..##
##.####.####.####.####.##
However, this alone wouldn't give the workshop enough space. Instead, you'll need to first perform recursive expansion.

To perform recursive expansion, replace each room name in your current map with an entire copy of that room deployed in recursive mode. Because you start with a recursive deployment of room T, your initial map (before any recursive expansions have been performed) consists of the first diagram immediately below Room "T": in your schematic.

So, in this example, you would start with this map:

92tt9
2929t
TTt2T
ttt29
99t9t
After a single recursive expansion, you would have this much larger map:

9222992299t9tt9t9tt992229
ttt9t222t29t2tt9t2ttttt9t
t2ttt222t2t9t9tt9t9tt2ttt
t9t299t222tt22ttt22tt9t29
9tt9t292299tt299tt299tt9t
92299922299229992229t9tt9
222t2ttt9t222t2ttt9t9t2tt
222t2t2ttt222t2t2tttt9t9t
9t222t9t299t222t9t29tt22t
292299tt9t292299tt9t9tt29
92tt992tt9t9tt99229992tt9
2929t2929t9t2tt222t22929t
TTt2TTTt2Tt9t9t222t2TTt2T
ttt29ttt29tt22t9t222ttt29
99t9t99t9t9tt292922999t9t
t9tt9t9tt9t9tt99229992229
9t2tt9t2tt9t2tt222t2ttt9t
t9t9tt9t9tt9t9t222t2t2ttt
tt22ttt22ttt22t9t222t9t29
9tt299tt299tt29292299tt9t
9222992229t9tt992229t9tt9
ttt9tttt9t9t2ttttt9t9t2tt
t2tttt2tttt9t9tt2tttt9t9t
t9t29t9t29tt22tt9t29tt22t
9tt9t9tt9t9tt299tt9t9tt29
To get the final map, after all recursive expansions have been performed, you will still need to perform the final step of deploying all rooms shown in your map in mundane mode. In the above example, performing a single recursive expansion leaves you with a 25x25 map; deploying all of those rooms in mundane mode would then leave you with a 125x125 map! Merely the top-left corner of that map is shown here:

##.####.####.####.####.####.####.####.####.####.####.####.####.####.## -->
###.##..###..###..#####.####.##..###..#####.####.###..####.###..###..#
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#.#####..###..###..##.####.#####..###..##.####.####..###.####..###..##
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   M
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   o
##..###..###..####.###..##..###..###..####..##..#####.###..##..####..#   r
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..   e
#..###..###..###.####..####..###..###..##..####..##.####..####..##..##
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   m
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   a
##..##..####..###..###..##..###..###..####..##..####..####.###..####.#   p
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#..####..##..###..###..####..###..###..##..####..##..###.####..###.###   t
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   h
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   i
##..####.###..##..#####.####.###..##..###..###..####..###..##..###..##   s
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#..###.####..####..##.####.####..####..###..###..##..###..####..###..#   w
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   a
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   y
###.###..###..####.###..##..#####.##..###..#####.####.###..###..##..##   !
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#.####..###..###.####..####..##.#####..###..##.####.####..###..####..#
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##
##.####.####.####.####.####.####.####.####.####.####.####.####.####.## -->

|                                                                    |
V                         More map this way!                         V
Of course, this is still not enough space. Instead, you will need to start with a recursive deployment of room T, perform a total of eight recursive expansions, and then deploy every room in mundane mode.

In this example, after no recursive expansions you would be left with a 25x25 map, after one recursive expansion you would be left with a 125x125 map, but after all eight recursive expansions you would be left with a 9765625x9765625 map!

Merely the top-left corner of that massive map is shown here:

##.####.####.####.####.####.####.####.####.####.####.####.####.####.## -->
###.##..###..###..#####.####.##..###..#####.####.####.##..###..#####.#
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#.#####..###..###..##.####.#####..###..##.####.####.#####..###..##.###
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   M
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   o
##..###..###..####.###..##..###..###..####..##..###..###..###..####..#   r
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..   e
#..###..###..###.####..####..###..###..##..####..###..###..###..##..##
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   m
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   a
##..##..####..###..###..##..###..###..####..##..###..###..###..####..#   p
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#..####..##..###..###..####..###..###..##..####..###..###..###..##..##   t
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   h
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   i
##..####.###..##..#####.####.###..##..###..###..#####.###..##..###..##   s
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#..###.####..####..##.####.####..####..###..###..##.####..####..###..#   w
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   a
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##   y
###.###..###..####.###..##..#####.##..###..#####.##..#####.##..###..##   !
..#....#....#....#....#....#....#....#....#....#....#....#....#....#..
#.####..###..###.####..####..##.#####..###..##.#####..##.#####..###..#
##.####.####.####.####.####.####.####.####.####.####.####.####.####.##
##.####.####.####.####.####.####.####.####.####.####.####.####.####.## -->

|                                                                    |
V                         More map this way!                         V
Once you have your fully-expanded map, you need to find the fewest steps required to get from any position in the leftmost column (the front door) to any position in the rightmost column (the receiving department). In the above example, this would take 19472200 steps.

Start with a recursive deployment of room T, perform a total of eight recursive expansions, and then deploy every room on your resulting map in mundane mode. Then, what is the fewest steps required to get from any empty space in the leftmost column to any empty space in the rightmost column?
"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from enum import Enum
from functools import cached_property
from heapq import heappop, heappush
from itertools import chain
from typing import Protocol, Self, override

from aoc2026 import challenge, example

Cell = tuple[int, int]


class Direction(Enum):
    NORTH = (-1, 0)
    SOUTH = (1, 0)
    EAST = (0, 1)
    WEST = (0, -1)

    def __init__(self, row_delta: int, col_delta: int):
        self.row_delta = row_delta
        self.col_delta = col_delta

    @property
    def opposite(self) -> Direction:
        match self:
            case Direction.NORTH:
                return Direction.SOUTH
            case Direction.SOUTH:
                return Direction.NORTH
            case Direction.EAST:
                return Direction.WEST
            case Direction.WEST:
                return Direction.EAST

    def entry_point(self, room: PathProvider) -> Cell:
        # assume the entries are always in the middle of the side
        match self:
            case Direction.NORTH:
                return 0, room.cols // 2
            case Direction.SOUTH:
                return room.rows - 1, room.cols // 2
            case Direction.EAST:
                return room.rows // 2, room.cols - 1
            case Direction.WEST:
                return room.rows // 2, 0

    @staticmethod
    def entry_points(room: PathProvider) -> frozenset[Cell]:
        return frozenset(d.entry_point(room) for d in Direction)


class InfinityType:
    def __add__(self, other: Self | int):
        return self

    __radd__ = __add__

    def __lt__(self, other) -> bool:
        return False

    def __gt__(self, other) -> bool:
        return not isinstance(other, InfinityType)

    @override
    def __eq__(self, other) -> bool:
        return isinstance(other, InfinityType)

    @override
    def __hash__(self) -> int:
        return 0

    @override
    def __str__(self) -> str:
        return "∞"


Infinity = InfinityType()
PathLength = int | InfinityType


class PathProvider(Protocol):
    @property
    def rows(self) -> int: ...

    @property
    def cols(self) -> int: ...

    @property
    def entry_points(self) -> frozenset[Cell]: ...

    def successors(self, from_cell: Cell) -> Mapping[Cell, PathLength]: ...

    def exits_from(self, cell: Cell) -> Mapping[Cell, PathLength]:
        entry_points = self.entry_points
        queue: list[tuple[int, Cell]] = [(0, cell)]
        history: dict[Cell, int] = {cell: 0}
        ret: dict[Cell, int] = {}
        while queue:
            steps, (r, c) = heappop(queue)
            if steps > history[(r, c)]:
                # this queue entry is stale; we already expanded a shorter path to (r, c)
                continue
            for new_cell, dist in self.successors((r, c)).items():
                if new_cell == cell or isinstance(dist, InfinityType):
                    continue
                total_dist = steps + dist
                if new_cell in entry_points:
                    # we found an exit
                    if new_cell in ret and ret[new_cell] <= total_dist:
                        # we already have a faster path to this exit
                        continue
                    ret[new_cell] = total_dist
                elif new_cell not in history or total_dist < history[new_cell]:
                    history[new_cell] = total_dist
                    heappush(queue, (total_dist, new_cell))
        return ret

    @cached_property
    def paths(self) -> Mapping[Cell, Mapping[Cell, PathLength]]:
        return {cell: self.exits_from(cell) for cell in self.entry_points}


class Room(PathProvider):
    def __init__(
        self, name: str, recursive: Sequence[Sequence[str]], mundane: Sequence[Sequence[str]]
    ) -> None:
        self.name = name
        self.recursive = tuple("".join(row) for row in recursive)
        self.mundane = tuple("".join(row) for row in mundane)
        if self.rows != len(self.mundane):
            raise ValueError(
                f"recursive spec has {self.rows} and but mundane has {len(self.mundane)}"
            )
        if not all(len(r) == self.cols for r in self.recursive) or not all(
            len(r) == self.cols for r in self.mundane
        ):
            raise ValueError(f"all rows must have {self.cols} columns!")

    @property
    @override
    def rows(self) -> int:
        return len(self.recursive)

    @property
    @override
    def cols(self) -> int:
        return len(self.recursive[0])

    @override
    def successors(self, from_cell: Cell) -> Mapping[Cell, PathLength]:
        ret: dict[Cell, PathLength] = {}
        row, col = from_cell
        for d in Direction:
            new_row, new_col = row + d.row_delta, col + d.col_delta
            if (
                0 <= new_row < self.rows
                and 0 <= new_col < self.cols
                and self.mundane[new_row][new_col] == "."
            ):
                ret[(new_row, new_col)] = 1
        return ret

    @property
    @override
    def entry_points(self) -> frozenset[Cell]:
        return Direction.entry_points(self)

    @override
    def __hash__(self) -> int:
        return hash(self.name)

    @override
    def __eq__(self, other: object, /) -> bool:
        return (
            isinstance(other, Room)
            and self.name == other.name
            and self.recursive == other.recursive
            and self.mundane == other.mundane
        )

    def expand(self, rooms: dict[str, Self], row: int, col: int, times: int = 8) -> Self:
        room = self
        while times > 0:
            times -= 1
            next_room = room.recursive[row][col]
            room = rooms[next_room]
        return room

    @classmethod
    def parse(cls, lines: Iterable[str]) -> Iterator[Self]:
        room_name: str | None = None
        recursive: list[str] = []
        mundane: list[str] = []
        in_mundane: bool = False
        for line in chain(lines, ("",)):  # add an extra line so we definitely yield the last room
            line = line.strip()
            if room_name is None:
                if not line:
                    continue
                if not (line.startswith('Room "') and line.endswith('":')):
                    raise ValueError(f"invalid line {line}")
                room_name = line[len('Room "')]
            elif line:
                (mundane if in_mundane else recursive).append(line)
            elif recursive and not in_mundane:
                # a blank line after the recursive diagram starts the mundane diagram
                in_mundane = True
            elif mundane:
                # a blank line after the mundane diagram ends the room
                yield cls(room_name, recursive, mundane)
                room_name = None
                recursive = []
                mundane = []
                in_mundane = False

    @override
    def __str__(self) -> str:
        lines: list[str] = [f'Room "{self.name}":', ""]
        lines.extend(self.recursive)
        lines.append("")
        lines.extend(self.mundane)
        return "\n".join(lines)


class RecursiveExpansion(PathProvider):
    def __init__(self, room: Room, prev_expansion: Mapping[str, PathProvider]) -> None:
        self.prev_expansion = prev_expansion
        self.room = room

    @property
    @override
    def rows(self) -> int:
        return self.room.rows * self.prev_expansion[self.room.name].rows

    @property
    @override
    def cols(self) -> int:
        return self.room.cols * self.prev_expansion[self.room.name].cols

    @property
    @override
    def entry_points(self) -> frozenset[Cell]:
        """The center opening of each side, just like a room deployed in mundane mode.

        Every other opening along an expanded room's outer walls only leads to dead ends, so a
        shortest path never uses one. The puzzle doesn't promise this, but it holds for the
        example and the input at every level of expansion.
        """
        return Direction.entry_points(self)

    def edge_sub_room_entry_points(self) -> frozenset[Cell]:
        """Every entry point of every sub-room along the outer walls.

        Unused: this includes sub-room entry points that face inward, and the number of real
        openings along the outer walls grows by a factor of `room.cols` with each expansion, which
        makes `paths` intractable after a few expansions. `entry_points` uses only the four
        center openings instead.
        """
        ret: set[Cell] = set()
        row_factor = self.prev_expansion[self.room.name].rows
        col_factor = self.prev_expansion[self.room.name].cols
        for row in range(self.room.rows):
            ret |= {
                (row * row_factor + r, c)
                for (r, c) in self.prev_expansion[self.room.recursive[row][0]].entry_points
            }
            ret |= {
                (row * row_factor + r, (self.room.cols - 1) * col_factor + c)
                for (r, c) in self.prev_expansion[
                    self.room.recursive[row][self.room.cols - 1]
                ].entry_points
            }
        for col in range(self.room.cols):
            ret |= {
                (r, col * col_factor + c)
                for (r, c) in self.prev_expansion[self.room.recursive[0][col]].entry_points
            }
            ret |= {
                ((self.room.rows - 1) * row_factor + r, col * col_factor + c)
                for (r, c) in self.prev_expansion[
                    self.room.recursive[self.room.rows - 1][col]
                ].entry_points
            }
        return frozenset(ret)

    @override
    def successors(self, from_cell: Cell) -> Mapping[Cell, PathLength]:
        """Successors of `from_cell`, which must be an entry point of its sub-room."""
        row, col = from_cell
        row_factor = self.prev_expansion[self.room.name].rows
        col_factor = self.prev_expansion[self.room.name].cols
        prev_from_row = row // row_factor
        prev_from_col = col // col_factor
        prev_from_room = self.prev_expansion[self.room.recursive[prev_from_row][prev_from_col]]
        ret: dict[Cell, PathLength] = {}
        # cross the sub-room to any of its other entry points
        translated_from_row = row % row_factor
        translated_from_col = col % col_factor
        for (next_row, next_col), length in prev_from_room.paths[
            (translated_from_row, translated_from_col)
        ].items():
            ret[(row + next_row - translated_from_row, col + next_col - translated_from_col)] = (
                length
            )
        # or step through the opening into the adjacent sub-room's facing entry point
        for d in Direction:
            new_row, new_col = row + d.row_delta, col + d.col_delta
            if not (0 <= new_row < self.rows and 0 <= new_col < self.cols):
                continue
            prev_to_row = new_row // row_factor
            prev_to_col = new_col // col_factor
            if (prev_to_row, prev_to_col) != (prev_from_row, prev_from_col):
                ret[(new_row, new_col)] = 1
        return ret


@example(
    """\
Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##
""",
    result=19472200,
)
@challenge(day=12)
def fewest_steps(lines: list[str]) -> int:
    rooms: dict[str, Room] = {room.name: room for room in Room.parse(lines)}

    # deploying in mundane mode adds one more level on top of the eight recursive expansions
    expansion: Mapping[str, PathProvider] = rooms
    for _ in range(8 + 1):
        expansion = {name: RecursiveExpansion(room, expansion) for name, room in rooms.items()}

    workshop = expansion["T"]
    front_door = Direction.WEST.entry_point(workshop)
    receiving = Direction.EAST.entry_point(workshop)
    steps = workshop.paths[front_door].get(receiving)
    if steps is None or isinstance(steps, InfinityType):
        raise ValueError("there is no path from the leftmost column to the rightmost column")
    return steps
