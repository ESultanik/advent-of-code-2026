"""Prolog-style logic programming over atomic terms.

Terms are constants or variables; there are no compound terms, so programs are Datalog. Queries
are answered top-down by SLD resolution, lazily and in depth-first order::

    class Parent(Predicate[str]): ...
    class Grandparent(Predicate[str]): ...

    x, y, z, who = Variable("X"), Variable("Y"), Variable("Z"), Variable("Who")
    kb = KB[str]([Parent("tom", "bob"), Parent("bob", "ann")])
    kb.add(Rule(Grandparent(x, z), Parent(x, y), Parent(y, z)))
    for answer in kb.query(Grandparent("tom", who)):
        print(answer[who])  # ann

As in Prolog, recursion that revisits a goal, such as a path rule over a cyclic graph, never
terminates.
"""

from collections.abc import Hashable, Iterable, Iterator, Mapping, Sequence
from copy import copy
from dataclasses import dataclass
from itertools import chain, count
from typing import Self, overload, override

from aoc2026.utils.collections import OrderedSet

Atom = str | int | bytes | float | None | bool


@dataclass(frozen=True, slots=True)
class Variable:
    """A logic variable.

    Attributes:
        name: The variable's name.
        scope: 0 for variables that users write. The solver renames the variables of each rule
            use into a fresh scope, so they never collide with the query's or another use's.
    """

    name: str
    scope: int = 0

    @override
    def __str__(self) -> str:
        if self.scope == 0:
            return self.name
        return f"{self.name}#{self.scope}"


type Term[T] = T | Variable
type PredicateKey = tuple[Hashable, int]


class Predicate[T: Hashable = Atom](Sequence[Term[T]]):
    """A predicate applied to terms, such as ``parent("pam", X)``.

    Subclass it to name the predicate after the class, or use `NamedPredicate`. Predicates with
    the same name and arity are the same predicate, whatever their class.
    """

    __slots__ = ("_args",)

    def __init__(self, *args: Term[T]) -> None:
        self._args: tuple[Term[T], ...] = args

    @property
    def name(self) -> Hashable:
        return type(self).__name__

    @property
    def args(self) -> tuple[Term[T], ...]:
        return self._args

    @property
    def key(self) -> PredicateKey:
        """The (name, arity) pair that identifies the predicate."""
        return self.name, len(self._args)

    @property
    def variables(self) -> tuple[Variable, ...]:
        """The distinct variables among the arguments, in order of first appearance."""
        return tuple(dict.fromkeys(arg for arg in self._args if isinstance(arg, Variable)))

    @property
    def is_ground(self) -> bool:
        return not any(isinstance(arg, Variable) for arg in self._args)

    def with_args(self, args: Iterable[Term[T]]) -> Self:
        """Returns a copy of this predicate applied to other arguments."""
        new = copy(self)
        new._args = tuple(args)
        return new

    @overload
    def __getitem__(self, index: int) -> Term[T]: ...

    @overload
    def __getitem__(self, index: slice) -> tuple[Term[T], ...]: ...

    @override
    def __getitem__(self, index: int | slice) -> Term[T] | tuple[Term[T], ...]:
        return self._args[index]

    @override
    def __len__(self) -> int:
        return len(self._args)

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Predicate) and self.key == other.key and self.args == other.args

    @override
    def __hash__(self) -> int:
        return hash((self.name, self._args))

    @override
    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(str, self._args))})"

    @override
    def __repr__(self) -> str:
        return f"{type(self).__name__}({', '.join(map(repr, self._args))})"


class NamedPredicate[T: Hashable = Atom, N: Hashable = str](Predicate[T]):
    """A predicate whose name is given at runtime, such as ``NamedPredicate("parent", X, Y)``."""

    __slots__ = ("_name",)

    def __init__(self, name: N, /, *args: Term[T]) -> None:
        super().__init__(*args)
        self._name: N = name

    @property
    @override
    def name(self) -> N:
        return self._name

    @override
    def __repr__(self) -> str:
        args = "".join(f", {arg!r}" for arg in self.args)
        return f"{type(self).__name__}({self._name!r}{args})"


def _rename[T: Hashable](predicate: Predicate[T], scope: int) -> Predicate[T]:
    return predicate.with_args(
        Variable(arg.name, scope) if isinstance(arg, Variable) else arg for arg in predicate.args
    )


