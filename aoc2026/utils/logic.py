from collections.abc import Sequence
from typing import Generator, Hashable, Iterable, Iterator, Mapping, Self

from aoc2026.utils.collections import OrderedSet

Atom = str | int | bytes | float | None | bool


class UnionError(ValueError):
    pass


class Assignment[T: Hashable = Atom](Mapping["Variable", T | "Variable"]):
    def __init__(self, assignment: Iterable[tuple[Variable, T | Variable]] | Mapping[Variable, T | Variable] = (), /, **kwargs: T) -> None:
        if isinstance(assignment, Mapping):
            assignment = assignment.items()
        self._assignment: dict[Variable, T | Variable] = {
            k: v
            for k, v in assignment
        }
        for k, v in kwargs.items():
            variable = Variable(k)
            if variable in self._assignment:
                raise ValueError(f"Assignment variable {k!r} from kwargs already exists")
            self._assignment[variable] = v

    @property
    def free_variables(self) -> Iterator[Variable]:
        for v, value in self._assignment.items():
            if isinstance(value, Variable):
                yield v

    @property
    def is_grounded(self) -> bool:
        try:
            _ = next(iter(self.free_variables))
            return False
        except StopIteration:
            return True

    def __or__(self, other: Assignment[T]) -> Self:
        for v, value in self.items():
            if v not in other:
                continue
            other_value = other[v]
            if value != other_value:
                raise ValueError(f"{self!r}[{v!r}] = {value!r} but {other!r}[{v!r}] = {other_value!r}")
        return self.__class__((self._assignment | other._assignment).items())

    def __getitem__(self, key: Variable, /) -> T | Variable:
        return self._assignment[key]

    def __len__(self) -> int:
        return len(self._assignment)

    def __iter__(self) -> Iterator[Variable]:
        return iter(self._assignment)

    def __hash__(self) -> int:
        return hash(tuple(p for p in sorted(self.items())))

    def __str__(self) -> str:
        if len(self._assignment) == 0:
            return "true"
        lines: list[str] = [
            f"{v!s} = {value!s}"
            for v, value in self._assignment.items()
        ]
        return ", ".join(lines)


class Fact[T: Hashable = Atom](Sequence[T]):
    def __init__(self, name: str, *literals: T | Variable) -> None:
        self.name = name
        self._literals: tuple[T | Variable, ...] = literals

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
                if literal in assignment and value != assignment[literal]:
                    return None
                assignment[literal] = value
        return Assignment(assignment)

    def entailed_by(self, *facts: Fact[T]) -> Iterator[Assignment[T]]:
        yielded: set[Assignment[T]] = set()
        for fact in facts:
            asmt = self.make_compatible_with(fact)
            if asmt is not None and asmt not in yielded:
                yield asmt
                yielded.add(asmt)

    def __getitem__(self, index: int) -> T:
        return self._literals[index]

    def __len__(self) -> int:
        return len(self._literals)

    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(str, self._literals))})"


class Variable:
    def __init__(self, name: str, /) -> None:
        self.name: str = name

    def __hash__(self) -> int:
        return hash(self.name)

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name!r})"


class QualifiedFact[T: Hashable = Atom](Fact[T | Variable]):
    pass


class Rule[T: Hashable = Atom]:
    def __init__(self, head: QualifiedFact[T], body: QualifiedFact[T], /, *body_rest: QualifiedFact[T]) -> None:
        self.head: QualifiedFact[T] = head
        self.body: tuple[QualifiedFact[T], ...] = (body, *body_rest)

    @property
    def head_variables(self) -> frozenset[Variable]:
        return frozenset(self.head.free_variables)

    @property
    def body_variables(self) -> frozenset[Variable]:
        return frozenset(v for b in self.body for v in b.free_variables)

    @property
    def is_grounded(self) -> bool:
        return len(self.head_variables) == 0 and len(self.body_variables) == 0

    def make_compatible_with(self, fact: Fact[T], /) -> Assignment[T] | None:
        return self.head.make_compatible_with(fact)

    def apply(self, assignment: Assignment[T]) -> Self:
        head = self.head.apply(assignment)
        bodies: list[QualifiedFact[T]] = [
            body.apply(assignment) for body in self.body
        ]
        return self.__class__(head, bodies[0], *bodies[1:])

    def __str__(self) -> str:
        return f"{self.head!s} :- {', '.join(map(str, self.body))}"


_NextAssignment = object()
_QueryGenerator = Generator["_Query[T] | Assignment[T] | _NextAssignment", "Assignment[T]" | StopIteration, None]


