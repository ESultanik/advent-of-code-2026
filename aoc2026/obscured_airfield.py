"""
--- Day 6: Obscured Airfield ---
Visibility from the storms is so bad that you don't even notice the towering control tower until you're almost right next to it. Although there haven't been any planes in or out recently, an entire delivery of pixie dust is still here from one of the last planes that made it in. Since it's not a very safe substance to handle, the Elves shoo you away while they transfer it to the train.

Because no planes are flying, the airfield staff are taking this opportunity to install a completely new airfield lighting system. The lighting system is a large, square grid of lights; each light is connected to the orthogonally (not diagonally) adjacent lights by wires.

There's just one problem: the lighting system is currently all tangled up, and the Elves are having trouble untangling it. Fortunately, it comes with an instruction manual (your puzzle input) which describes which lights are connected to which other lights.

For example, suppose you had the following instruction manual:

7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
Each line of text contains the ID of a light, a dash, and then a comma-separated list of other light IDs that the first light is connected to. So, the line 7-8 means "light 7 is connected to light 8", while the line 5-7,6,2 means "light 5 is connected to light 7, light 6, and light 2" (but says nothing about whether lights 7, 6, or 2 are connected with each other). Connections aren't directional; 1-2 means the same thing as 2-1.

Visually, the above example unfolds into the following shape:

4--9--2
|  |  |
1--6--5
|  |  |
3--8--7
To begin, the Elves would like to know the ID of the light which is exactly in the middle of the grid. In the above example, the ID of the light in the middle of the grid is 6.

Analyze the wire connections described in the instruction manual. What is the ID of the light which is exactly in the middle of the grid?
"""

from collections import defaultdict
from typing import Iterable

from aoc2026 import challenge, example
from aoc2026.utils.paths import shortest_path


def parse_graph(lines: list[str], include_outside_node: bool = False) -> dict[int, set[int]]:
    adj: dict[int, set[int]] = defaultdict(set)
    for line in lines:
        str_node, str_neighbors = line.strip().split("-")
        node = int(str_node)
        neighbors = [int(n) for n in str_neighbors.split(",")]
        for neighbor in neighbors:
            adj[node].add(neighbor)
            adj[neighbor].add(node)
    if include_outside_node:
        for node, neighbors in tuple(adj.items()):
            if len(neighbors) < 4:
                adj[0].add(node)
                adj[node].add(0)
    return adj


@example(
    """\
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
""",
    result=6,
)
@challenge(day=6)
def middle(lines: list[str]) -> int:
    dist, _ = shortest_path(parse_graph(lines, include_outside_node=True), 0)
    max_id: int = 0
    for node, d in dist.items():
        if d > dist[max_id]:
            max_id = node
    return max_id


"""
--- Part Two ---
Based on your analysis, the Elves start to untangle the giant grid of lights and wires. Directly connected lights are all the same distance apart, and the wires neatly form squares with lights at the corners. However, they quickly realize a new problem: they don't know the correct orientation for the grid!

Fortunately, the lighting system also comes with a method that can be used to set up the grid in exactly the correct orientation by putting the lights with IDs 1, 2, and 3 at specific coordinates:

The light with ID 1 goes at coordinates 47,30.
The light with ID 2 goes at coordinates 29,59.
The light with ID 3 goes at coordinates 56,35.
After flipping and rotating the grid appropriately to line up those lights at the necessary positions, the lighting system is correctly oriented.

In the above example, if you were to instead place the light with ID 1 at 11,20, place the light with ID 2 at 10,22, and place the light with ID 3 at 12,20, then the light with ID 7 would end up at coordinates 12,22. (This example uses much smaller coordinates for light IDs 1, 2, and 3 because it unfolds into a much smaller shape than your actual input. Your actual input should use the three coordinates in the list above.)

Once the lighting system is correctly positioned, what are the coordinates of the light with ID 2026?
"""


