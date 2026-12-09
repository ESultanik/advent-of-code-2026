"""
--- Day 9: Peaceful Parlor ---
The Elves don't actually need a shipment of anything from this ice cream parlor. They just wanted to stop for ice cream.

You all head inside and start to order when the staff there politely inform you that their soft serve machine is currently broken. Seeing the look of dismay on the Elves' faces, you sigh and ask for a screwdriver.

The inside of the machine is a tangled mess of wires. You locate the mainboard and discover that something has damaged most of the traces! The side with all the components seems fine, so you make a quick sketch of the damaged side (your puzzle input).

The mainboard uses an unusual design; everything is aligned to a grid. Each position on the grid contains one of the following tiles:

# is an obstruction; no traces can pass through this tile.
. is a damaged trace. A trace clearly was supposed to be here, but you can't tell what shape it needs to be.
| is a vertical trace. It connects to the tiles above and below it.
- is a horizontal trace. It connects to its left and right.
The last four types of tiles are all corner-shaped traces:
F connects to the tile below it and the tile to the right.
7 connects to the tile below it and the tile to the left.
L connects to the tile above it and the tile to the right.
J connects to the tile above it and the tile to the left.
Every tile on this side of the mainboard is supposed to be either an obstruction or a trace; you just need to figure out what the damaged traces are supposed to be. Fortunately, if you can figure out the traces, the ice cream parlor has a PCB printer you can use to make a replacement mainboard.

You aren't sure why, but on this side of the mainboard, traces always seem to connect in exactly two directions. (There are no T-shaped junctions, for example.) With that knowledge, you should be able to work out what some of the damaged traces must be!

For example:

...#..
......
F...F.
L..7..
......
...#..
This mainboard has many damaged traces, but there are a few damaged traces that could only possibly be a single shape. For instance, the top left corner must be an F shape, since there is no trace above it or to its left:

F..#..
......
F...F.
L..7..
......
...#..
Similarly, the damaged trace just left of the topmost obstruction must be a 7 shape, since it can't connect to anything above it, nor can it connect to an obstruction:

F.7#..
......
F...F.
L..7..
......
...#..
Now, there is enough information to deduce the shape of the trace between those two: it must be a - shape, since there are already two adjacent traces connecting to it:

F-7#..
......
F...F.
L..7..
......
...#..
Continuing in this way, deduce the shape of as many of the damaged traces as you can. In this example, you would end up with this:

F-7#F7
L.....
F..JF.
L..7..
F.....
L-J#LJ
The Elves are worried about how long the new mainboard will take to print. Each trace requires a different number of microseconds to print:

| takes 2 microseconds to print.
- takes 3 microseconds to print.
F takes 5 microseconds to print.
7 takes 7 microseconds to print.
L takes 11 microseconds to print.
J takes 13 microseconds to print.
However, these are only the base print times; to find the actual print time of a tile, you need to multiply the base print time by the tile's position factor. The position factor starts at 1; it goes up by 1 for each tile between this tile and the top edge of the board, and it goes up by 1000 for each tile between this tile and the left edge of the board.

So, the print time of a tile in the top-left corner would be multiplied by a position factor of 1 (1 + 0 + 0), whereas the print time of a tile in the bottom-right corner of a board which is 26 tiles tall and 3 tiles wide would be multiplied by a position factor of 2026 (1 + 25 + 2000). (If that bottom-right tile were a J shape, it would take a total of 26338 microseconds (13 * 2026) to print that one trace.)

You can estimate how long the new mainboard will take to print by adding up the print time of all of the traces you know about so far. (Don't add any time for obstructions or for damaged traces that you can't deduce the shape of.) In the above example, counting the undamaged traces and the traces that you can deduce must be a specific shape, the total print time would be 290521 microseconds.

This tiny mainboard would take 50104 microseconds to print:

F-7
|#|
L-J
This larger mainboard has a lot of damaged traces:

..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
After deducing the shapes of as many traces as possible, this resulting mainboard would take 1853455 microseconds to print:

F7F-.....7
|||F..|L..
..||FJL-..
...LJF-..J
L..7#L..-7
F..JF-.F7|
|F7#L..|||
|||F...JLJ
||||..---7
LJLJL----J
Deduce the shapes of as many damaged traces as you can on the soft serve machine's mainboard. How many microseconds would it take to print a partially-repaired mainboard with as many traces as you can deduce?
"""

