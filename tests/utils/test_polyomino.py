import pytest

from aoc2026.utils.polyomino import Coord, Polyomino


def test_coord_arithmetic() -> None:
    assert Coord(1, 2) + Coord(3, -4) == Coord(4, -2)
    assert Coord(1, 0).rotate_cw() == Coord(0, 1)
    assert Coord(2, 3).flip_horizontal() == Coord(-2, 3)


def test_from_pattern_normalizes_to_origin() -> None:
    shape = Polyomino.from_pattern("...\n.##\n.##", shape_id=7)
    assert shape.cells == frozenset({Coord(0, 0), Coord(1, 0), Coord(0, 1), Coord(1, 1)})
    assert shape.shape_id == 7


def test_from_pattern_custom_char() -> None:
    shape = Polyomino.from_pattern("xo\nox", coord_char="x")
    assert shape.cells == frozenset({Coord(0, 0), Coord(1, 1)})


@pytest.mark.parametrize(
    ("pattern", "count"),
    [("##\n##", 1), ("####", 2), ("###\n.#.", 4), ("#.\n#.\n##", 8)],
)
def test_all_orientations(pattern: str, count: int) -> None:
    shape = Polyomino.from_pattern(pattern)
    orientations = shape.all_orientations()
    assert len(orientations) == count
    assert shape in orientations
    assert all(o.area == shape.area for o in orientations)


def test_four_rotations_are_identity() -> None:
    shape = Polyomino.from_pattern("#.\n#.\n##", shape_id=3)
    rotated = shape.rotate_cw().rotate_cw().rotate_cw().rotate_cw()
    assert rotated == shape


def test_dimensions() -> None:
    shape = Polyomino.from_pattern("#.\n#.\n##")
    assert (shape.width, shape.height, shape.area) == (2, 3, 4)
    empty = Polyomino(cells=frozenset())
    assert (empty.width, empty.height, empty.area) == (0, 0, 0)


def test_translate_keeps_ids() -> None:
    shape = Polyomino.from_pattern("##", shape_id=2).with_instance_id(5)
    moved = shape.translate(Coord(3, 4))
    assert moved.cells == frozenset({Coord(3, 4), Coord(4, 4)})
    assert (moved.shape_id, moved.instance_id) == (2, 5)


def test_equality_and_hash() -> None:
    a = Polyomino.from_pattern("#.\n##")
    b = Polyomino.from_pattern("#.\n##")
    assert a == b
    assert hash(a) == hash(b)
    assert a != a.with_instance_id(1)
    assert len({a, b, a.with_instance_id(1)}) == 2
