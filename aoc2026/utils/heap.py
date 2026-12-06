from __future__ import annotations

import heapq
from collections import Counter
from collections.abc import Collection, Iterator
from typing import TYPE_CHECKING, TypeVar, override

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

    H = TypeVar("H", bound=SupportsRichComparison)
else:
    H = TypeVar("H")


class MutableHeap[H](Collection[H]):
    def __init__(self, *values):
        self._heap = list(values)
        heapq.heapify(self._heap)
        self._removed: Counter[H] = Counter()

    def __bool__(self):
        return len(self) > 0

    @override
    def __len__(self) -> int:
        return len(self._heap) - self._removed.total()

    @override
    def __iter__(self) -> Iterator[H]:
        while self:
            yield self.pop()

    def remove(self, x: H) -> bool:
        if x in self:
            self._removed[x] += 1
            return True
        return False

    def push(self, x: H, /) -> None:
        heapq.heappush(self._heap, x)  # type: ignore

    def pop(self) -> H:
        while self._heap:
            top = heapq.heappop(self._heap)
            if self._removed[top] > 0:
                self._removed[top] -= 1
            else:
                return top  # type: ignore
        raise IndexError("pop from an empty heap")

    @override
    def __contains__(self, x: object, /) -> bool:
        n = 0
        for v in self._heap:
            if v == x:
                n += 1
                if n > self._removed[v]:
                    return True
        return False
