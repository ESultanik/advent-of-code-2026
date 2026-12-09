from aoc2026.utils.logic import KB, Clause, NamedPredicate, Variable


def test_query() -> None:
    kb = KB()
    for p1, p2 in [("pam", "bob"), ("tom", "bob"), ("bob", "ann"), ("bob", "pat")]:
        kb.add(NamedPredicate("parent", p1, p2))
    x = Variable("X")
    y = Variable("Y")
    z = Variable("Z")
    kb.add(
        Clause(
            NamedPredicate("grandparent", x, z),
            NamedPredicate("parent", x, y),
            NamedPredicate("parent", y, z),
        )
    )
    print(str(kb))
    who = Variable("Who")
    for asmt in kb.query(NamedPredicate("grandparent", "tom", who)):
        print(str(asmt))
