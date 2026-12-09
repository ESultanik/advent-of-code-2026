from collections.abc import Collection, Hashable, Iterator
from collections.abc import Set as AbstractSet
from typing import Self, cast, override


class Subset[T: Hashable](AbstractSet[T]):
    """A live view of the set in a DisjointSet that contains ``item``.

    The view follows later unions, so it always describes the set that currently contains
    ``item``, even after ``item`` stops being that set's root.
    """

    def __init__(self, disjoint_set: DisjointSet[T], item: T) -> None:
        self.disjoint_set: DisjointSet[T] = disjoint_set
        self.item: T = item

    @property
    def root(self) -> T:
        """The current representative of this subset."""
        return self.disjoint_set.root(self.item)

    def union(self, other: Subset[T]) -> Subset[T]:
        if self.disjoint_set is not other.disjoint_set:
            raise ValueError("Can only union subsets belonging to the same disjoint set")
        return self.disjoint_set.union(self.item, other.item)

    def add(self, item: T) -> Subset[T]:
        return self.disjoint_set.union(self.item, item)

    @override
    def __iter__(self) -> Iterator[T]:
        root = self.root
        for item in list(self.disjoint_set.parents):
            if self.disjoint_set.root(item) == root:
                yield item

    @override
    def __len__(self) -> int:
        return sum(1 for _ in self)

    @override
    def __contains__(self, item: object) -> bool:
        if item not in self.disjoint_set:
            return False
        # Membership in the disjoint set guarantees that item is a T.
        return self.disjoint_set.root(cast(T, item)) == self.root

    @override
    def __hash__(self) -> int:
        return hash(self.root)

    @override
    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Subset)
            and self.disjoint_set is other.disjoint_set
            and self.root == other.root
        )

    @override
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.root!r})"


class DisjointSet[T: Hashable](Collection[Subset[T]]):
    """A union-find structure with union by rank and path compression."""

    def __init__(self) -> None:
        self.parents: dict[T, T] = {}
        self.ranks: dict[T, int] = {}

    def copy(self) -> Self:
        ret = self.__class__()
        ret.parents = self.parents.copy()
        ret.ranks = self.ranks.copy()
        return ret

    @override
    def __len__(self) -> int:
        return sum(1 for item, parent in self.parents.items() if item == parent)

    @override
    def __contains__(self, item: object) -> bool:
        return item in self.parents

    @override
    def __iter__(self) -> Iterator[Subset[T]]:
        for item, parent in list(self.parents.items()):
            if item == parent:
                yield Subset(self, item)

    def add(self, item: T) -> Subset[T]:
        if item not in self.parents:
            self.parents[item] = item
            self.ranks[item] = 0
        return self.find(item)

    def root(self, item: T) -> T:
        """Return the representative of the set that contains item.

        Raises:
            KeyError: If item was never added.
        """
        if item not in self.parents:
            raise KeyError(f"Item {item!r} not in disjoint set")
        path: list[T] = []
        while self.parents[item] != item:
            path.append(item)
            item = self.parents[item]
        # path compression:
        for p in path:
            self.parents[p] = item
        return item

    def find(self, item: T) -> Subset[T]:
        return Subset(self, self.root(item))

    def union(self, item1: T, item2: T) -> Subset[T]:
        """Merge the sets that contain item1 and item2, adding either item if it is new."""
        a = self.add(item1).item
        b = self.add(item2).item
        if a == b:
            return Subset(self, a)
        if self.ranks[a] < self.ranks[b]:
            a, b = b, a
        self.parents[b] = a
        if self.ranks[a] == self.ranks[b]:
            self.ranks[a] += 1
        return Subset(self, a)

    __getitem__ = find