from collections.abc import Iterable
from enum import Enum
from typing import Self, override

from aoc2026 import challenge, example


class Neighbor(Enum):
    NORTH = -1, 0
    EAST = 0, 1
    SOUTH = 1, 0
    WEST = 0, -1

    def __init__(self, row_delta: int, col_delta: int):
        self.row_delta = row_delta
        self.col_delta = col_delta

    @property
    def opposite(self) -> Neighbor:
        match self:
            case Neighbor.NORTH:
                return Neighbor.SOUTH
            case Neighbor.EAST:
                return Neighbor.WEST
            case Neighbor.SOUTH:
                return Neighbor.NORTH
            case Neighbor.WEST:
                return Neighbor.EAST


class Trace(Enum):
    DAMAGED = ".", 0, ()
    OBSTRUCTION = "#", 0, ()
    VERTICAL = "|", 2, (Neighbor.NORTH, Neighbor.SOUTH)
    HORIZONTAL = "-", 3, (Neighbor.WEST, Neighbor.EAST)
    TOP_RIGHT = "F", 5, (Neighbor.SOUTH, Neighbor.EAST)
    TOP_LEFT = "7", 7, (Neighbor.WEST, Neighbor.SOUTH)
    BOTTOM_RIGHT = "L", 11, (Neighbor.NORTH, Neighbor.EAST)
    BOTTOM_LEFT = "J", 13, (Neighbor.WEST, Neighbor.NORTH)

    def __init__(self, symbol: str, print_time: int, connected_neighbors: tuple[Neighbor, ...]):
        self.symbol = symbol
        self.print_time = print_time
        self.connected_neighbors: frozenset[Neighbor] = frozenset(connected_neighbors)

    @override
    def __str__(self):
        return self.symbol

    @classmethod
    def from_neighbors(cls, *neighbors: Neighbor) -> Trace:
        if not neighbors:
            return Trace.DAMAGED
        n = frozenset(neighbors)
        for t in cls:
            if t.connected_neighbors == n:
                return t
        return Trace.DAMAGED


class Position:
    __slots__ = "col", "mb", "row", "trace"

    def __init__(self, mb: Mainboard, row: int, col: int, trace: Trace):
        self.row = row
        self.col = col
        self.mb = mb
        self.trace = trace

    def is_connected_to(self, other: Position) -> bool:
        for neighbor in self.trace.connected_neighbors:
            if (
                neighbor.row_delta + self.row == other.row
                and neighbor.col_delta + self.col == other.col
            ):
                return True
        return False

    def can_connect_to(self, other: Position | Neighbor) -> bool:
        if isinstance(other, Neighbor):
            other = self.mb[(self.row + other.row_delta, self.col + other.col_delta)]
        if other.trace == Trace.DAMAGED:
            return True
        elif other.trace == Trace.OBSTRUCTION:
            return False
        else:
            return other.is_connected_to(self)

    @property
    def possible_traces(self) -> frozenset[Trace]:
        if self.trace != Trace.DAMAGED:
            return frozenset((self.trace,))
        possibilities: set[Trace] = set()
        incoming_connections: dict[Neighbor, Position] = {
            n: p for n, p in self.unobstructed_neighbors.items() if p.is_connected_to(self)
        }
        for trace in Trace:
            if trace == Trace.DAMAGED or trace == Trace.OBSTRUCTION:
                continue
            elif not all(n in trace.connected_neighbors for n in incoming_connections):
                # we have an incoming connection from a neighbor that is incompatible with this trace
                continue
            elif all(self.can_connect_to(neighbor) for neighbor in trace.connected_neighbors):
                possibilities.add(trace)
        return frozenset(possibilities)

    @property
    def unobstructed_neighbors(self) -> dict[Neighbor, Position]:
        n: dict[Neighbor, Position] = {}
        for neighbor in Neighbor:
            pos = (self.row + neighbor.row_delta, self.col + neighbor.col_delta)
            p = self.mb[pos]
            if p.trace != Trace.OBSTRUCTION:
                n[neighbor] = p
        return n

    @property
    def print_time(self) -> int:
        if self.trace == Trace.DAMAGED or self.trace == Trace.OBSTRUCTION:
            return 0
        return self.trace.print_time * (1 + self.row + self.col * 1000)

    @override
    def __str__(self):
        return f"{self.trace!s}@({self.row},{self.col})"

    @override
    def __repr__(self):
        return f"<{self!s}>"


