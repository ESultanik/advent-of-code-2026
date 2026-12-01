from typing import Any

import pytest

from aoc2026 import CHALLENGES, Challenge

ALL_CHALLENGES = [
    part for _, parts in sorted(CHALLENGES.items()) for _, part in sorted(parts.items())
]


@pytest.mark.parametrize(
    "challenge", ALL_CHALLENGES, ids=[f"day{c.day}-part{c.part}" for c in ALL_CHALLENGES]
)
def test_examples(challenge: Challenge[Any]) -> None:
    challenge.validate_examples()
