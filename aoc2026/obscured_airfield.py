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
from math import isqrt
from typing import Literal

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


def walk(adj: dict[int, set[int]], start: int, initial_neighbor: int) -> tuple[int, int, int]:
    """Walk straight until reaching a boundary.

    Returns:
        curr: final vertex ID
        prev: penultimate vertex ID
        d: distance traveled
    """
    prev, curr = start, initial_neighbor
    d = 1

    while True:
        prev_neighbors = adj[prev]

        nxt = next(
            (w for w in adj[curr] if w != prev and len(prev_neighbors & adj[w]) == 1),
            None,
        )

        if nxt is None:
            return curr, prev, d

        prev, curr = curr, nxt
        d += 1


def measure(adj: dict[int, set[int]], v: int) -> tuple[int, int, int, int]:
    """Measure a and b and identify the local coordinate frame."""

    # First straight walk to a boundary.
    boundary, prev, a = walk(adj, v, min(adj[v]))

    # Turn 90 degrees and walk to a corner.
    first = min(adj[boundary] - {prev})
    corner, incoming, b = walk(adj, boundary, first)

    return corner, incoming, a, b


def orient(p: tuple[int, int], swap: bool, sx: Literal[-1, 1], sy: Literal[-1, 1]):
    x, y = p
    if swap:
        x, y = y, x
    return sx * x, sy * y


def build_coordinate_system(adj: dict[int, set[int]], k: int, first: int):
    corner_xy: dict[int, tuple[int, int]] = {}
    side_end: dict[tuple[int, int], int] = {}

    n = isqrt(len(adj))
    m = n - 1

    for xy in [(0, 0), (m, 0), (m, m), (0, m)]:
        corner_xy[k] = xy

        end, prev, _ = walk(adj, k, first)

        # Map each corner and its immediate neighbor to the corner at the other end of that side.
        side_end[k, first] = end
        side_end[end, prev] = k

        # Turn 90 degrees at the next corner.
        k = end
        first = min(adj[end] - {prev})

    def normalize(k: int, incoming: int, a: int, b: int):
        # Identify the two corners adjacent to k.
        j = side_end[k, incoming]
        h = side_end[k, min(adj[k] - {incoming})]

        ox, oy = corner_xy[k]
        jx, jy = corner_xy[j]
        hx, hy = corner_xy[h]

        # Unit vectors pointing inward from corner k.
        ux = (jx - ox) // m
        uy = (jy - oy) // m

        vx = (hx - ox) // m
        vy = (hy - oy) // m

        # Position relative to the corner.
        return ox + b * ux + a * vx, oy + b * uy + a * vy

    return normalize


@challenge.next_part()
def coordinates(lines: list[str]) -> str:
    adj = parse_graph(lines)

    target = 2026
    sources = {1: (47, 30), 2: (29, 59), 3: (56, 35)}

    target_measure = measure(adj, target)
    k0, incoming, _, _ = target_measure

    normalize = build_coordinate_system(adj, k0, incoming)

    provisional_target = normalize(*target_measure)
    provisional_reference = {v: normalize(*measure(adj, v)) for v in sources}

    r0 = next(iter(sources))

    # Enumerate all eight rotations and reflections.
    for swap in (False, True):
        for sx in (-1, 1):
            for sy in (-1, 1):
                # First reference determines translation.
                px, py = orient(provisional_reference[r0], swap, sx, sy)
                rx, ry = sources[r0]

                tx = rx - px
                ty = ry - py

                def to_actual(p):
                    x, y = orient(p, swap, sx, sy)  # noqa: B023
                    return x + tx, y + ty  # noqa: B023

                # Check the transformation against all
                # three reference vertices.
                if all(to_actual(provisional_reference[v]) == tuple(sources[v]) for v in sources):
                    return ",".join(map(str, to_actual(provisional_target)))

    raise ValueError("Inconsistent reference coordinates")