class Domain[T]:
    def __init__(self, infty: int, possibilities: Iterable[T] = ()):
        self.infty = infty
        self.possibilities: set[T] = set(possibilities)
        self.is_unconstrained: bool = len(self.possibilities) == 0

    @property
    def is_definite(self):
        return not self.is_unconstrained and len(self.possibilities) == 1

    def __len__(self) -> int:
        if self.is_unconstrained:
            return self.infty
        return len(self.possibilities)

    def __and__(self, other: Domain[T]) -> Domain[T]:
        if self.is_unconstrained and other.is_unconstrained:
            return self
        elif self.is_unconstrained:
            return other
        elif other.is_unconstrained:
            return self
        conjunction = self.possibilities & other.possibilities
        if not conjunction:
            raise ValueError(f"{self!r} and {other!r} are incompatible!")
        return Domain(self.infty, conjunction)

    def __or__(self, other: Domain[T]) -> Domain[T]:
        return Domain(self.infty, self.possibilities | other.possibilities)

    def remove(self, x: T):
        if self.is_unconstrained:
            raise ValueError("You cannot remove a value from an unconstrained domain.")
        self.possibilities.remove(x)

    def add(self, x: T):
        self.possibilities.add(x)
        self.is_unconstrained = False

    def __str__(self) -> str:
        if self.is_unconstrained:
            return "{∞}"
        else:
            return repr(self.possibilities)


@challenge.next_part()
def coordinates(lines: list[str]) -> str:
    adj = parse_graph(lines)
    infty = (len(adj) + 1)**2
    domains: dict[int, Domain[tuple[int, int]]] = defaultdict(lambda: Domain(infty))
    domains[1].add((47, 30))
    domains[2].add((29, 59))
    domains[3].add((56, 35))
    definite_positions: set[tuple[int, int]] = {
        next(iter(d.possibilities))
        for d in domains.values()
        if d.is_definite
    }

    target_node = 2026

    required_nodes: set[int] = {1, 2, 3}
    dist, prev = shortest_path(adj, target_node)
    for node in tuple(required_nodes):
        u = prev[node]
        while u is not None:
            required_nodes.add(u)
            u = prev[u]

    while any(domains[v].is_unconstrained for v in required_nodes):
        print(f"Num unconstrained: {sum(1 for v in required_nodes if domains[v].is_unconstrained)}")
        for v in required_nodes:
            domain = domains[v]
            if domain.is_unconstrained:
                continue
            possibilities: list[tuple[int, int]] = []
            for r, c in domain.possibilities:
                possibilities.extend([
                    (r + 1, c),
                    (r - 1, c),
                    (r, c + 1),
                    (r, c - 1)
                ])
            neighbor_domain = Domain(infty, set(possibilities) - definite_positions)
            for neighbor in adj[v]:
                if neighbor_domain.is_definite:
                    continue
                new_domain = domains[neighbor] | neighbor_domain
                if len(new_domain) == 1:
                    # the neighbor's domain has become definite!
                    definite_positions.add(next(iter(new_domain.possibilities)))
                domains[neighbor] = new_domain
    for _ in range(len(required_nodes) ** 2):
        for v in required_nodes:
            domain = domains[v]
            assert not domain.is_unconstrained
            possibilities: list[tuple[int, int]] = []
            for r, c in domain.possibilities:
                possibilities.extend([
                    (r + 1, c),
                    (r - 1, c),
                    (r, c + 1),
                    (r, c - 1)
                ])
            neighbor_domain = Domain(infty, set(possibilities) - definite_positions)
            for neighbor in adj[v]:
                if neighbor_domain.is_definite:
                    continue
                new_domain = domains[neighbor] & neighbor_domain
                if len(new_domain) == 1:
                    # the neighbor's domain has become definite!
                    definite_positions.add(next(iter(new_domain.possibilities)))
                domains[neighbor] = new_domain
                if neighbor == 2026 and len(new_domain) == 1:
                    return ",".join(map(str, next(iter(new_domain.possibilities))))
    raise ValueError("Unknown!")