class Mainboard:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.positions: dict[tuple[int, int], Position] = {}
        self.damaged_positions: set[tuple[int, int]] = {
            (row, col) for row in range(rows) for col in range(cols)
        }

    @property
    def print_time(self) -> int:
        return sum(p.print_time for p in self.positions.values())

    def set(self, row: int, col: int, trace: Trace) -> Position:
        if trace == Trace.DAMAGED:
            self.damaged_positions.add((row, col))
        else:
            self.damaged_positions.remove((row, col))
        if (row, col) in self.positions:
            existing = self.positions[(row, col)]
            if trace == Trace.DAMAGED:
                del self.positions[(row, col)]
                return existing
            if existing.trace == trace:
                # no change
                return existing
        new_pos = Position(self, row, col, trace)
        if trace != Trace.DAMAGED:
            self.positions[(row, col)] = new_pos
        return new_pos

    def deduce(self):  # noqa: C901
        possible_deductions: set[tuple[int, int]] = set(self.damaged_positions)
        while possible_deductions:
            next_set: set[tuple[int, int]] = set()
            for pos in possible_deductions:
                p = self[pos]
                if p.trace != Trace.DAMAGED:
                    continue
                for trace in Trace:
                    if trace == Trace.DAMAGED or trace == Trace.OBSTRUCTION:
                        continue
                possible_traces = p.possible_traces
                if len(possible_traces) == 1:
                    new_value = next(iter(possible_traces))
                    if new_value != Trace.DAMAGED:
                        # print(f"New value for ({p.row}, {p.col}): {new_value})")
                        self.set(p.row, p.col, new_value)
                        for neighbor in Neighbor:
                            np = self[(p.row + neighbor.row_delta, p.col + neighbor.col_delta)]
                            if np.trace == Trace.DAMAGED:
                                next_set.add((np.row, np.col))
            possible_deductions = next_set & self.damaged_positions

    def __getitem__(self, pos: tuple[int, int]) -> Position:
        if pos[0] < 0 or pos[0] >= self.rows or pos[1] < 0 or pos[1] >= self.cols:
            return Position(self, pos[0], pos[1], Trace.OBSTRUCTION)
        elif pos not in self.positions:
            return Position(self, pos[0], pos[1], Trace.DAMAGED)
        else:
            return self.positions[pos]

    @classmethod
    def parse(cls, mainboard: Iterable[str]) -> Self:
        grid = [line.strip() for line in mainboard if line.strip()]
        rows = len(grid)
        cols = len(grid[0])
        if not all(len(line) == cols for line in grid):
            raise ValueError("The mainboard grid is not rectangular!")
        mb = cls(rows, cols)
        for row in range(rows):
            for col in range(cols):
                for trace in Trace:
                    if trace.symbol == grid[row][col]:
                        break
                else:
                    raise ValueError(
                        f"Invalid trace symbol {grid[row][col]!r} at row {row}, col {col}!"
                    )
                if trace != Trace.DAMAGED:
                    mb.set(row, col, trace)
        return mb

    @override
    def __str__(self) -> str:
        rows: list[str] = []
        for row in range(self.rows):
            rows.append("".join([self[(row, col)].trace.symbol for col in range(self.cols)]))
        return "\n".join(rows)


@example(
    """\
...#..
......
F...F.
L..7..
......
...#..
""",
    result=290521,
)
@example(
    """\
F-7
|#|
L-J
""",
    result=50104,
)
@example(
    """\
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
""",
    result=1853455,
)
@challenge(day=9)
def microseconds(lines: list[str]) -> int:
    mb = Mainboard.parse(lines)
    mb.deduce()
    return mb.print_time
