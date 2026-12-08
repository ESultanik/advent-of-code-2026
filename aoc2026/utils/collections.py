from collections import OrderedDict
from collections.abc import Hashable, Iterator, MutableSet
from collections.abc import Set as AbstractSet
from typing import override


class Doubleton[H: Hashable](AbstractSet[H]):
    __slots__ = ("v1", "v2")

    def __init__(self, v1: H, v2: H):
        self.v1: H = v1
        self.v2: H = v2

    @override
    def __contains__(self, x: object, /) -> bool:
        return self.v1 == x or self.v2 == x

    @override
    def __len__(self) -> int:
        return 2

    @override
    def __iter__(self) -> Iterator[H]:
        yield self.v1
        yield self.v2

    @override
    def __hash__(self) -> int:
        return self._hash()

    @override
    def __str__(self) -> str:
        return f"({self.v1!r}, {self.v2!r})"


class OrderedSet[H: Hashable](MutableSet[H]):  # type: ignore
    def __init__(self, *items: H):
        self._items: OrderedDict[H, H] = OrderedDict()
        for i in items:
            self._items[i] = i

    @override
    def add(self, item: H):
        self._items[item] = item

    @override
    def discard(self, item: H):
        if item in self._items:
            del self._items[item]

    @override
    def __contains__(self, x) -> bool:
        return x in self._items

    @override
    def __len__(self) -> int:
        return len(self._items)

    @override
    def __iter__(self) -> Iterator[H]:
        return iter(self._items.keys())

    @override
    def __str__(self):
        return f"{{{', '.join(str(item) for item in self)}}}"
