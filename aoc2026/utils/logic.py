from abc import ABC
from collections.abc import Hashable, Iterable, Iterator, Mapping, Sequence
from itertools import islice
from typing import Protocol, Self

from aoc2026.utils.collections import OrderedSet

Atom = str | int | bytes | float | None | bool


class UnionError(ValueError):
    pass


class Qualifiable(Protocol):
    @property
    def free_variables(self) -> Iterator[Variable]: ...

    @property
    def is_grounded(self) -> bool:
        try:
            _ = next(iter(self.free_variables))
            return False
        except StopIteration:
            return True


class Assignment[T: Hashable = Atom](Mapping["Variable", T | "Variable"], Qualifiable):
    def __init__(
        self,
        assignment: Iterable[tuple[Variable, T | Variable]] | Mapping[Variable, T | Variable] = (),
        /,
        **kwargs: T,
    ) -> None:
        if isinstance(assignment, Mapping):
            assignment = assignment.items()
        self._assignment: dict[Variable, T | Variable] = {k: v for k, v in assignment}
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

    def __or__(self, other: Assignment[T]) -> Self:
        for v, value in self.items():
            if v not in other:
                continue
            other_value = other[v]
            if value != other_value:
                raise UnionError(
                    f"{self!r}[{v!r}] = {value!r} but {other!r}[{v!r}] = {other_value!r}"
                )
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
        lines: list[str] = [f"{v!s} = {value!s}" for v, value in self._assignment.items()]
        return ", ".join(lines)


class Predicate[T: Hashable = Atom](ABC, Hashable, Qualifiable, Sequence[T]):
    def __init__(self, *literals: T | Variable) -> None:
        self.literals: tuple[T | Variable] = tuple(literals)

    @property
    def free_variables(self) -> Iterator[Variable]:
        yielded: set[Variable] = set()
        for literal in self.literals:
            if isinstance(literal, Variable) and literal not in yielded:
                yield literal
                yielded.add(literal)

    @property
    def name(self) -> Hashable:
        return self.__class__.__name__

    def copy(self) -> Self:
        return self.__class__(*self.literals)

    def apply(self, assignment: Assignment[T]) -> Self:
        new_literals: list[T] = []
        for literal in self.literals:
            if isinstance(literal, Variable) and literal in assignment:
                new_literals.append(assignment[literal])
            else:
                new_literals.append(literal)
        ret = self.copy()
        ret.literals = tuple(new_literals)
        return ret

    def make_compatible_with(self, fact: Predicate[T], /) -> Assignment[T] | None:
        if fact.name != self.name or len(self.literals) != len(fact.literals):
            return None
        elif all(
            not isinstance(l1, Variable) and not isinstance(l2, Variable) and l1 == l2
            for l1, l2 in zip(self.literals, fact.literals)
        ):
            return Assignment()
        assignment: dict[Variable, T] = {}
        for i, literal in enumerate(self.literals):
            if isinstance(literal, Variable):
                value = fact.literals[i]
                if literal in assignment and value != assignment[literal]:
                    return None
                assignment[literal] = value
        return Assignment(assignment)

    def __eq__(self, value: object, /) -> bool:
        return isinstance(value, self.__class__) and self.literals == value.literals

    def __hash__(self) -> int:
        return hash(self.name)

    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(str, self.literals))})"

    def __getitem__(self, index: int) -> T:
        return self.literals[index]

    def __len__(self) -> int:
        return len(self.literals)


class NamedPredicate[T: Hashable = Atom, N: Hashable = str](Predicate[T]):
    def __init__(self, name: N, *literals: T | Variable) -> None:
        super().__init__(*literals)
        self._name: N = name

    def copy(self) -> Self:
        return self.__class__(self.name, *self.literals)

    @property
    def name(self) -> N:
        return self._name


