from abc import abstractmethod
from collections import defaultdict
from collections.abc import Collection, Hashable, Sequence
from dataclasses import dataclass
from typing import Iterable, Iterator, Mapping, override, Protocol, _T_co, overload


@dataclass(frozen=True, slots=True)
class Edge[N: Hashable, E]:
    source: N
    target: N
    value: E


class GraphView[N: Hashable, E](Protocol):
    def __iter__(self) -> Iterator[N]: ...
    def edges_from(self, node: N, /) -> Iterator[tuple[N, E]]: ...


class AdjacencyGraph[N: Hashable, E](Collection[N]):
    directed: bool = True

    def __init__(self):
        self._adj: dict[N, dict[N, E]] = defaultdict(dict)

    @override
    def __len__(self) -> int:
        return len(self._adj)

    @override
    def __iter__(self) -> Iterator[N]:
        yield from self._adj

    @override
    def __contains__(self, value: object, /) -> bool:
        return value in self._adj

    def add_node(self, node: N, /) -> None:
        if node not in self._adj:
            self._adj[node] = {}

    def add_edge(self, source: N, target: N, edge: E, /) -> None:
        self.add_node(source)
        self.add_node(target)
        if target in self._adj[source]:
            raise ValueError(f"{source!r} -> {target!r} is already assigned to edge {self._adj[source][target]!r}")
        self._adj[source][target] = edge
        if not self._directed:
            self._adj[target][source] = edge

    def __getitem__(self, source: N) -> Mapping[N, E]:
        if source in self._adj:
            return self._adj[source]
        return {}

    def edges_from(self, node: N, /) -> Iterator[tuple[N, E]]:
        yield from self[node].items()

    def __str__(self) -> str:
        def format_edge(edge: E) -> str:
            if edge is None:
                return ""
            return f" {edge!r}"

        edges: list[str] = [
            f"{u!r} ->{format_edge(e)} {v!r}"
            for u in self
            for v, e in self[u].items()
        ]
        return f"{{{', '.join(edges)}}}"


class DirectedGraph[N: Hashable, E = None](AdjacencyGraph[N, E]): ...

class UndirectedGraph[N: Hashable, E = None](AdjacencyGraph[N, E]):
    directed: bool = False


class Path[N: Hashable, E](Sequence[tuple[N, N, E]]):
    def __init__(self, nodes: Iterable[tuple[N, N, E]]) -> None:
        pass

    @overload
    def __getitem__(self, index: int, /) -> tuple[N, N, E]:


    @overload
    def __getitem__(self, index: slice[int | None], /) -> Sequence[tuple[N, N, E]]:
        pass

    def __len__(self) -> int:

