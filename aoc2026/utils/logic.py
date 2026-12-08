from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import islice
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
                raise UnionError(f"{self!r}[{v!r}] = {value!r} but {other!r}[{v!r}] = {other_value!r}")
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


class Clause[T: Hashable = Atom](ABC, Hashable):
    def __init__(self, name: str) -> None:
        self.name: str = name

    @property
    @abstractmethod
    def free_variables(self) -> Iterator[Variable]:
        raise NotImplementedError

    @property
    @abstractmethod
    def is_grounded(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def apply(self, assignment: Assignment[T]) -> Self:
        raise NotImplementedError

    @abstractmethod
    def make_compatible_with(self, fact: Fact[T], /) -> Assignment[T] | None:
        raise NotImplementedError



class Fact[T: Hashable = Atom](Sequence[T], Clause[T]):
    def __init__(self, name: str, *literals: T | Variable) -> None:
        super().__init__(name)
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
        return self.__class__(self.name, *new_literals)

    def make_compatible_with(self, fact: Fact[T], /) -> Assignment[T] | None:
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

    def __lt__(self, other: Variable) -> bool:
        return self.name < other.name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Variable) and self.name == other.name

    def __hash__(self) -> int:
        return hash(self.name)

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name!r})"


class QualifiedFact[T: Hashable = Atom](Fact[T | Variable]):
    pass


class Rule[T: Hashable = Atom](Clause[T]):
    def __init__(self, head: QualifiedFact[T], body: QualifiedFact[T], /, *body_rest: QualifiedFact[T]) -> None:
        super().__init__(head.name)
        self.head: QualifiedFact[T] = head
        self.body: tuple[QualifiedFact[T], ...] = (body, *body_rest)

    @property
    def free_variables(self) -> Iterator[Variable]:
        yield from self.head_variables | self.body_variables

    def __hash__(self) -> int:
        return hash((self.head, self.body))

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
OK = object()
_QueryGenerator = Generator["_Query[T] | Assignment[T] | _NextAssignment", "Assignment[T] | OK", None]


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
        print(f"Query: {self.fact!s} in:\n{self.kb!s}")
        yielded: set[Assignment[T]] = set()
        for assignment in self.kb.entails(self.fact):
            if assignment in yielded:
                continue
            yielded.add(assignment)
            print(f"Concrete assignment for {self.fact!s}: {assignment!s}")
            _ = yield assignment
        if self.fact.name not in self.kb.rules:
            return
        for rule in self.kb.rules[self.fact.name]:
            assignment = rule.make_compatible_with(self.fact)
            if assignment is None:
                continue
            applied = rule.apply(assignment)
            sub_assignments: list[tuple[Assignment[T], KB[T]]] = [(assignment, self.kb)]

            while True:
                while len(sub_assignments) <= len(applied.body):
                    valid = False
                    body_clause = rule.body[len(sub_assignments)-1].apply(sub_assignments[-1][0])
                    try:
                        sa: Assignment[T] = yield _Query(sub_assignments[-1][1], body_clause, self)
                    except StopIteration:
                        break
                    while True:
                        try:
                            sa |= sub_assignments[-1][0]
                            valid = True
                            break
                        except UnionError:
                            pass
                        try:
                            sa = yield _NextAssignment
                        except StopIteration:
                            break
                    if not valid:
                        break
                    new_kb = KB(sub_assignments[-1][1])
                    new_kb.add(body_clause.apply(sa))
                    sub_assignments.append((sa, new_kb))
                if len(sub_assignments) <= len(applied.body):
                    # there was no valid set of assignments
                    break

                while True:
                    try:
                        sa = yield _NextAssignment
                        sa |= sub_assignments[-1][0]
                    except StopIteration:
                        sub_assignments.pop()
                        break
                    except UnionError:
                        continue
                    if sa not in yielded:
                        print(f"Assignment for {self.fact!s}: {assignment!s}")
                        _ = yield sa
                        yielded.add(sa)


