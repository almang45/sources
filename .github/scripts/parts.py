"""Share a list of work between machines.

A workflow starts one job for each part, and each job says which one it is: `--part 2/3` is the
second of three. Every part works out the same list, so none of them has to be told its share.
"""

from __future__ import annotations

import argparse


def part(text: str) -> slice:
    """`2/3` as what to take from the list: every third item, beginning with the second."""
    number, _, count = text.partition("/")
    if not (number.isdecimal() and count.isdecimal() and 1 <= int(number) <= int(count)):
        raise argparse.ArgumentTypeError(f"{text!r} is not a part, such as 2/3")
    return slice(int(number) - 1, None, int(count))


def add_part(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--part", type=part, default=slice(None), metavar="N/M", help="Only the Nth of M parts"
    )
