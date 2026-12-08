from collections.abc import Sequence
from typing import Hashable, Iterable, Iterator, Mapping, Self

from aoc2026.utils.collections import OrderedSet

Atom = str | int | bytes | float | None | bool


class Assignment[T: Hashable = Atom](Mapping["Variable", T]):
    def __init__(self, assignment: Iterable[tuple[Variable, T]] | Mapping[Variable, T] = (), /, **kwargs: T) -> None:
        if isinstance(assignment, Mapping):
            assignment = assignment.items()
        self._assignment: dict[Variable, T] = {
            k: v
            for k, v in assignment
        }
        for k, v in kwargs.items():
            variable = Variable(k)
            if variable in self._assignment:
                raise ValueError(f"Assignment variable {k!r} from kwargs already exists")
            self._assignment[variable] = v

    def __getitem__(self, key: Variable, /) -> T:
        return self._assignment[key]

    def __len__(self) -> int:
        return len(self._assignment)

    def __iter__(self) -> Iterator[Variable]:
        return iter(self._assignment)

    def __hash__(self) -> int:
        return hash(tuple(p for p in sorted(self._assignment.items())))

    def __str__(self) -> str:
        return repr(self._assignment)


class Fact[T: Hashable = Atom](Sequence[T]):
    def __init__(self, name: str, *literals: T) -> None:
        self.name = name
        self._literals: tuple[T, ...] = literals

    def __hash__(self) -> int:
        return hash((self.name, self._literals))

    @property
    def free_variables(self) -> Iterator[Variable]:
        yielded: set[Variable] = set()
        for literal in self._literals:
            if isinstance(literal, Variable) and literal not in yielded:
                yield literal
                yielded.add(literal)

    @property
    def is_grounded(self) -> bool:
        try:
            _ = next(iter(self.free_variables))
            return False
        except StopIteration:
            return True

    def apply(self, assignment: Assignment[T]) -> Self:
        new_literals: list[T] = []
        for literal in self._literals:
            if isinstance(literal, Variable) and literal in assignment:
                new_literals.append(assignment[literal])
            else:
                new_literals.append(literal)
        return self.__class__(*new_literals)

    def make_compatible_with(self, fact: Fact[T]) -> Assignment[T] | None:
        if fact.name != self.name or len(self._literals) != len(fact._literals):
            return None
        elif self.is_grounded:
            return Assignment()
        assignment: dict[Variable, T] = {}
        for i, literal in enumerate(self._literals):
            if isinstance(literal, Variable):
                value = fact._literals[i]
                if not isinstance(value, Variable):
                    if literal in assignment and value != assignment[literal]:
                        return None
                    assignment[literal] = value
        return Assignment(assignment)

    def __getitem__(self, index: int) -> T:
        return self._literals[index]

    def __len__(self) -> int:
        return len(self._literals)

    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(str, self._literals))})"


class Variable(str):
    pass


class QualifiedFact[T: Hashable = Atom](Fact[T | Variable]):
    pass


class Rule[T: Hashable = Atom]:
    def __init__(self, head: Fact[T], body: Fact[T], /, *body_rest: Fact[T]) -> None:
        self.head: Fact[T] = head
        self.body: tuple[Fact[T], ...] = (body, *body_rest)

    @property
    def head_variables(self) -> frozenset[Variable]:
        return frozenset(self.head.free_variables)

    @property
    def body_variables(self) -> frozenset[Variable]:
        return frozenset(v for b in self.body for v in b.free_variables)

    def __str__(self) -> str:
        return f"{self.head!s} :- {', '.join(map(str, self.body))}"


class KB[T: Hashable = Atom]:
    def __init__(self):
        self.facts: dict[str, OrderedSet[Fact[T]]] = {}
        self.rules: dict[str, OrderedSet[Rule[T]]] = {}

    def entails(self, fact: Fact[T]) -> Iterator[Assignment[T]]:
        free_variables = frozenset(fact.free_variables)
        if not free_variables:
            # the fact is grounded, so it needs no assignment
            yield Assignment()
            return
        elif not fact.name in self.facts:
            return
        yielded: set[Assignment[T]] = set()
        for f in self.facts[fact.name]:
            assignment = fact.make_compatible_with(f)
            if assignment is not None and assignment not in yielded:
                yield assignment
                yielded.add(assignment)

    def add(self, fact_or_rule: Fact[T] | Rule[T], /) -> None:
        if isinstance(fact_or_rule, Fact):
            self.facts.setdefault(fact_or_rule.name, OrderedSet()).add(fact_or_rule)
        elif isinstance(fact_or_rule, Rule):
            self.rules.setdefault(fact_or_rule.head.name, OrderedSet()).add(fact_or_rule)
        else:
            raise ValueError(f"Unknown fact or rule type {type(fact_or_rule)}: {fact_or_rule!r}")

    def __str__(self) -> str:
        lines: list[str] = [f"{f!s}." for facts in self.facts.values() for f in facts] + [
            f"{rule!s}." for rules in self.rules.values() for rule in rules
        ]
        return "\n".join(lines)
