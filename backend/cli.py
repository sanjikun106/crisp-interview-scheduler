#!/usr/bin/env python3
"""CLI entry point for CRISP scheduling (Tasks 1–4)."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from app.csv_parser import CSVParseError, parse_scheduling_csv, schedule_to_csv_rows
from app.scheduler import generate_schedule


def print_schedule(result) -> None:
    if not result.interviews and not result.conflicts:
        print("No interviews to schedule.")
        return

    current_student = None
    for iv in result.interviews:
        if iv.student_id != current_student:
            current_student = iv.student_id
            print(f"\n{iv.student_id} ({iv.roll})")
            print(f"{'Company':<14} {'Round':<6} {'Start':<8} {'End':<8} {'Panel'}")
            print("-" * 46)
        print(
            f"{iv.company:<14} {iv.round_num:<6} {iv.start:<8} {iv.end:<8} {iv.panel}"
        )

    if result.conflicts:
        print("\n=== CONFLICTS ===")
        for c in result.conflicts:
            print(
                f"{c.student_id} ({c.roll}) | {c.company} round {c.round_num}: {c.reason}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="CRISP interview scheduler")
    parser.add_argument("input_csv", type=Path, help="Path to input CSV file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Optional path to write schedule CSV",
    )
    args = parser.parse_args()

    try:
        content = args.input_csv.read_text(encoding="utf-8-sig")
        data = parse_scheduling_csv(content)
        result = generate_schedule(data)
    except (CSVParseError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print_schedule(result)

    if args.output:
        rows = schedule_to_csv_rows(result)
        with args.output.open("w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(rows)
        print(f"\nWrote schedule to {args.output}")

    return 1 if result.conflicts else 0


if __name__ == "__main__":
    raise SystemExit(main())
