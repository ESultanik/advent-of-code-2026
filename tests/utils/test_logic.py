from aoc2026.utils.logic import KB, Fact, Rule, Variable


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
