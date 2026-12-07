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
from collections.abc import Hashable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from itertools import product
from typing import Self, Any

from aoc2026 import challenge, example

LocationName = str


@dataclass(frozen=True, eq=True, unsafe_hash=True, slots=True)
class Point:
    x: int
    y: int

    def __len__(self) -> int:
        return 2

    def __iter__(self) -> Iterator[int]:
        yield self.x
        yield self.y

    def __str__(self) -> str:
        return f"{self.x},{self.y}"


class Variable:
    def __init__(self, name: str, /):
        self.name: str = name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Variable) and self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"Variable({self.name!r})"


class Expression[T](ABC, Hashable):
    @property
    @abstractmethod
    def direct_dependencies(self) -> frozenset[Variable]:
        raise NotImplementedError

    @abstractmethod
    def evaluate_assignment(self, assignments: Mapping[Variable, T], /) -> T:
        raise NotImplementedError

    def evaluate(self, **kwargs: T) -> T:
        deps = self.direct_dependencies
        for v in deps:
            if str(v) not in kwargs:
                raise ValueError(f"Missing assignment for dependency {v!s}")
        for arg in kwargs:
            if Variable(arg) not in deps:
                raise ValueError(
                    f"Unexpected argument {arg!r}; direct dependencies are: {', '.join(map(str, deps))}"
                )
        return self.evaluate_assignment({Variable(k): v for k, v in kwargs.items()})

    def is_equivalent_to(self, other: Expression[T], /) -> bool:
        return self == other

    @property
    def is_concrete(self) -> bool:
        return not self.direct_dependencies

    def __and__(self, other: Expression[T]) -> "AndExpression[T]":
        if isinstance(self, AndExpression) and isinstance(other, AndExpression):
            return AndExpression(*(self.operands + other.operands))
        elif isinstance(self, AndExpression):
            return AndExpression(other, *self.operands)
        elif isinstance(other, AndExpression):
            return AndExpression(self, *other.operands)
        return AndExpression(self, other)


class AndExpression[T](Expression[T]):
    def __init__(self, *operands: Expression[T]):
        self.operands: tuple[Expression[T], ...] = operands

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, AndExpression) and frozenset(self.operands) == frozenset(other.operands)

    def __hash__(self) -> int:
        return hash(frozenset(self.operands))

    def is_equivalent_to(self, other: Expression[T], /) -> bool:
        if isinstance(other, AndExpression):
            return any(e1.is_equivalent_to(e2) or e2.is_equivalent_to(e1) for e1, e2 in product(self.operands, other.operands))
        else:
            return any(other.is_equivalent_to(e) or e.is_equivalent_to(other) for e in self.operands)

    @property
    def is_concrete(self) -> bool:
        return any(operand.is_concrete for operand in self.operands)

    @property
    def direct_dependencies(self) -> frozenset[Variable]:
        result = set()
        for operand in self.operands:
            result |= operand.direct_dependencies
        return frozenset(result)

    def evaluate_assignment(self, assignments: Mapping[Variable, T], /) -> T:
        for operand in self.operands:
            if operand.is_concrete:
                return operand.evaluate_assignment(assignments)
        raise ValueError

    def __str__(self) -> str:
        return " and ".join(f"({op!s})" for op in self.operands)


class Location(Expression[Point], ABC):
    LOCATION_TYPES: set[type[Location]]
    LOCATION_PATTERN = re.compile(r"\s*(?P<var>[a-zA-Z]+)\s+[iI][sS]\s+(?P<expr>.+?)\s*$")

    def __init_subclass__(cls) -> None:
        if not hasattr(Location, "LOCATION_TYPES"):
            Location.LOCATION_TYPES = set()
        Location.LOCATION_TYPES.add(cls)

    @classmethod
    def parse(cls, text: str) -> tuple[Variable, Self]:
        m = cls.LOCATION_PATTERN.match(text)
        if m:
            variable = m.group("var")
            for bt in cls.LOCATION_TYPES:
                if not issubclass(bt, cls):
                    continue
                loc = bt.parse_location(m.group("expr"))
                if loc is not None:
                    return Variable(variable), loc
        raise ValueError(f"Invalid location specification: {text!r}")

    @classmethod
    @abstractmethod
    def parse_location(cls, text: str) -> Self | None:
        raise NotImplementedError


