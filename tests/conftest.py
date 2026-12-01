from collections.abc import Iterator

import pytest

import aoc2026


@pytest.fixture
def isolated_registry(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Restore the challenge registry after a test registers its own challenges."""
    saved = {day: dict(parts) for day, parts in aoc2026.CHALLENGES.items()}
    monkeypatch.setattr(aoc2026, "_last_day", aoc2026._last_day)
    monkeypatch.setattr(aoc2026, "_last_example", aoc2026._last_example)
    yield
    aoc2026.CHALLENGES.clear()
    aoc2026.CHALLENGES.update(saved)
