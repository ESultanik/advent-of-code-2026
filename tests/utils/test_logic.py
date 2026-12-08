from aoc2026.utils.logic import KB, Fact, QualifiedFact, Rule, Variable


def test_entailment() -> None:
    x = Variable("x")
    kb = KB()
    kb.add(Fact("foo", "bar"))
    assignments = tuple(kb.entails(Fact("foo", x)))
    assert len(assignments) == 1
    assert assignments[0] == {x: "bar"}


def test_query() -> None:
    x = Variable("x")
    kb = KB()
    kb.add(Rule(Fact("foo", x), Fact("bar", x)))
    kb.add(Fact("foo", 123))
    assignments = list(kb.query(Fact("bar", 123)))
    assert len(assignments) == 1

def test_facts() -> None:
    kb = KB()
    for p1, p2 in [
            ("pam", "bob"),
            ("tom", "bob"),
            ("bob", "ann"),
            ("bob", "pat")
    ]:
        kb.add(Fact("parent", p1, p2))
    x = Variable("X")
    y = Variable("Y")
    z = Variable("Z")
    kb.add(Rule(QualifiedFact("grandparent", x, z), QualifiedFact("parent", x, y), QualifiedFact("parent", y, z)))
    print(str(kb))
    who = Variable("Who")
    for asmt in kb.query(QualifiedFact("grandparent", "tom", who)):
        print(str(asmt))
