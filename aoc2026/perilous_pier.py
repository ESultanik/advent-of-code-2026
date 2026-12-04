"""
--- Day 4: Perilous Pier ---
The ever-growing train slowly rolls to a stop near an array of shipping containers at the top secret North Pole port. Although these containers surely hold many useful things, the Elves are specifically looking for a shipment of parabolas.

The shipping containers are normally well-organized, but things have fallen into mild disarray due to the recent weather. Even the barcodes on the shipping containers have been too damaged to read clearly!

You'll need to repair the shipping container barcodes before you can track down the parabolas. You go to make a list of all of the existing barcodes, but one of the Elves seems to have anticipated this situation and has already put together the list (your puzzle input) for you.

Each line of text in the list represents a single barcode. Barcodes consist of an ordered list of any of six colors: red (r), orange (o), yellow (y), green (g), blue (b), and violet (v).

However, none of the barcodes are in good condition, and parts of the barcodes can't be read at all; whenever a color can't be determined, a question mark (?) is given instead.

For example:

rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
Because of the damage, all of the barcodes need to be reprinted. There is a barcode printer available, but it costs money to use due to a licensing agreement nobody can quite remember.

Strangely, the barcode printer charges money per instruction and not based on the length of the barcode being printed. Each instruction consists of a single color, and once you push "print", it will repeat that list of instructions until it has produced a barcode of the desired length. (Once a barcode is printed, the printer's memory is cleared automatically, so you can't reuse instructions between barcodes.)

So, to produce the barcode rgbrgbrgbr, you could provide the printer with the instructions rgbrgbrgbr, but that would be more expensive than necessary. Instead, you'll need to give it the shortest sequence of instructions possible. If you provide the printer with merely rgb, then it will repeat that sequence until the correct length is reached, producing exactly the desired output of rgbrgbrgbr (the final gb or any future rgbs are cut off automatically). So, the fewest instructions you could give the barcode printer to produce rgbrgbrgbr is 3.

The next barcode, ?rv, contains an illegible color. These colors probably weren't important anyway, so you can have the barcode printer produce any color you like in those positions. So, while instructions like orv would cause the barcode to produce output matching the two known colors in the correct positions, you can be more efficient; the instructions vr would cost only 2 and produce the barcode vrv (cutting off the next rvrvrvr...), matching all of the known colors in the barcode you're trying to replace.

The barcode o??v???y requires a minimum of five instructions to reproduce, such as ovyvo. These instructions would cause the barcode printer to produce ovyvoovy.

The barcode ??bg?v?? requires a minimum of four instructions; one way to do this is with bvbg, producing bvbgbvbg.

The barcode ??b????? requires a minimum of one instruction, b, which produces bbbbbbbb.

The fully-illegible barcode ??? can be replaced by sending the printer any instructions, so the minimum number of required instructions is one (like, for example, r, which would produce rrr).

So, in this example, the total number of instructions required to produce every barcode is 16 (3 + 2 + 5 + 4 + 1 + 1).

Figure out the fewest number of instructions required to reprint each barcode in the list. What is the total number of required instructions?
"""

from collections.abc import Iterator
from itertools import combinations
from typing import Self, override

from aoc2026 import challenge, example


class Barcode:
    def __init__(self, barcode: str):
        self.barcode: str = barcode.strip()

    def partition(self, n: int) -> tuple[Self, ...]:
        b = self.barcode
        result: list[Self] = []
        while b:
            p = b[:n]
            b = b[n:]
            if len(p) < n:
                # pad with wildcards
                p = f"{p}{'?' * (n - len(p))}"
            result.append(self.__class__(p))
        return tuple(result)

    def partitions(self) -> Iterator[tuple[Self, ...]]:
        for i in range(1, len(self) + 1):
            yield self.partition(i)

    def can_match(self, other: Self | str) -> bool:
        return len(self) == len(other) and all(
            c1 == c2 or c1 == "?" or c2 == "?" for c1, c2 in zip(self, other)
        )

    def __iter__(self) -> Iterator[str]:
        return iter(self.barcode)

    def __getitem__(self, i: int) -> str:
        return self.barcode[i]

    def __len__(self) -> int:
        return len(self.barcode)

    @override
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.barcode!r})"

    @override
    def __str__(self) -> str:
        return self.barcode


def required_instructions(barcodes: list[str]) -> int:
    total_instructions = 0
    for barcode in map(Barcode, barcodes):
        for partitions in barcode.partitions():
            if all(p1.can_match(p2) for p1, p2 in combinations(partitions, 2)):
                total_instructions += len(partitions[0])
                break
        else:
            raise RuntimeError("This should never happen!")
    return total_instructions


@example("rgbrgbrgbr", result=3)
@example("?rv", result=2)
@example("o??v???y", result=5)
@example("??bg?v??", result=4)
@example("??b?????", result=1)
@example("???", result=1)
@challenge(day=4)
def total_required_instructions(barcodes: list[str]) -> int:
    return required_instructions(barcodes)


"""
--- Part Two ---
You give the Elves the barcode printer instructions, but there seems to have been a miscommunication. That document they gave you wasn't a list of barcodes - it was one barcode. They aren't sure how all the random newlines got in there.

Start by removing all of the newlines in your document; this will leave you with the actual, very long barcode that needs reprinting. For example, suppose you were originally given this document:

rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
Removing the extra whitespace leaves you with this long barcode:

rro???g?g?????r???????g???yy?v?o???vb?g???y??v?or????r?o????????r??v?r
You still need to find the shortest sequence of instructions which causes the printer to eventually produce the barcode. In this example, this requires a minimum of 16 instructions, such as rrovbrgogryybvro.

What is the fewest number of instructions required to reprint the single giant barcode?
"""


@example(
    """\
rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
""",
    result=16,
)
@challenge(day=4, part=2)
def reprinted(barcodes: list[str]) -> int:
    return required_instructions(["".join(barcode.strip() for barcode in barcodes)])
