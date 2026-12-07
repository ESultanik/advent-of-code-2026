"""
--- Day 7: Lava Flows ---
The Elves bring the train to a stop at the base of a large volcano. An entire barrel of quantum uncertainty has been buried here under the ash and volcanic rock for security reasons.

For additional security reasons (and definitely not just because the Elf responsible for bringing the shovel forgot to bring the shovel), the Elves didn't bring the shovel.

Fortunately, there is an emergency backup shovel nearby, which can be found by following the very convenient emergency backup shovel location instructions (your puzzle input) that one of the Elves keeps taped to the inside of his hat at all times.

The location instructions describe a set of 2D locations, each named by a unique sequence of capital letters. The locations are described in the following ways:

X is at 123,456 means that location X is at coordinates 123,456.
Y is -2,+8 from X means that location Y's coordinates can be found by starting at location X and then going -2,+8 from there. (So, if X were at 123,456, then Y would be at 121,464.)
Z is between X and Y means that location Z is exactly halfway between locations X and Y. (So, if X were at 123,456 and Y were at 121,464, then Z would be at 122,460.)
For example:

A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
You can find the SHOVEL by following the instructions as necessary:

SHOVEL is between F and C. F is at 9960,13817, but C is unknown.
C is -91,+60 from D, but the location of D is unknown.
D is between E (at 10379,13888) and B (unknown).
B is +17,-161 from A (which is at 10606,13707). So, B must be at 10623,13546.
Now that B and E are known, D must be exactly halfway between them at 10501,13717.
That means C must be at 10410,13777 (-91,+60 from D).
Since SHOVEL is exactly halfway between F (9960,13817) and C, SHOVEL must be at 10185,13797.
So, in this example, the SHOVEL is at 10185,13797.

As he hands you the document from the inside of his hat, the Elf warns you to be careful; there are a lot of extra unrelated instructions in there for non-shovel things. What are the coordinates of the SHOVEL?
"""

import re
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, ClassVar, Self, override

from aoc2026 import challenge, example


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int

    @override
    def __str__(self) -> str:
        return f"{self.x},{self.y}"


@dataclass(frozen=True, slots=True)
class Offset:
    """A displacement between two locations.

    The coordinates are fractions because the offset between two group roots can be a
    half-integer partway through solving, even though every location is an integer point.
    """

    x: Fraction
    y: Fraction

    @classmethod
    def of(cls, point: Point) -> Self:
        return cls(Fraction(point.x), Fraction(point.y))

    def __add__(self, other: Offset) -> Offset:
        return Offset(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Offset) -> Offset:
        return Offset(self.x - other.x, self.y - other.y)

    def halved(self) -> Offset:
        return Offset(self.x / 2, self.y / 2)

    def to_point(self) -> Point:
        if self.x.denominator != 1 or self.y.denominator != 1:
            raise ValueError(f"{self} is not an integer location")
        return Point(int(self.x), int(self.y))

    @override
    def __str__(self) -> str:
        return f"{self.x},{self.y}"


ZERO = Offset(Fraction(0), Fraction(0))


@dataclass(frozen=True, slots=True)
class Variable:
    name: str

    @override
    def __str__(self) -> str:
        return self.name


ORIGIN = Variable("@origin")  # "@" cannot appear in a parsed name, so this never clashes


class Location(ABC):
    LOCATION_TYPES: ClassVar[list[type[Location]]] = []
    LOCATION_PATTERN = re.compile(r"\s*(?P<var>[a-zA-Z]+)\s+[iI][sS]\s+(?P<expr>.+?)\s*$")

    @override
    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        Location.LOCATION_TYPES.append(cls)

    @classmethod
    def parse(cls, text: str) -> tuple[Variable, Location]:
        m = cls.LOCATION_PATTERN.match(text)
        if m:
            for location_type in cls.LOCATION_TYPES:
                location = location_type.parse_location(m.group("expr"))
                if location is not None:
                    return Variable(m.group("var")), location
        raise ValueError(f"Invalid location specification: {text!r}")

    @classmethod
    @abstractmethod
    def parse_location(cls, text: str) -> Self | None:
        raise NotImplementedError


@dataclass(frozen=True)
class At(Location):
    point: Point

    AT_PATTERN = re.compile(r"^\s*[aA][tT]\s+(?P<x>\d+)\s*,\s*(?P<y>\d+)\s*$")

    @classmethod
    @override
    def parse_location(cls, text: str) -> Self | None:
        m = cls.AT_PATTERN.match(text)
        if not m:
            return None
        return cls(Point(int(m.group("x")), int(m.group("y"))))

    @override
    def __str__(self) -> str:
        return f"at {self.point}"


@dataclass(frozen=True)
class From(Location):
    delta: Offset
    from_var: Variable

    FROM_PATTERN = re.compile(
        r"^\s*(?P<x>[+-]\d+)\s*,\s*(?P<y>[+-]\d+)\s+(?i:from)\s+(?P<var>[a-zA-Z]+)\s*$"
    )

    @classmethod
    @override
    def parse_location(cls, text: str) -> Self | None:
        m = cls.FROM_PATTERN.match(text)
        if not m:
            return None
        delta = Offset(Fraction(int(m.group("x"))), Fraction(int(m.group("y"))))
        return cls(delta, Variable(m.group("var")))

    @override
    def __str__(self) -> str:
        return f"{self.delta} from {self.from_var}"