class Clause[T: Hashable = Atom](Predicate[T]):
    def __init__(self, head: Predicate[T], /, *body: Predicate[T]) -> None:
        super().__init__(*head.literals)
        self.head: Predicate[T] = head
        self.body: tuple[Predicate[T], ...] = body

    def __hash__(self) -> int:
        return hash((self.head, self.body))

    @property
    def name(self) -> Hashable:
        return self.head.name

    @property
    def is_fact(self) -> bool:
        return len(self.body) == 0

    def __str__(self) -> str:
        if self.is_fact:
            return f"{self.head!s}."
        else:
            return f"{self.head!s} :- {', '.join(map(str, self.body))}."

    def apply(self, assignment: Assignment[T]) -> Self:
        return self.__class__(
            self.head.apply(assignment), *(b.apply(assignment) for b in self.body)
        )

    def make_compatible_with(self, fact: Predicate[T], /) -> Assignment[T] | None:
        return self.head.make_compatible_with(fact)

    def entailed_by(self, *facts: Predicate[T]) -> Iterator[Assignment[T]]:
        yielded: set[Assignment[T]] = set()
        for fact in facts:
            asmt = self.make_compatible_with(fact)
            if asmt is not None and asmt not in yielded:
                yield asmt
                yielded.add(asmt)


class Variable(Qualifiable):
    def __init__(self, name: str, /) -> None:
        self.name: str = name

    @property
    def free_variables(self) -> Iterator[Variable]:
        yield self

    @property
    def is_grounded(self) -> bool:
        return False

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


class KB[T: Hashable = Atom](Sequence[Predicate[T]]):
    def __init__(self, clauses: Iterable[Predicate[T]] = ()):
        self.facts: dict[Hashable, OrderedSet[Predicate[T]]] = {}
        self.rules: dict[Hashable, OrderedSet[Clause[T]]] = {}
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

    def __iter__(self) -> Iterator[Predicate[T]]:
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

    def add(self, clause: Predicate[T], /) -> None:
        if isinstance(clause, Clause) and not clause.is_fact:
            self.rules.setdefault(clause.head.name, OrderedSet()).add(clause)
        else:
            if not clause.is_grounded:
                raise ValueError(f"Fact {clause!s} is not grounded")
            self.facts.setdefault(clause.name, OrderedSet()).add(clause)

    def query(self, predicate: Predicate[T]) -> Iterator[Assignment[T]]:
        print(f"Query: {predicate!s}")
        yielded: set[Assignment[T]] = set()
        if predicate.name in self.facts:
            for fact in self.facts[predicate.name]:
                asmt = predicate.make_compatible_with(fact)
                if asmt is not None and asmt not in yielded:
                    yield asmt
                    yielded.add(asmt)
        elif predicate.name in self.rules:
            for rule in self.rules[predicate.name]:
                asmt = predicate.make_compatible_with(rule.head)
                if asmt is None:
                    continue
                assignments: list[tuple[Iterator[Assignment[T]] | None, Assignment[T], KB[T]]] = [
                    (None, asmt, self)
                ]
                while assignments:
                    query_iter, asmt, kb = assignments[-1]
                    if len(assignments) <= len(rule.body):
                        body_index = len(assignments) - 1
                        b = rule.body[body_index]
                        b = b.apply(assignments[-1][1])
                        q = kb.query(b)
                        try:
                            next_asmt = next(q)
                            next_asmt |= asmt
                        except StopIteration:
                            assignments.pop()
                            if len(assignments) == 1:
                                assignments.pop()
                            break
                        except UnionError:
                            continue
                        if len(assignments) == len(rule.body) + 1:
                            yield next_asmt
                        new_kb = KB(kb)
                        new_kb.add(b.apply(next_asmt))
                        assignments.append((q, next_asmt, new_kb))
                    else:
                        while True:
                            try:
                                next_asmt = next(query_iter)  # type: ignore
                            except StopIteration:
                                assignments.pop()
                                break
                            if next_asmt not in yielded:
                                yield next_asmt
                                yielded.add(next_asmt)

    def __str__(self) -> str:
        lines: list[str] = [str(f) for facts in self.facts.values() for f in facts] + [
            str(rule) for rules in self.rules.values() for rule in rules
        ]
        return "\n".join(lines)
