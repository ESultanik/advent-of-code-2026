import sys
from collections import deque

import pytest
from hypothesis import given
from hypothesis import strategies as st

from aoc2026.utils.logic import KB, Assignment, NamedPredicate, Predicate, Rule, Variable

X = Variable("X")
Y = Variable("Y")
Z = Variable("Z")
WHO = Variable("Who")


class Parent(Predicate[str]): ...


class Grandparent(Predicate[str]): ...


class Ancestor(Predicate[str]): ...


def add_ancestor_rules(kb: KB[str]) -> None:
    kb.add(Rule(Ancestor(X, Z), Parent(X, Z)))
    kb.add(Rule(Ancestor(X, Z), Parent(X, Y), Ancestor(Y, Z)))


@pytest.fixture
def family() -> KB[str]:
    kb = KB[str]()
    for parent, child in [("pam", "bob"), ("tom", "bob"), ("bob", "ann"), ("bob", "pat")]:
        kb.add(Parent(parent, child))
    kb.add(Rule(Grandparent(X, Z), Parent(X, Y), Parent(Y, Z)))
    return kb


def test_query_binds_constants_through_rules(family: KB[str]) -> None:
    answers = set(family.query(Grandparent("tom", WHO)))
    assert answers == {Assignment(Who="ann"), Assignment(Who="pat")}


def test_query_without_answers(family: KB[str]) -> None:
    assert list(family.query(Grandparent("bob", WHO))) == []
    assert list(family.query(Parent("ann", WHO))) == []
    assert list(family.query(NamedPredicate("unknown", WHO))) == []


def test_ground_query(family: KB[str]) -> None:
    assert list(family.query(Grandparent("pam", "ann"))) == [Assignment()]
    assert list(family.query(Grandparent("pam", "bob"))) == []


def test_query_variables_named_like_rule_variables(family: KB[str]) -> None:
    answers = set(family.query(Grandparent(Z, X)))
    assert answers == {
        Assignment(Z=grandparent, X=grandchild)
        for grandparent in ("pam", "tom")
        for grandchild in ("ann", "pat")
    }


def test_recursive_rule(family: KB[str]) -> None:
    add_ancestor_rules(family)
    answers = {answer[WHO] for answer in family.query(Ancestor("pam", WHO))}
    assert answers == {"bob", "ann", "pat"}


def test_facts_and_rules_for_one_predicate(family: KB[str]) -> None:
    family.add(Grandparent("eve", "ann"))
    answers = {answer[WHO] for answer in family.query(Grandparent(WHO, "ann"))}
    assert answers == {"eve", "pam", "tom"}


def test_repeated_variables() -> None:
    a = Variable("A")
    kb = KB[int]([NamedPredicate("same", 1, 1), NamedPredicate("same", 1, 2)])
    assert list(kb.query(NamedPredicate("same", a, a))) == [Assignment(A=1)]

    kb.add(NamedPredicate("node", 3))
    kb.add(Rule(NamedPredicate[int]("loop", X, X), NamedPredicate[int]("node", X)))
    assert list(kb.query(NamedPredicate("loop", 3, a))) == [Assignment(A=3)]
    assert list(kb.query(NamedPredicate("loop", a, a))) == [Assignment(A=3)]
    assert list(kb.query(NamedPredicate("loop", 3, 4))) == []


def test_answers_are_distinct(family: KB[str]) -> None:
    family.add(Parent("pam", "joe"))
    family.add(Parent("joe", "ann"))
    answers = [answer[WHO] for answer in family.query(Grandparent("pam", WHO))]
    assert sorted(answers) == ["ann", "pat"]


def test_recursion_deeper_than_python_stack() -> None:
    depth = 5000
    assert depth > sys.getrecursionlimit()
    kb = KB[str](Parent(f"n{i}", f"n{i + 1}") for i in range(depth))
    add_ancestor_rules(kb)
    assert list(kb.query(Ancestor("n0", f"n{depth}"))) == [Assignment()]
    answers = [answer[WHO] for answer in kb.query(Ancestor("n0", WHO))]
    assert answers == [f"n{i}" for i in range(1, depth + 1)]