class _Query[T]:
    def __init__(self, kb: "KB", fact: Fact[T], parent: _Query[T] | None = None) -> None:
        self.kb: KB = kb
        self.fact: Fact = fact
        self.parent: _Query | None = parent

    def __hash__(self) -> int:
        return hash((self.fact, self.kb))

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Query) and self.fact == other.fact and self.kb == other.kb

    def query(self) -> _QueryGenerator:
        yielded: set[Assignment[T]] = set()
        for assignment in self.kb.entails(self.fact):
            if assignment in yielded:
                continue
            yielded.add(assignment)
            yield assignment
        if self.fact.name not in self.kb.rules:
            return
        for rule in self.kb.rules[self.fact.name]:
            assignment = rule.make_compatible_with(self.fact)
            if assignment is None:
                continue
            applied = rule.apply(assignment)
            sa_iter = yield _Query(self.kb, applied.body[0], self)
            sub_assignments: list[tuple[Assignment[T] | None, Iterator[Assignment[T]]]] = [(None, sa_iter)]
            while sub_assignments:
                if sub_assignments[-1][0] is None:
                    try:
                        sa: Assignment[T] = next(sub_assignments[-1][1])
                    except StopIteration:
                        sub_assignments.pop()
                        continue
                    sub_assignments[-1] = (sa, sub_assignments[-1][1])
                    if len(sub_assignments) == 1:
                        prev_assignment: Assignment[T] = assignment
                    else:
                        prev_assignment = sub_assignments[-2][0]  # type: ignore
                    try:
                        sa |= prev_assignment
                        sub_assignments[-1] = (sa, sub_assignments[-1][1])
                    except UnionError:
                        # the two assignments are incompatible!
                        sub_assignments[-1] = (None, sub_assignments[-1][1])
                        continue
                else:
                    sa = sub_assignments[-1][0]  # type: ignore

                if len(sub_assignments) < len(applied.body):
                    sa_iter = yield _Query(self.kb, applied.body[len(sub_assignments)].apply(sa), self)
                    sub_assignments.append((None, sa_iter))
                elif sa not in yielded:
                    yield sa
                    yielded.add(sa)


class KB[T: Hashable = Atom]:
    def __init__(self):
        self.facts: dict[str, OrderedSet[Fact[T]]] = {}
        self.rules: dict[str, OrderedSet[Rule[T]]] = {}

    def __hash__(self) -> int:
        return hash((self.facts.values(), self.rules.values()))

    def __eq__(self, other: object) -> bool:
        return isinstance(other, KB) and self.facts == other.facts and self.rules == other.rules

    def entails(self, fact: Fact[T]) -> Iterator[Assignment[T]]:
        if fact.name not in self.facts:
            return
        yield from fact.entailed_by(*self.facts[fact.name])

    def add(self, fact_or_rule: Fact[T] | Rule[T], /) -> None:
        if isinstance(fact_or_rule, Fact):
            if not fact_or_rule.is_grounded:
                raise ValueError(f"Fact {fact_or_rule!s} is not grounded")
            self.facts.setdefault(fact_or_rule.name, OrderedSet()).add(fact_or_rule)
        elif isinstance(fact_or_rule, Rule):
            self.rules.setdefault(fact_or_rule.head.name, OrderedSet()).add(fact_or_rule)
        else:
            raise ValueError(f"Unknown fact or rule type {type(fact_or_rule)}: {fact_or_rule!r}")

    def query(self, fact: Fact[T]) -> Iterator[Assignment[T]]:
        q = _Query(self, fact)
        query_stack: list[tuple[Generator[_Query[T] | Assignment[T] | _NextAssignment, Assignment[T] | StopIteration, None] | None, Generator[_Query[T] | Assignment[T] | _NextAssignment, Assignment[T] | StopIteration, None]]] = [
            (None, q.query())
        ]

        while query_stack:
            try:
                asmt_or_query = next(query_stack[-1][1])
            except StopIteration:
                waiter = query_stack[-1][0]
                if waiter is not None:
                    waiter.send(StopIteration())
                query_stack.pop()
                continue
            if isinstance(asmt_or_query, _Query):
                query_stack.append((query_stack[-1][1], asmt_or_query.query()))
            elif asmt_or_query is _NextAssignment:
                pass
            elif isinstance(asmt_or_query, Assignment):
                waiter = query_stack[-1][0]
                if waiter is not None:
                    waiter.send(asmt_or_query)
                else:
                    yield asmt_or_query
            else:
                raise TypeError(f"Unknown query result type {type(asmt_or_query)}: {asmt_or_query!r}")

    def __str__(self) -> str:
        lines: list[str] = [f"{f!s}." for facts in self.facts.values() for f in facts] + [
            f"{rule!s}." for rules in self.rules.values() for rule in rules
        ]
        return "\n".join(lines)
