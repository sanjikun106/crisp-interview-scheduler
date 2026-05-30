from __future__ import annotations

import csv
import io
from typing import Any

from .models import Company, SchedulingInput, Student, TimeSlot


class CSVParseError(ValueError):
    """Raised when uploaded CSV is malformed or contains invalid values."""


def _normalize_header(row: list[str]) -> list[str]:
    return [cell.strip().lower().replace(" ", "_") for cell in row]


def _require_fields(row: dict[str, str], fields: set[str], section: str, line_no: int) -> None:
    missing = fields - set(row.keys())
    if missing:
        raise CSVParseError(
            f"{section} section line {line_no}: missing required field(s): {', '.join(sorted(missing))}"
        )


def _parse_int(value: str, field: str, section: str, line_no: int) -> int:
    try:
        parsed = int(value.strip())
    except (TypeError, ValueError) as exc:
        raise CSVParseError(
            f"{section} section line {line_no}: {field} must be an integer, got {value!r}"
        ) from exc
    if parsed < 0:
        raise CSVParseError(
            f"{section} section line {line_no}: {field} cannot be negative (got {parsed})"
        )
    return parsed


def parse_scheduling_csv(content: str) -> SchedulingInput:
    """
    Parse a multi-section CSV file.

    Sections (case-insensitive header row starts each section):
      [students]  student_id, roll, companies  (companies comma-separated)
      [companies] name, duration_min, rounds, panels
      [slot]      start, end
      [settings]  transition_gap_min  (optional)
    """
    reader = csv.reader(io.StringIO(content))
    rows = list(reader)

    section: str | None = None
    students: list[Student] = []
    companies: dict[str, Company] = {}
    slot: TimeSlot | None = None
    transition_gap_min = 0

    for line_no, raw_row in enumerate(rows, start=1):
        if not raw_row or all(not cell.strip() for cell in raw_row):
            continue

        first = raw_row[0].strip()
        if first.startswith("[") and first.endswith("]"):
            section = first[1:-1].strip().lower()
            continue

        if section is None:
            raise CSVParseError(
                f"Line {line_no}: data found before any section header. "
                "Start with [students], [companies], or [slot]."
            )

        row = _normalize_header(raw_row)
        if len(row) == 1 and row[0] in {"student_id", "name", "start", "transition_gap_min"}:
            # header-only row for next data lines — re-read as dict using original casing
            continue

        if section == "students":
            if row[0] == "student_id":
                continue
            data = dict(zip(["student_id", "roll", "companies"], raw_row + [""] * 3))
            _require_fields(data, {"student_id", "roll", "companies"}, "students", line_no)
            company_list = [c.strip() for c in data["companies"].split(",") if c.strip()]
            if not company_list:
                raise CSVParseError(
                    f"students section line {line_no}: companies list cannot be empty"
                )
            students.append(
                Student(
                    student_id=data["student_id"].strip(),
                    roll=data["roll"].strip(),
                    companies=company_list,
                )
            )

        elif section == "companies":
            if row[0] == "name":
                continue
            data = dict(zip(["name", "duration_min", "rounds", "panels"], raw_row + [""] * 4))
            _require_fields(data, {"name", "duration_min", "rounds", "panels"}, "companies", line_no)
            name = data["name"].strip()
            duration = _parse_int(data["duration_min"], "duration_min", "companies", line_no)
            rounds = _parse_int(data["rounds"], "rounds", "companies", line_no)
            panels = _parse_int(data["panels"], "panels", "companies", line_no)
            if duration == 0:
                raise CSVParseError(
                    f"companies section line {line_no}: duration_min must be positive"
                )
            if rounds == 0:
                raise CSVParseError(
                    f"companies section line {line_no}: rounds must be at least 1"
                )
            if panels == 0:
                raise CSVParseError(
                    f"companies section line {line_no}: panels must be at least 1"
                )
            companies[name] = Company(name=name, duration_min=duration, rounds=rounds, panels=panels)

        elif section == "slot":
            if row[0] == "start":
                continue
            data = dict(zip(["start", "end"], raw_row + [""] * 2))
            _require_fields(data, {"start", "end"}, "slot", line_no)
            slot = TimeSlot(start=data["start"].strip(), end=data["end"].strip())

        elif section == "settings":
            if row[0] == "transition_gap_min":
                continue
            data = dict(zip(["transition_gap_min"], raw_row + [""]))
            transition_gap_min = _parse_int(
                data.get("transition_gap_min", "0"),
                "transition_gap_min",
                "settings",
                line_no,
            )

        else:
            raise CSVParseError(f"Line {line_no}: unknown section [{section}]")

    if not students:
        raise CSVParseError("No students found. Add a [students] section with at least one row.")
    if not companies:
        raise CSVParseError("No companies found. Add a [companies] section with at least one row.")
    if slot is None:
        raise CSVParseError("No slot window found. Add a [slot] section with start and end times.")

    for student in students:
        for company_name in student.companies:
            if company_name not in companies:
                raise CSVParseError(
                    f"Student {student.student_id} references unknown company {company_name!r}"
                )

    return SchedulingInput(
        students=students,
        companies=companies,
        slot=slot,
        transition_gap_min=transition_gap_min,
    )


def schedule_to_csv_rows(result: Any) -> list[list[str]]:
    header = ["student_id", "roll", "company", "round", "start", "end", "panel"]
    rows = [header]
    for interview in result.interviews:
        rows.append(
            [
                interview.student_id,
                interview.roll,
                interview.company,
                str(interview.round_num),
                interview.start,
                interview.end,
                str(interview.panel),
            ]
        )
    return rows
