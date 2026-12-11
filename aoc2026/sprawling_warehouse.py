"""
--- Day 11: Sprawling Warehouse ---
The Elves bring the train to a stop at a massive storage facility that seems to go on forever. Due to its proximity to the North Pole complex, a vast array of useful things have been staged here. Today, the Elves just need to grab the official North Pole hard copy of pi.

You all make your way inside and find the on-duty warehouse manager. He explains that the bad weather recently caused a nearby tree to fall and take out the power lines for the facility. Although they managed to repair the power lines, the brief power outage had given one of the Elves an opportunity to take a walk, during which she found a particularly cool rock. When she brought the rock back, another Elf got a little too excited about it, startling yet another Elf across the warehouse, who spilled his coffee on the only computer old enough to run the warehouse logistics software that tracks where items are located.

They do have a backup copy of the warehouse logistics software (your puzzle input), but no computer to run it on. Fortunately, he does remember that the official North Pole hard copy of pi is item number 2026. You should be able to feed that item number into the software to get the location of pi.

The logistics software runs on a computer that has only a single register called the accumulator, or acc for short. The software is written in a simple but unusual assembly language which only has two instructions:

acc = acc + X takes the current value of the accumulator, adds X to it, and stores the result back into the accumulator.
acc = X - acc takes the value X, subtracts the value of the accumulator from it, and stores the result into the accumulator.
So, if the accumulator contains 11, the instruction acc = acc + -3 would change the accumulator to 8. After that, the instruction acc = 93 - acc would change the accumulator to 85.

Optionally, any instruction can be modified by a single conditional expression which appears after the instruction. This condition can be in one of two forms:

... if acc < Y means the instruction is only run if the accumulator's value is less than Y.
... if acc > Y means the instruction is only run if the accumulator's value is greater than Y.
So, if the accumulator starts with the value 90, running the instruction acc = acc + 10 if acc < 100 would change the accumulator to 100. If the same instruction were run a second time, it would do nothing, leaving 100 in the accumulator.

For example, suppose you had the following logistics software:

acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359
To run the program, initialize the accumulator to the item number of the item you would like to locate, 2026. Then, execute each instruction from top to bottom. Afterward, the accumulator will contain the ID of the location where that item is stored.

In the above example, running the logistics software on item number 2026 produces a location ID of 3545.

What location ID does the logistics software report for item number 2026?
"""

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from enum import Enum
from itertools import pairwise
from re import Match
from typing import override

from aoc2026 import challenge, example, regex


class Register:
    def __init__(self, name: str) -> None:
        self._name = name

    @override
    def __str__(self) -> str:
        return self._name


Accumulator = Register("acc")
Literal = int
Argument = Literal | Register
Span = tuple[Literal, Literal]
WeightedSpan = tuple[Literal, Literal, int]


def nonempty(span: Span) -> Span | None:
    lo, hi = span
    if lo > hi:
        return None
    return span


class Operator(Enum):
    ADD = "+"
    SUB = "-"

    def apply(self, lhs: Literal, rhs: Literal) -> Literal:
        match self:
            case Operator.ADD:
                return lhs + rhs
            case Operator.SUB:
                return lhs - rhs

    @staticmethod
    def parse(text: str) -> Operator:
        for op in Operator:
            if op.value == text:
                return op
        raise ValueError(f"Invalid op: {text}")


class Comparator(Enum):
    LT = "<"
    GT = ">"

    def apply(self, lhs: Literal, rhs: Literal) -> bool:
        match self:
            case Comparator.LT:
                return lhs < rhs
            case Comparator.GT:
                return lhs > rhs

    @staticmethod
    def parse(text: str) -> Comparator:
        for cmp in Comparator:
            if cmp.value == text:
                return cmp
        raise ValueError(f"Invalid comparator: {text}")


class Conditional:
    def __init__(self, lhs: Argument, cmp: Comparator, rhs: Argument) -> None:
        self.lhs = lhs
        self.cmp = cmp
        self.rhs = rhs

    def apply(self, accumulator: Literal) -> bool:
        if isinstance(self.lhs, Register):
            lhs = accumulator
        else:
            lhs = self.lhs
        if isinstance(self.rhs, Register):
            rhs = accumulator
        else:
            rhs = self.rhs
        return self.cmp.apply(lhs, rhs)

    def partition(self, lo: Literal, hi: Literal) -> tuple[Span | None, Span | None]:
        """Splits the inclusive range `[lo, hi]` by this condition.

        Returns:
            The subrange where the condition holds, then the subrange where it fails. Either one
            is `None` if it is empty.
        """
        assert isinstance(self.lhs, Register), f"Expected `acc` on the left of `{self!s}`"
        assert not isinstance(self.rhs, Register), f"Expected a literal on the right of `{self!s}`"
        match self.cmp:
            case Comparator.LT:
                holds, fails = (lo, min(hi, self.rhs - 1)), (max(lo, self.rhs), hi)
            case Comparator.GT:
                holds, fails = (max(lo, self.rhs + 1), hi), (lo, min(hi, self.rhs))
        return nonempty(holds), nonempty(fails)

    @override
    def __str__(self) -> str:
        return f"if {self.lhs!s} {self.cmp.value} {self.rhs!s}"


