import argparse
import sys
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from aoc2026 import CHALLENGES, Challenge

type Part = tuple[int, Challenge[Any]]


def validate(challenge: Challenge[Any]) -> bool:
    errored = False
    for i, example in enumerate(challenge.examples):
        if example.skip:
            print(f"\t\tExample {i + 1}: ⏩ (skipped)")
            continue
        try:
            challenge.validate(example)
            print(f"\t\tExample {i + 1}: ✅")
        except ValueError as e:
            print(f"\t\tExample {i + 1}: ❌")
            print(f"\t\t{e!s}")
            errored = True
    return not errored


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evan Sultanik's Advent of Code Solutions")

    parser.add_argument(
        "INPUT",
        type=Path,
        nargs="?",
        default=Path("-"),
        help="path to the input file (default is STDIN)",
    )
    challenge_group = parser.add_mutually_exclusive_group(required=True)
    challenge_group.add_argument(
        "--day", "-d", type=int, choices=sorted(CHALLENGES.keys()), help="the day number"
    )
    challenge_group.add_argument(
        "--list", "-l", action="store_true", help="list all available challenges"
    )
    challenge_group.add_argument(
        "--latest",
        action="store_true",
        help="run the latest part of the latest challenge; if no input is provided, read "
        "`day#.txt` or `inputs/day#.txt`; if neither exists, validate the part's examples, "
        "or read STDIN if it has none",
    )
    challenge_group.add_argument(
        "--validate",
        "-v",
        action="store_true",
        help="validate a challenge by running any and all examples",
    )
    parser.add_argument(
        "--part",
        "-p",
        type=int,
        default=-1,
        help="the part of the challenge to run; if "
        "the part is negative, then all parts for the given "
        "day will be run (default=-1)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="path to the output file, or '-' for STDOUT (the default)",
        default="-",
    )
    return parser


def list_challenges() -> int:
    for day, parts in sorted(CHALLENGES.items()):
        if not parts:
            continue
        print(f"Day {day}:")
        for i, part in parts.items():
            print(f"\tPart {i}:\t{part.__name__}")
    return 0


def validate_all() -> int:
    errored = False
    for day, parts in sorted(CHALLENGES.items()):
        if not parts:
            continue
        print(f"Day {day}:")
        for i, part in parts.items():
            print(f"\tPart {i}:\t{part.__name__}")
            if not validate(challenge=part):
                errored = True
    return 1 if errored else 0


def run_latest(infile: Path, output: str) -> int:
    if not CHALLENGES:
        sys.stderr.write("Error: There are no challenges implemented!\n")
        return 1
    day = max(CHALLENGES)
    part = max(CHALLENGES[day])
    latest = CHALLENGES[day][part]
    if infile.name == "-":
        candidates = [Path(f"day{day}.txt"), Path("inputs", f"day{day}.txt")]
        default_input = next((path for path in candidates if path.exists()), None)
        if default_input is not None:
            sys.stderr.write(f"Using input {default_input!s}\n")
            infile = default_input
        elif latest.examples:
            print(f"Validating Examples for Day {day}:")
            print(f"\tPart {part}: {latest.__name__}")
            return 0 if validate(latest) else 1
        else:
            print("Reading input from STDIN...")
    return run_parts(day, [(part, latest)], infile, output)


def run_day(day: int, part: int, infile: Path, output: str) -> int:
    parts = CHALLENGES[day]
    if part < 0:
        return run_parts(day, sorted(parts.items()), infile, output)
    if part not in parts:
        sys.stderr.write(f"Day {day} does not have part {part}\n")
        return 1
    return run_parts(day, [(part, parts[part])], infile, output)


def run_parts(day: int, parts: list[Part], infile: Path, output: str) -> int:
    with ExitStack() as stack:
        if infile.name == "-":
            tmpfile = stack.enter_context(NamedTemporaryFile("w", delete_on_close=False))
            tmpfile.write(sys.stdin.read())
            tmpfile.close()
            infile = Path(tmpfile.name)
        outfile = sys.stdout if output == "-" else stack.enter_context(Path(output).open("w"))
        verbose = sys.stderr.isatty() and outfile.isatty()
        if verbose:
            sys.stderr.write(f"Day {day}\n")
        for part, func in parts:
            if verbose:
                sys.stderr.write(f"Running {func.__name__}...\n")
            result = func(infile)
            if verbose:
                sys.stderr.write(f"Part {part}: ")
                sys.stderr.flush()
            outfile.write(f"{result!s}\n")
            outfile.flush()
    return 0


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    if args.list:
        return list_challenges()
    if args.validate:
        return validate_all()
    if args.latest:
        return run_latest(args.INPUT, args.output)
    return run_day(args.day, args.part, args.INPUT, args.output)
