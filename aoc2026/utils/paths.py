from collections import defaultdict
from collections.abc import Mapping

from aoc2026.utils.heap import MutableHeap


def shortest_path[T](adj: Mapping[T, set[T]], source: T) -> tuple[dict[T, int], dict[T, T | None]]:
    if not adj:
        return {}, {}
    infty = len(adj) * 2
    dist: dict[T, int] = defaultdict(lambda: infty)
    dist[source] = 0
    prev: dict[T, T | None] = defaultdict(lambda: None)

    queue: MutableHeap[tuple[int, T]] = MutableHeap(*((dist[v], v) for v in adj))

    while queue:
        _, u = queue.pop()
        for v in adj[u]:
            alt = dist[u] + 1
            if alt < dist[v]:
                if queue.remove((dist[v], v)):
                    queue.push((alt, v))
                dist[v] = alt
                prev[v] = u

    return dist, prev
