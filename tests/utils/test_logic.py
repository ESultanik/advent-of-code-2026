from aoc2026.utils.logic import KB, Fact, Rule, Variable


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
    fact = Fact("parent", "tom", "bob")
    x = Variable("X")
    y = Variable("Y")
    z = Variable("Z")
    rule = Rule(Fact("grandparent", x, z), Fact("parent", x, y), Fact("parent", y, z))
    kb = KB()
    kb.add(fact)
    kb.add(rule)
    print(str(kb))
    print(kb.query(fact))