def test_query_is_lazy() -> None:
    edge = NamedPredicate[str]
    path = NamedPredicate[str]
    kb = KB[str]([edge("edge", "a", "b"), edge("edge", "b", "a")])
    kb.add(Rule(path("path", X, Y), edge("edge", X, Y)))
    kb.add(Rule(path("path", X, Y), edge("edge", X, Z), path("path", Z, Y)))
    assert next(kb.query(path("path", "a", WHO))) == Assignment(Who="b")


def test_nullary_predicates() -> None:
    kb = KB[str]([NamedPredicate("rain")])
    kb.add(Rule(NamedPredicate[str]("wet"), NamedPredicate[str]("rain")))
    assert list(kb.query(NamedPredicate("rain"))) == [Assignment()]
    assert list(kb.query(NamedPredicate("wet"))) == [Assignment()]
    assert list(kb.query(NamedPredicate("snow"))) == []


def test_predicates_are_identified_by_name_and_arity(family: KB[str]) -> None:
    assert list(family.query(Parent(WHO))) == []
    assert list(family.query(NamedPredicate("Parent", "pam", WHO))) == [Assignment(Who="bob")]


def test_non_ground_fact_is_rejected() -> None:
    with pytest.raises(ValueError, match="not ground"):
        KB[str]().add(Parent(X, "bob"))


def test_unsafe_rule_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsafe: head variables Y must"):
        Rule(Parent(X, Y), Parent(X, X))


def test_predicate_equality() -> None:
    assert NamedPredicate("a", 1) == NamedPredicate("a", 1)
    assert hash(NamedPredicate("a", 1)) == hash(NamedPredicate("a", 1))
    assert NamedPredicate("a", 1) != NamedPredicate("b", 1)
    assert NamedPredicate("a", 1) != NamedPredicate("a", 2)
    assert Parent("pam", X)[1] == X
    assert Parent("pam", X, "bob")[1:] == (X, "bob")
    assert Parent("pam", X, X).variables == (X,)


def test_rule_equality() -> None:
    rule = Rule(Grandparent(X, Z), Parent(X, Y), Parent(Y, Z))
    assert rule == Rule(Grandparent(X, Z), Parent(X, Y), Parent(Y, Z))
    assert hash(rule) == hash(Rule(Grandparent(X, Z), Parent(X, Y), Parent(Y, Z)))
    assert rule != Rule(Grandparent(X, Z), Parent(X, Z))


def test_kb_contents(family: KB[str]) -> None:
    family.add(Parent("pam", "bob"))
    assert (len(family), family.num_facts, family.num_rules) == (5, 4, 1)
    assert str(family) == (
        "Parent(pam, bob).\nParent(tom, bob).\nParent(bob, ann).\nParent(bob, pat).\n"
        "Grandparent(X, Z) :- Parent(X, Y), Parent(Y, Z)."
    )
    merged = family | KB[str]([Parent("bob", "pat"), Parent("ann", "sue")])
    assert len(merged) == 6
    assert merged != family
    assert merged == KB[str](merged)


def test_assignment() -> None:
    assert str(Assignment()) == "true"
    assert str(Assignment(Who="ann", X="bob")) == "Who = ann, X = bob"
    assert Assignment({WHO: "ann"}) == Assignment(Who="ann")
    with pytest.raises(ValueError, match="assigned twice"):
        Assignment({WHO: "ann"}, Who="bob")


def reachable(edges: set[tuple[int, int]], start: int) -> set[int]:
    seen: set[int] = set()
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for source, target in edges:
            if source == node and target not in seen:
                seen.add(target)
                queue.append(target)
    return seen


@given(
    st.sets(st.tuples(st.integers(0, 9), st.integers(0, 9)).filter(lambda e: e[0] < e[1])),
    st.integers(0, 9),
)
def test_ancestor_matches_breadth_first_search(edges: set[tuple[int, int]], start: int) -> None:
    parent = NamedPredicate[int]
    ancestor = NamedPredicate[int]
    kb = KB[int](parent("parent", source, target) for source, target in edges)
    kb.add(Rule(ancestor("ancestor", X, Z), parent("parent", X, Z)))
    kb.add(Rule(ancestor("ancestor", X, Z), parent("parent", X, Y), ancestor("ancestor", Y, Z)))
    answers = [answer[WHO] for answer in kb.query(ancestor("ancestor", start, WHO))]
    assert len(answers) == len(set(answers))
    assert set(answers) == reachable(edges, start)