class Rule[T: Hashable = Atom]:
    """A rule ``head :- body``: the head holds for every solution of all the body's goals.

    A rule needs at least one body goal; add facts to a `KB` as plain predicates. Every variable
    in the head must appear in the body, so that every answer binds every query variable.

    Raises:
        ValueError: If a head variable does not appear in the body.
    """

    __slots__ = ("_body", "_head")

    def __init__(self, head: Predicate[T], first: Predicate[T], /, *rest: Predicate[T]) -> None:
        self._head: Predicate[T] = head
        self._body: tuple[Predicate[T], ...] = (first, *rest)
        body_variables = {variable for goal in self._body for variable in goal.variables}
        unbound = [variable for variable in head.variables if variable not in body_variables]
        if unbound:
            raise ValueError(
                f"Rule {self} is unsafe: head variables {', '.join(map(str, unbound))} must also "
                "appear in the body"
            )

    @property
    def head(self) -> Predicate[T]:
        return self._head

    @property
    def body(self) -> tuple[Predicate[T], ...]:
        return self._body

    def renamed(self, scope: int) -> Self:
        """Returns a copy of this rule with every variable moved into the given scope."""
        renamed = copy(self)
        renamed._head = _rename(self._head, scope)
        renamed._body = tuple(_rename(goal, scope) for goal in self._body)
        return renamed

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Rule) and self.head == other.head and self.body == other.body

    @override
    def __hash__(self) -> int:
        return hash((self._head, self._body))

    @override
    def __str__(self) -> str:
        return f"{self._head} :- {', '.join(map(str, self._body))}."

    @override
    def __repr__(self) -> str:
        return f"{type(self).__name__}({', '.join(map(repr, (self._head, *self._body)))})"


class Assignment[T: Hashable = Atom](Mapping[Variable, T]):
    """An answer to a query: the value of each of the query's variables.

    Build one like a dict, from a mapping or pairs; keyword arguments name variables, so
    ``Assignment(Who="ann")`` is ``Assignment({Variable("Who"): "ann"})``.

    Raises:
        ValueError: If a keyword names a variable that the positional argument also assigns.
    """

    __slots__ = ("_values",)

    def __init__(
        self,
        values: Mapping[Variable, T] | Iterable[tuple[Variable, T]] = (),
        /,
        **kwargs: T,
    ) -> None:
        self._values: dict[Variable, T] = dict(values)
        for name, value in kwargs.items():
            variable = Variable(name)
            if variable in self._values:
                raise ValueError(f"Variable {name!r} is assigned twice")
            self._values[variable] = value

    @override
    def __getitem__(self, key: Variable, /) -> T:
        return self._values[key]

    @override
    def __len__(self) -> int:
        return len(self._values)

    @override
    def __iter__(self) -> Iterator[Variable]:
        return iter(self._values)

    @override
    def __hash__(self) -> int:
        return hash(frozenset(self._values.items()))

    @override
    def __str__(self) -> str:
        if not self._values:
            return "true"
        return ", ".join(f"{variable} = {value}" for variable, value in self._values.items())

    @override
    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._values!r})"


class _Bindings[T: Hashable]:
    """The solver's variable bindings, with a trail that records them so they can be undone."""

    __slots__ = ("_trail", "_values")

    def __init__(self) -> None:
        self._values: dict[Variable, Term[T]] = {}
        self._trail: list[Variable] = []

    def walk(self, term: Term[T]) -> Term[T]:
        while isinstance(term, Variable) and term in self._values:
            term = self._values[term]
        return term

    def unify(self, goal: Predicate[T], head: Predicate[T]) -> bool:
        """Binds variables so that the goal equals the head, or returns False if they can't be.

        A variable in the head is bound in preference to one in the goal: the head's variables
        are newer, and binding newer to older keeps chains of variables short.
        """
        if goal.key != head.key:
            return False
        for left, right in zip(goal.args, head.args, strict=True):
            left = self.walk(left)
            right = self.walk(right)
            if left == right:
                continue
            if isinstance(right, Variable):
                self._bind(right, left)
            elif isinstance(left, Variable):
                self._bind(left, right)
            else:
                return False
        return True

    def _bind(self, variable: Variable, term: Term[T]) -> None:
        self._values[variable] = term
        self._trail.append(variable)

    def mark(self) -> int:
        return len(self._trail)

    def undo(self, mark: int) -> None:
        """Removes every binding made since `mark` returned the given value."""
        while len(self._trail) > mark:
            del self._values[self._trail.pop()]

    def ground(self, variable: Variable) -> T:
        value = self.walk(variable)
        if isinstance(value, Variable):
            # TRY004 suppressed: facts are ground and rules are safe, so an unbound variable here
            # is a solver bug, not a caller passing the wrong type.
            raise RuntimeError(f"Variable {variable} is unbound in a solution")  # noqa: TRY004
        return value


@dataclass(frozen=True, slots=True)
class _ChoicePoint[T: Hashable]:
    goals: tuple[Predicate[T], ...]
    candidates: Iterator[Predicate[T] | Rule[T]]
    mark: int


