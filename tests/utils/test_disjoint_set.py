import pytest

from aoc2026.utils.disjoint_set import DisjointSet


def test_add_creates_singletons() -> None:
    sets = DisjointSet[int]()
    subset = sets.add(1)
    sets.add(2)
    assert 1 in sets
    assert 3 not in sets
    assert len(sets) == 2
    assert set(subset) == {1}


def test_union_merges_sets() -> None:
    sets = DisjointSet[int]()
    merged = sets.union(1, 2)
    assert sets.find(1) == sets.find(2) == merged
    assert set(merged) == {1, 2}
    assert len(merged) == 2
    assert 2 in sets.find(1)
    assert len(sets) == 1


def test_union_is_transitive() -> None:
    sets = DisjointSet[int]()
    sets.union(1, 2)
    sets.union(3, 4)
    sets.union(2, 3)
    sets.add(5)
    assert sorted(sorted(subset) for subset in sets) == [[1, 2, 3, 4], [5]]


def test_subset_add_and_union() -> None:
    sets = DisjointSet[str]()
    subset = sets.add("a").add("b")
    assert set(subset) == {"a", "b"}
    assert set(subset.union(sets.add("c"))) == {"a", "b", "c"}


def test_find_missing_item_raises() -> None:
    with pytest.raises(KeyError):
        DisjointSet[int]().find(1)


def test_union_across_disjoint_sets_raises() -> None:
    with pytest.raises(ValueError, match="same disjoint set"):
        DisjointSet[int]().add(1).union(DisjointSet[int]().add(2))