class Instruction:
    def __init__(
        self, lhs: Argument, op: Operator, rhs: Argument, conditional: Conditional | None = None
    ) -> None:
        self.lhs = lhs
        self.op = op
        self.rhs = rhs
        self.conditional = conditional

    def apply(self, accumulator: Literal) -> Literal:
        if self.conditional is not None and not self.conditional.apply(accumulator):
            return accumulator
        return self.transform(accumulator)

    def transform(self, accumulator: Literal) -> Literal:
        """Returns the result of this instruction's arithmetic, ignoring its conditional."""
        if isinstance(self.lhs, Register):
            lhs = accumulator
        else:
            lhs = self.lhs
        if isinstance(self.rhs, Register):
            rhs = accumulator
        else:
            rhs = self.rhs
        return self.op.apply(lhs, rhs)

    @property
    def constant(self) -> Literal:
        """The literal operand of this instruction's arithmetic."""
        if isinstance(self.lhs, Register):
            assert not isinstance(self.rhs, Register), f"Expected one literal operand in `{self!s}`"
            return self.rhs
        assert isinstance(self.rhs, Register), f"Expected one `acc` operand in `{self!s}`"
        return self.lhs

    def image(self, lo: Literal, hi: Literal) -> Iterator[Span]:
        """Yields the ranges that this instruction maps the inclusive range `[lo, hi]` onto.

        Each value in `[lo, hi]` is in exactly one yielded range, and each yielded range has a
        unique preimage in `[lo, hi]`. The yielded ranges can overlap.
        """
        if self.conditional is None:
            applies: Span | None = (lo, hi)
            skipped: Span | None = None
        else:
            applies, skipped = self.conditional.partition(lo, hi)
        if skipped is not None:
            yield skipped
        if applies is not None:
            start, end = self.transform(applies[0]), self.transform(applies[1])
            yield min(start, end), max(start, end)

    def reverse(self, result: Literal) -> frozenset[Literal]:
        """Returns the input that could have produced the given output."""
        if isinstance(self.lhs, Register):
            assert not isinstance(self.rhs, Register)
            factor = [1, -1][self.op == Operator.ADD]
            inpt = result + factor * self.rhs
        else:
            assert isinstance(self.rhs, Register)
            factor = [-1, 1][self.op == Operator.ADD]
            inpt = factor * (result - self.lhs)
        results: list[Literal] = []
        if self.conditional is None or self.conditional.apply(inpt):
            results.append(inpt)
        if self.conditional is not None and not self.conditional.apply(result):
            # the only possible input would have failed the conditional
            results.append(result)
        return frozenset(results)

    @override
    def __str__(self) -> str:
        ret = f"{self.lhs!s} {self.op.value} {self.rhs!s}"
        if self.conditional is not None:
            ret = f"{ret} {self.conditional!s}"
        return ret


def parse_instructions(matches: Iterable[Match[str] | None]) -> Iterator[Instruction]:
    for match in matches:
        if match is None:
            continue
        if match["ifoper"]:
            conditional: Conditional | None = Conditional(
                Accumulator, Comparator.parse(match["ifoper"]), int(match["ifval"])
            )
        else:
            conditional = None
        if match["lhs"] == "acc":
            lhs: Argument = Accumulator
        else:
            lhs = int(match["lhs"])
        if match["rhs"] == "acc":
            rhs: Argument = Accumulator
        else:
            rhs = int(match["rhs"])
        yield Instruction(lhs, Operator.parse(match["op"]), rhs, conditional)


def simulate(acc: Literal, instructions: Iterable[Instruction]) -> Literal:
    for instruction in instructions:
        acc = instruction.apply(acc)
    return acc