class KB[T: Hashable = Atom]:
    """A knowledge base of ground facts and rules that answers queries.

    For each goal, the solver tries matching facts first, in the order they were added, and then
    rules, in the order they were added. Facts indexed by their first argument are found in
    constant time when a goal's first argument is bound.
    """

    def __init__(self, items: Iterable[Predicate[T] | Rule[T]] = ()) -> None:
        self._facts: dict[PredicateKey, OrderedSet[Predicate[T]]] = {}
        self._facts_by_first: dict[tuple[PredicateKey, Term[T]], list[Predicate[T]]] = {}
        self._rules: dict[PredicateKey, OrderedSet[Rule[T]]] = {}
        for item in items:
            self.add(item)

    @property
    def num_facts(self) -> int:
        return sum(len(facts) for facts in self._facts.values())

    @property
    def num_rules(self) -> int:
        return sum(len(rules) for rules in self._rules.values())

    def add(self, item: Predicate[T] | Rule[T], /) -> None:
        """Adds a fact or a rule. Adding one that the KB already holds does nothing.

        Raises:
            ValueError: If a fact contains a variable.
        """
        if isinstance(item, Rule):
            self._rules.setdefault(item.head.key, OrderedSet()).add(item)
            return
        if not item.is_ground:
            raise ValueError(f"Fact {item} is not ground: facts may not contain variables")
        facts = self._facts.setdefault(item.key, OrderedSet())
        if item in facts:
            return
        facts.add(item)
        if item.args:
            self._facts_by_first.setdefault((item.key, item.args[0]), []).append(item)

    def query(self, goal: Predicate[T], /) -> Iterator[Assignment[T]]:
        """Lazily yields each distinct answer to a goal.

        Args:
            goal: The predicate to prove. The KB must not change while answers are consumed.

        Yields:
            The value of each of the goal's variables in one solution. A ground goal that holds
            yields one empty `Assignment`, which is falsy, so test it with
            ``next(kb.query(goal), None) is not None``.
        """
        variables = goal.variables
        seen: set[Assignment[T]] = set()
        for bindings in self._solve(goal):
            answer = Assignment({variable: bindings.ground(variable) for variable in variables})
            if answer not in seen:
                seen.add(answer)
                yield answer

    def _solve(self, goal: Predicate[T]) -> Iterator[_Bindings[T]]:
        """Yields the bindings of each solution; they change once the generator resumes."""
        bindings = _Bindings[T]()
        scopes = count(1)
        stack = [self._choice_point((goal,), bindings)]
        while stack:
            choice = stack[-1]
            bindings.undo(choice.mark)
            candidate = next(choice.candidates, None)
            if candidate is None:
                stack.pop()
                continue
            body = _resolve(choice.goals[0], candidate, bindings, next(scopes))
            if body is None:
                continue
            goals = body + choice.goals[1:]
            if goals:
                stack.append(self._choice_point(goals, bindings))
            else:
                yield bindings

    def _choice_point(
        self, goals: tuple[Predicate[T], ...], bindings: _Bindings[T]
    ) -> _ChoicePoint[T]:
        return _ChoicePoint(goals, self._candidates(goals[0], bindings), bindings.mark())

    def _candidates(
        self, goal: Predicate[T], bindings: _Bindings[T]
    ) -> Iterator[Predicate[T] | Rule[T]]:
        facts: Iterable[Predicate[T]] = self._facts.get(goal.key, ())
        if goal.args:
            first = bindings.walk(goal.args[0])
            if not isinstance(first, Variable):
                facts = self._facts_by_first.get((goal.key, first), ())
        return chain(facts, self._rules.get(goal.key, ()))

    def __iter__(self) -> Iterator[Predicate[T] | Rule[T]]:
        for facts in self._facts.values():
            yield from facts
        for rules in self._rules.values():
            yield from rules

    def __len__(self) -> int:
        return self.num_facts + self.num_rules

    def __or__(self, other: KB[T]) -> KB[T]:
        return KB(chain(self, other))

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, KB) and self._facts == other._facts and self._rules == other._rules

    @override
    def __str__(self) -> str:
        return "\n".join(f"{item}." if isinstance(item, Predicate) else str(item) for item in self)


def _resolve[T: Hashable](
    goal: Predicate[T], candidate: Predicate[T] | Rule[T], bindings: _Bindings[T], scope: int
) -> tuple[Predicate[T], ...] | None:
    """Unifies a goal with a fact or a rule's head, and returns the goals left to prove."""
    if isinstance(candidate, Rule):
        rule = candidate.renamed(scope)
        return rule.body if bindings.unify(goal, rule.head) else None
    return () if bindings.unify(goal, candidate) else None