class At(Location):
    AT_PATTERN = re.compile(r"^\s*[aA][tT]\s+(?P<x>\d+)\s*,\s*(?P<y>\d+)\s*$")

    def __init__(self, point: Point):
        self.point: Point = point

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, At) and self.point == other.point

    def __hash__(self) -> int:
        return hash(self.point)

    @property
    def direct_dependencies(self) -> frozenset[Variable]:
        return frozenset()

    def evaluate_assignment(self, assignments: Mapping[Variable, Point], /) -> Point:
        return self.point

    @classmethod
    def parse_location(cls, text: str) -> Self | None:
        m = cls.AT_PATTERN.match(text)
        if not m:
            return None
        return cls(Point(int(m.group("x")), int(m.group("y"))))

    def __str__(self) -> str:
        return f"at {self.point!s}"


class From(Location):
    FROM_PATTERN = re.compile(
        r"^\s*(?P<x>[+-]\d+)\s*,\s*(?P<y>[+-]\d+)\s+(?i:from)\s+(?P<var>[a-zA-Z]+)\s*$"
    )

    def __init__(self, x_delta: int, y_delta: int, from_var: Variable):
        self.x_delta: int = x_delta
        self.y_delta: int = y_delta
        self.from_var: Variable = from_var

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, From) and self.from_var == other.from_var and self.x_delta == other.x_delta and self.y_delta == other.y_delta

    def __hash__(self) -> int:
        return hash((self.x_delta, self.y_delta, self.from_var))

    @property
    def direct_dependencies(self) -> frozenset[Variable]:
        return frozenset({self.from_var})

    def evaluate_assignment(self, assignments: Mapping[Variable, Point], /) -> Point:
        fx, fy = assignments[self.from_var]
        return Point(fx + self.x_delta, fy + self.y_delta)

    @classmethod
    def parse_location(cls, text: str) -> Self | None:
        m = cls.FROM_PATTERN.match(text)
        if not m:
            return None
        return cls(int(m.group("x")), int(m.group("y")), Variable(m.group("var")))

    def __str__(self) -> str:
        return f"{self.x_delta},{self.y_delta} from {self.from_var!s}"


