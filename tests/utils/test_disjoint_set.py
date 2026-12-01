import pytest
from hypothesis import given
from hypothesis import strategies as st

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


def test_union_through_stale_subset_keeps_earlier_merges() -> None:
    sets = DisjointSet[int]()
    one, two, three, four = (sets.add(i) for i in range(1, 5))
    three.union(four)
    one.union(two)
    two.union(three)  # 2 is no longer the root of its set
    assert sorted(sorted(subset) for subset in sets) == [[1, 2, 3, 4]]
    assert sets.find(1) == sets.find(4)


ITEMS = range(8)


@given(st.lists(st.tuples(st.sampled_from(ITEMS), st.sampled_from(ITEMS)), max_size=20))
def test_stale_subsets_match_partition_model(pairs: list[tuple[int, int]]) -> None:
    sets = DisjointSet[int]()
    handles = {item: sets.add(item) for item in ITEMS}
    model = {item: frozenset({item}) for item in ITEMS}
    for a, b in pairs:
        handles[a].union(handles[b])
        merged = model[a] | model[b]
        for item in merged:
            model[item] = merged

    assert {frozenset(subset) for subset in sets} == set(model.values())
    for item, handle in handles.items():
        assert set(handle) == model[item]
        assert len(handle) == len(model[item])
        assert handle == sets.find(item)
        assert hash(handle) == hash(sets.find(item))
        assert all((other in handle) == (other in model[item]) for other in ITEMS)
