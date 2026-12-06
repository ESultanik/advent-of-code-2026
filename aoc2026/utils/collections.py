from collections.abc import Hashable, Iterator
from collections.abc import Set as AbstractSet
from typing import TypeVar, override

H = TypeVar("H", bound=Hashable)


class Doubleton[H](AbstractSet[H]):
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