class Between(Location):
    BETWEEN_PATTERN = re.compile(
        r"^\s*(?i:between)\s+(?P<v1>[a-zA-Z]+)\s+(?i:and)\s+(?P<v2>[a-zA-Z]+)\s*$"
    )

    def __init__(self, v1: Variable, v2: Variable):
        self.v1: Variable = v1
        self.v2: Variable = v2

    def __eq__(self, other: Any) -> bool:
        return isinstance(other, Between) and {self.v1, self.v2} == {other.v1, other.v2}

    def __hash__(self) -> int:
        return hash((self.v1, self.v2))

    @classmethod
    def parse_location(cls, text: str) -> Self | None:
        m = cls.BETWEEN_PATTERN.match(text)
        if not m:
            return None
        return cls(Variable(m.group("v1")), Variable(m.group("v2")))

    @property
    def direct_dependencies(self) -> frozenset[Variable]:
        return frozenset({self.v1, self.v2})

    def evaluate_assignment(self, assignments: Mapping[Variable, Point], /) -> Point:
        v1pos = assignments[self.v1]
        v2pos = assignments[self.v2]
        xdelta = v2pos.x - v1pos.x
        ydelta = v2pos.y - v1pos.y
        if ydelta % 2 != 0 or xdelta % 2 != 0:
            raise ValueError(
                f"There is no integer midpoint between {self.v1!s}={v1pos!s} and {self.v2!s}={v2pos!s}"
            )
        return Point(v1pos.x + xdelta // 2, v1pos.y + ydelta // 2)

    def __str__(self) -> str:
        return f"between {self.v1!s} and {self.v2!s}"


class KnowledgeBase[T]:
    def __init__(self, knowledge: Iterable[tuple[Variable, Expression[T]]] = ()):
        self._kb: dict[Variable, Expression[T]] = {}
        for v, e in knowledge:
            self.add(v, e)

    def __getitem__(self, item: Variable | str) -> Expression[T]:
        if not isinstance(item, Variable):
            item = Variable(item)
        return self._kb[item]

    def add(self, item: Variable | str, value: Expression[T]):
        if not isinstance(item, Variable):
            item = Variable(item)
        if item in self:
            self[item] = self[item] & value
        else:
            self[item] = value

    def __setitem__(self, key: Variable | str, value: Expression[T]) -> None:
        if not isinstance(key, Variable):
            key = Variable(key)
        self._kb[key] = value

    def __contains__(self, item: Variable | str) -> bool:
        if not isinstance(item, Variable):
            item = Variable(item)
        return item in self._kb

    def items(self) -> Iterator[tuple[Variable, Expression[T]]]:
        yield from self._kb.items()

    def equivalents(self, var_or_exp: Variable | Expression[T]) -> frozenset[Variable]:
        result = set()
        if isinstance(var_or_exp, Variable):
            if var_or_exp not in self:
                return frozenset(result)
            expr = self[var_or_exp]
            variable: Variable | None = var_or_exp
        else:
            expr = var_or_exp
            variable = None
        for v, e in self.items():
            if variable == v:
                continue
            if e.is_equivalent_to(expr) or expr.is_equivalent_to(e):
                result.add(v)
        return frozenset(result)

    def dependencies(self, variable: Variable, ignore_missing: bool = False, include_equivalents: bool = True) -> frozenset[Variable]:
        results: set[Variable] = set()
        to_expand: set[Variable] = {variable}
        while to_expand:
            var = next(iter(to_expand))
            to_expand.remove(var)
            if include_equivalents:
                equiv = self.equivalents(var) - results
                to_expand |= equiv
                results |= equiv
            if var not in self:
                if ignore_missing:
                    continue
                raise ValueError(
                    f"{variable!s} either directly or indirectly depends on {var!s}, "
                    f"which is not in the knowledge base!"
                )
            new_deps = self[var].direct_dependencies - results
            to_expand |= new_deps
            results |= new_deps
        return frozenset(results)

    def knowledge_related_to(self, variable: Variable | str) -> Self:
        if not isinstance(variable, Variable):
            variable = Variable(variable)
        result = self.__class__()
        if variable in self:
            result[variable] = self[variable]
            for v in self.dependencies(variable, ignore_missing=True):
                if v in self:
                    result[v] = self[v]
        return result

    def simplify(self, variable: Variable | str) -> T:
        if not isinstance(variable, Variable):
            variable = Variable(variable)
        if variable not in self:
            raise KeyError(f"{variable!s} is not in the knowledge base!")
        relevant_knowledge = self.knowledge_related_to(variable)
        concrete: dict[Variable, T] = {
            v: e.evaluate() for v, e in relevant_knowledge.items() if e.is_concrete
        }
        if not concrete:
            raise ValueError(
                f"Cannot simplify {variable!s} because there are no concrete values in its dependencies: "
                f"{relevant_knowledge!s}"
            )
        to_simplify: list[Variable] = [variable]
        simplifying: set[Variable] = {variable}
        while to_simplify and variable not in concrete:
            next_to_simplify: Variable = to_simplify.pop()
            deps = self[next_to_simplify].direct_dependencies
            all_concrete: bool = True
            for dep in deps:
                if dep not in concrete and dep not in simplifying:
                    if all_concrete:
                        # this is the first dependency to be non-concrete, so add back the variable
                        to_simplify.append(next_to_simplify)
                    all_concrete = False
                    to_simplify.append(dep)
                    simplifying.add(dep)
            if all_concrete:
                # next_to_simplify can be made concrete!
                concrete[next_to_simplify] = self[next_to_simplify].evaluate_assignment(
                    {dep: concrete[dep] for dep in deps}
                )
        if variable not in concrete:
            raise RuntimeError(f"Could not simplify {variable!s}!")
        return concrete[variable]

    def __str__(self):
        knowledge: list[str] = []
        for k, v in self.items():
            knowledge.append(f"    {k!s}: {v!s},")
        return f"KnowledgeBase {{\n{'\n'.join(knowledge)}}}\n"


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
    kb = KnowledgeBase(Location.parse(line.strip()) for line in lines)
    return str(kb.simplify(Variable("SHOVEL")))


@challenge.next_part()
def x_coordinate(lines: list[str]) -> str:
    kb = KnowledgeBase(Location.parse(line.strip()) for line in lines)
    return str(kb.simplify(Variable("X")))
