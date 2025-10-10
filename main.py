#!/usr/bin/env python3
"""Find conserved-mutation-conserved patterns in CLUSTAL Omega alignments."""

from __future__ import annotations

import argparse
import sys
from collections import OrderedDict
from dataclasses import dataclass
from typing import Iterable, List, Sequence

VALID_BASES = {"A", "C", "G", "T"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Locate conserved-mutation-conserved blocks in a CLUSTAL alignment. "
            "All coordinates are reported using 1-based column numbers."
        )
    )
    parser.add_argument("alignment_file", help="Path to the CLUSTAL alignment file")
    parser.add_argument(
        "first_length",
        type=_positive_int,
        help="Length of the first conserved region",
    )
    parser.add_argument(
        "middle_length",
        type=_positive_int,
        help="Length of the mutation-containing region",
    )
    parser.add_argument(
        "second_length",
        type=_positive_int,
        help="Length of the second conserved region",
    )
    return parser.parse_args()


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected an integer, received {value!r}") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("Region lengths must be positive integers.")
    return parsed


def parse_clustal(file_path: str) -> "OrderedDict[str, str]":
    """Parse a CLUSTAL alignment file into ordered sequences."""

    sequences: "OrderedDict[str, List[str]]" = OrderedDict()
    header_seen = False

    with open(file_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.rstrip("\n")
            stripped = line.strip()
            if not stripped:
                continue

            if not header_seen:
                header_seen = True
                if not stripped.upper().startswith("CLUSTAL"):
                    raise ValueError("Input file does not appear to be in CLUSTAL format.")
                continue

            # Skip consensus marker rows (made up of spaces, '*', ':', '.')
            marker_candidate = stripped.replace(" ", "")
            if marker_candidate and set(marker_candidate) <= {"*", ":", "."}:
                continue

            parts = stripped.split()
            if len(parts) < 2:
                continue

            sequence_id = parts[0]
            sequence_fragment = parts[1]
            sequences.setdefault(sequence_id, []).append(sequence_fragment)

    if not sequences:
        raise ValueError("No sequences were found in the alignment file.")

    assembled = OrderedDict((name, "".join(fragments)) for name, fragments in sequences.items())
    lengths = {len(aligned) for aligned in assembled.values()}
    if len(lengths) != 1:
        raise ValueError("Aligned sequences do not all share the same length.")

    return assembled


def compute_conservation_map(alignment: Sequence[str]) -> List[bool]:
    """Return a per-column boolean map indicating conserved alignment columns."""

    if not alignment:
        return []

    alignment_length = len(alignment[0])
    conservation: List[bool] = []
    for column_index in range(alignment_length):
        column = [sequence[column_index].upper() for sequence in alignment]
        if any(base == "-" for base in column):
            conservation.append(False)
            continue

        first = column[0]
        if first not in VALID_BASES:
            conservation.append(False)
            continue

        conservation.append(all(base == first for base in column))

    return conservation


@dataclass(frozen=True)
class Match:
    start_index: int  # 0-based column index where the pattern begins

    def region_bounds(self, first: int, middle: int, second: int) -> Dict[str, range]:
        first_start = self.start_index
        first_end = first_start + first
        middle_start = first_end
        middle_end = middle_start + middle
        second_start = middle_end
        second_end = second_start + second
        return {
            "first": range(first_start, first_end),
            "middle": range(middle_start, middle_end),
            "second": range(second_start, second_end),
        }


def find_matches(conservation: Sequence[bool], first: int, middle: int, second: int) -> List[Match]:
    """Locate all start indices that satisfy the conserved/mutation/conserved pattern."""

    total = first + middle + second
    if total > len(conservation):
        return []

    matches: List[Match] = []
    for start in range(0, len(conservation) - total + 1):
        first_slice = conservation[start : start + first]
        if not all(first_slice):
            continue

        middle_slice = conservation[start + first : start + first + middle]
        if all(middle_slice):
            continue  # Middle region must contain at least one mutation/gap/ambiguity.

        second_slice = conservation[start + first + middle : start + total]
        if not all(second_slice):
            continue

        matches.append(Match(start))

    return matches


def print_matches(
    matches: Iterable[Match],
    sequences: "OrderedDict[str, str]",
    conservation: Sequence[bool],
    first: int,
    middle: int,
    second: int,
) -> None:
    label_width = max(len(label) for label in sequences)
    sequences_list = list(sequences.items())
    matches = list(matches)

    for idx, match in enumerate(matches, start=1):
        bounds = match.region_bounds(first, middle, second)
        print(f"Match {idx}:")
        _print_region(
            "First conserved region",
            bounds["first"],
            sequences_list,
            conservation,
            label_width,
        )
        _print_region(
            "Mutation region",
            bounds["middle"],
            sequences_list,
            conservation,
            label_width,
        )
        _print_region(
            "Second conserved region",
            bounds["second"],
            sequences_list,
            conservation,
            label_width,
        )
        if idx < len(matches):
            print()


def _print_region(
    title: str,
    column_range: range,
    sequences: Sequence[tuple[str, str]],
    conservation: Sequence[bool],
    label_width: int,
) -> None:
    start_pos = column_range.start + 1  # Report positions as 1-based, inclusive.
    end_pos = column_range.stop  # Already inclusive because stop is exclusive.
    print(f"  {title} {start_pos}-{end_pos}")

    for label, sequence in sequences:
        segment = sequence[column_range.start : column_range.stop]
        print(f"    {label:<{label_width}} {segment}")

    markers = "".join("*" if conservation[idx] else " " for idx in column_range)
    print(f"    {' ' * label_width} {markers}")


def main() -> None:
    args = parse_args()
    try:
        sequences = parse_clustal(args.alignment_file)
    except OSError as exc:
        print(f"Failed to read alignment file: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except ValueError as exc:
        print(f"Invalid alignment: {exc}", file=sys.stderr)
        raise SystemExit(1)

    conservation = compute_conservation_map(list(sequences.values()))
    matches = find_matches(
        conservation,
        args.first_length,
        args.middle_length,
        args.second_length,
    )

    if not matches:
        print("No matching regions found.")
        return

    print_matches(
        matches,
        sequences,
        conservation,
        args.first_length,
        args.middle_length,
        args.second_length,
    )


if __name__ == "__main__":
    main()