def merge(weighted: Iterable[tuple[Span, int]]) -> list[WeightedSpan]:
    """Sums possibly overlapping weighted ranges into disjoint ones.

    Args:
        weighted: Inclusive ranges, each with a weight that applies to every value in it.

    Returns:
        Sorted, disjoint `(lo, hi, weight)` ranges with nonzero weights. Each value in `[lo, hi]`
        has `weight` equal to the sum of the weights of the input ranges that contain it.
    """
    deltas: Counter[Literal] = Counter()
    for (lo, hi), weight in weighted:
        deltas[lo] += weight
        deltas[hi + 1] -= weight
    merged: list[WeightedSpan] = []
    weight = 0
    for start, stop in pairwise(sorted(deltas)):
        weight += deltas[start]
        if weight == 0:
            continue
        if merged and merged[-1][1] == start - 1 and merged[-1][2] == weight:
            merged[-1] = (merged[-1][0], stop - 1, weight)
        else:
            merged.append((start, stop - 1, weight))
    return merged


def count_preimages(instructions: Sequence[Instruction], target: Literal) -> int:
    """Counts the inputs for which `instructions` produce `target`.

    This function tracks `c_k(v)`: the number of inputs that produce `v` after the first `k`
    instructions. Each instruction moves whole ranges of values, so `c_k` is constant over a small
    number of ranges.

    Each instruction changes `|acc|` by at most the absolute value of its constant. Inputs outside
    `[-bound, bound]` therefore cannot produce `target`, so `c_0` is 1 on that range only, which
    keeps every range finite.
    """
    bound = abs(target) + sum(abs(instruction.constant) for instruction in instructions)
    counts: list[WeightedSpan] = [(-bound, bound, 1)]
    for instruction in instructions:
        counts = merge(
            (span, count) for lo, hi, count in counts for span in instruction.image(lo, hi)
        )
    return sum(count for lo, hi, count in counts if lo <= target <= hi)


@example(
    """\
acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359
""",
    result=3545,
)
@challenge(day=11)
@regex(
    r"^.*acc\s*=\s*(?P<lhs>acc|-?\d+)\s*(?P<op>[+-])\s*(?P<rhs>acc|-?\d+)(\s+if\s+acc\s*(?P<ifoper>[<>])\s*(?P<ifval>-?\d+))?$"
)
def location_id(matches: list[Match[str] | None]) -> int:
    return simulate(2026, parse_instructions(matches))


"""
--- Part Two ---
You and the other Elves head over to the location you identified. However, instead of finding the official North Pole hard copy of pi, you only find a book titled "Warehouse Logistics Software Operation Manual".

According to the manual, someone misremembered what the logistics software actually does. Rather than taking an item number and returning its location ID, the logistics software actually takes a location ID and returns the item number of the item stored there.

Location IDs are integers, but are otherwise unconstrained; they can even be negative! The Elves need the complete hard copy of pi and can't afford to miss any pieces, so you need to figure out every location ID which produces the item number of the hard copy, 2026.

In the above example, there are exactly 40 location IDs which produce item number 2026:

412, 415, 416, 421, 422, 423, 424, 429, 430, 433, 438, 441, 442, 447,
448, 449, 450, 455, 456, 459, 460, 463, 464, 469, 470, 471, 472, 477,
478, 481, 486, 489, 490, 495, 496, 497, 498, 503, 504, 507
How many location IDs produce item number 2026?
"""


@challenge.next_part(result=40)
@regex(
    r"^.*acc\s*=\s*(?P<lhs>acc|-?\d+)\s*(?P<op>[+-])\s*(?P<rhs>acc|-?\d+)(\s+if\s+acc\s*(?P<ifoper>[<>])\s*(?P<ifval>-?\d+))?$"
)
def count_location_ids(matches: list[Match[str] | None]) -> int:
    return count_preimages(tuple(parse_instructions(matches)), 2026)


def count_location_ids_by_tree_search(matches: list[Match[str] | None]) -> int:
    """Counts location IDs by walking the tree of preimages backward from 2026."""
    instructions = tuple(parse_instructions(matches))
    work: list[tuple[int, Literal]] = [(1, 2026)]
    history: set[tuple[int, Literal]] = set(work)
    results: set[Literal] = set()
    i = 0
    while work:
        i += 1
        if i % 10000 == 0:
            print(
                f"Steps: (min={min(step for step, _ in work)}, max={max(step for step, _ in work)})\tResults: {len(results)}"
            )
        step, result = work.pop()
        inst = instructions[-step]
        possibilities = inst.reverse(result)
        for possibility in possibilities:
            assert simulate(possibility, instructions[-step:]) == 2026, (
                f"Failed on {inst!s} with acc = {possibility}"
            )
            if step == len(instructions):
                results.add(possibility)
            else:
                w = (step + 1, possibility)
                if w not in history:
                    work.append(w)
                    history.add(w)
    return len(results)