@dataclass(frozen=True)
class Between(Location):
    v1: Variable
    v2: Variable

    BETWEEN_PATTERN = re.compile(
        r"^\s*(?i:between)\s+(?P<v1>[a-zA-Z]+)\s+(?i:and)\s+(?P<v2>[a-zA-Z]+)\s*$"
    )

    @classmethod
    @override
    def parse_location(cls, text: str) -> Self | None:
        m = cls.BETWEEN_PATTERN.match(text)
        if not m:
            return None
        return cls(Variable(m.group("v1")), Variable(m.group("v2")))

    @override
    def __str__(self) -> str:
        return f"between {self.v1} and {self.v2}"


class OffsetUnionFind:
    def __init__(self) -> None:
        # A variable missing from _parent is the root of its own group.
        self._parent: dict[Variable, Variable] = {}
        self._offset: dict[Variable, Offset] = {}

    def find(self, variable: Variable) -> tuple[Variable, Offset]:
        path: list[Variable] = []
        root = variable
        while root in self._parent:
            path.append(root)
            root = self._parent[root]
        offset = ZERO
        for node in reversed(path):
            offset = offset + self._offset[node]
            self._parent[node] = root
            self._offset[node] = offset
        return root, offset

    def union(self, a: Variable, b: Variable, delta: Offset) -> bool:
        root_a, offset_a = self.find(a)
        root_b, offset_b = self.find(b)
        root_delta = offset_b + delta - offset_a
        if root_a == root_b:
            if root_delta != ZERO:
                raise ValueError(f"{a} - {b} would be both {delta} and {offset_a - offset_b}")
            return False
        self._parent[root_a] = root_b
        self._offset[root_a] = root_delta
        return True


@dataclass
class _MidpointIndex:
    """Midpoint facts seen during one pass, each stored as ``2*mid = a + b + k`` over roots."""

    by_ends: dict[frozenset[Variable], tuple[Variable, Offset]] = field(default_factory=dict)
    by_mid_and_end: dict[tuple[Variable, Variable], tuple[Variable, Offset]] = field(
        default_factory=dict
    )


class PositionSolver:
    def __init__(self, instructions: Iterable[tuple[Variable, Location]]) -> None:
        self._groups: OffsetUnionFind = OffsetUnionFind()
        self._midpoints: list[tuple[Variable, Variable, Variable]] = []
        for variable, location in instructions:
            try:
                self._add(variable, location)
            except ValueError as error:
                raise ValueError(
                    f"`{variable} is {location}` contradicts an earlier instruction: {error}"
                ) from error
        while self._apply_midpoint_rules():
            pass

    def position(self, variable: Variable) -> Point:
        root, offset = self._groups.find(variable)
        origin_root, origin_offset = self._groups.find(ORIGIN)
        if root != origin_root:
            raise ValueError(f"{variable} is not determined by the instructions")
        return (offset - origin_offset).to_point()

    def _add(self, variable: Variable, location: Location) -> None:
        match location:
            case At(point=point):
                self._groups.union(variable, ORIGIN, Offset.of(point))
            case From(delta=delta, from_var=from_var):
                self._groups.union(variable, from_var, delta)
            case Between(v1=v1, v2=v2):
                self._midpoints.append((variable, v1, v2))
            case _:
                raise TypeError(f"Unsupported location {location!r}")

    def _apply_midpoint_rules(self) -> bool:
        index = _MidpointIndex()
        joined = False
        for mid, a, b in self._midpoints:
            joined |= self._apply_to_midpoint(mid, a, b, index)
        return joined

    def _apply_to_midpoint(
        self, mid: Variable, a: Variable, b: Variable, index: _MidpointIndex
    ) -> bool:
        (mid, mid_offset), (a, a_offset), (b, b_offset) = map(self._groups.find, (mid, a, b))
        k = a_offset + b_offset - mid_offset - mid_offset
        if a == b:
            return self._groups.union(mid, a, k.halved())
        if mid == a:
            return self._groups.union(mid, b, k)
        if mid == b:
            return self._groups.union(mid, a, k)
        joined = self._congruence(mid, frozenset((a, b)), k, index)
        return self._cancellation(mid, a, b, k, index) or joined

    def _congruence(
        self, mid: Variable, ends: frozenset[Variable], k: Offset, index: _MidpointIndex
    ) -> bool:
        if ends not in index.by_ends:
            index.by_ends[ends] = (mid, k)
            return False
        other_mid, other_k = index.by_ends[ends]
        return self._groups.union(mid, other_mid, (k - other_k).halved())

    def _cancellation(
        self, mid: Variable, a: Variable, b: Variable, k: Offset, index: _MidpointIndex
    ) -> bool:
        joined = False
        for shared, other in ((a, b), (b, a)):
            key = (mid, shared)
            if key not in index.by_mid_and_end:
                index.by_mid_and_end[key] = (other, k)
                continue
            other_before, k_before = index.by_mid_and_end[key]
            joined |= self._groups.union(other, other_before, k_before - k)
        return joined


def solve(lines: list[str]) -> PositionSolver:
    return PositionSolver(Location.parse(line.strip()) for line in lines if line.strip())


@example(
    """\
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
""",
    result="10185,13797",
)
@challenge(day=7)
def shovel_coordinates(lines: list[str]) -> str:
    return str(solve(lines).position(Variable("SHOVEL")))


@challenge.next_part()
def x_coordinate(lines: list[str]) -> str:
    return str(solve(lines).position(Variable("X")))