class KB[T: Hashable = Atom](Sequence[Clause[T]]):
    def __init__(self, clauses: Iterable[Clause[T]] = ()):
        self.facts: dict[str, OrderedSet[Fact[T]]] = {}
        self.rules: dict[str, OrderedSet[Rule[T]]] = {}
        for clause in clauses:
            self.add(clause)

    @property
    def num_facts(self) -> int:
        return sum(len(f) for f in self.facts.values())

    @property
    def num_rules(self) -> int:
        return sum(len(r) for r in self.rules.values())

    def __or__(self, other: KB[T]) -> KB[T]:
        result = KB(self)
        for clause in other:
            result.add(clause)
        return result

    def __getitem__(self, index) -> Clause[T]:
        num_facts = self.num_facts
        if index < num_facts:
            for facts in self.facts.values():
                if index < len(facts):
                    return next(islice(facts, index))
                index -= len(facts)
            raise IndexError(index)
        index -= num_facts
        for rules in self.rules.values():
            if index < len(rules):
                return next(islice(rules, index))
            index -= len(rules)
        raise IndexError(index)

    def __iter__(self) -> Iterator[Clause[T]]:
        for facts in self.facts.values():
            yield from facts
        for rules in self.rules.values():
            yield from rules

    def __len__(self) -> int:
        return self.num_facts + self.num_rules

    def __hash__(self) -> int:
        return hash((self.facts.values(), self.rules.values()))

    def __eq__(self, other: object) -> bool:
        return isinstance(other, KB) and self.facts == other.facts and self.rules == other.rules

    def entails(self, fact: Fact[T]) -> Iterator[Assignment[T]]:
        if fact.name not in self.facts:
            return
        yield from fact.entailed_by(*self.facts[fact.name])

    def add(self, clause: Clause[T], /) -> None:
        if isinstance(clause, Fact):
            if not clause.is_grounded:
                raise ValueError(f"Fact {clause!s} is not grounded")
            self.facts.setdefault(clause.name, OrderedSet()).add(clause)
        elif isinstance(clause, Rule):
            self.rules.setdefault(clause.head.name, OrderedSet()).add(clause)
        else:
            raise ValueError(f"Unknown fact or rule type {type(clause)}: {clause!r}")

    def query(self, fact: Fact[T]) -> Iterator[Assignment[T]]:
        @dataclass(slots=True)
        class QueryStackFrame:
            query: _QueryGenerator
            waiter: "QueryStackFrame | None" = None
            next_waiter_value: Assignment[T] | None = None

        query_stack: list[QueryStackFrame] = [QueryStackFrame(_Query(self, fact).query())]

        while query_stack:
            frame = query_stack[-1]
            if frame.next_waiter_value is not None:
                assert frame.waiter is not None
                try:
                    asmt_or_query = frame.waiter.query.send(frame.next_waiter_value)
                    frame.next_waiter_value = None
                except StopIteration:
                    frame.query.close()
                    query_stack.pop()
                    continue
                frame = frame.waiter
            else:
                try:
                    asmt_or_query = next(frame.query)
                except StopIteration:
                    waiter = frame.waiter
                    while waiter is not None:
                        try:
                            waiter.query.throw(StopIteration)
                        except StopIteration:
                            waiter = waiter.waiter
                            query_stack.pop()
                    query_stack.pop()
                    continue
            if isinstance(asmt_or_query, _Query):
                query_stack.append(QueryStackFrame(asmt_or_query.query(), frame))
            elif asmt_or_query is _NextAssignment:
                pass
            elif isinstance(asmt_or_query, Assignment):
                if frame.waiter is not None:
                    frame.next_waiter_value = asmt_or_query
                    breakpoint()
                else:
                    yield asmt_or_query
            else:
                raise TypeError(f"Unknown query result type {type(asmt_or_query)}: {asmt_or_query!r}")

    def __str__(self) -> str:
        lines: list[str] = [f"{f!s}." for facts in self.facts.values() for f in facts] + [
            f"{rule!s}." for rules in self.rules.values() for rule in rules
        ]
        return "\n".join(lines)
