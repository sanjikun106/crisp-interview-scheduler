"""
CRISP Interview Scheduler

Algorithm: Earliest-Fit Greedy with Constraint Propagation

We schedule interviews one task at a time. Each task is a (student, company, round)
tuple. Tasks for the same student-company pair are ordered by round number so
round N+1 cannot begin before round N ends.

For each task we scan forward from the earliest legal start time in fixed
minute increments until we find a window where:
  1. The student has no overlapping interview.
  2. An interview panel for that company is free for the full duration.
  3. The interview fits entirely inside the global slot window.

If no slot exists, we record a structured conflict rather than partially scheduling.

Task ordering heuristic: students with more total interview load are scheduled first,
and within a student, companies with longer total commitment are prioritized. This
reduces dead-end partial schedules in capacity-tight scenarios.

Time complexity:
  Let S = students, C = companies per student (avg), R = rounds per company (avg),
  T = slot length in minutes, D = duration per round (avg).
  Tasks N ≈ S * C * R.
  Each task scans at most O(T) minute steps; each step checks O(N) student conflicts
  and O(panels) panel availability → O(N * T * (N + panels)) worst case.
  With practical inputs (campus day ≈ 540 min, N < 500) this is fast in practice.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import (
    ConflictReport,
    ScheduledInterview,
    ScheduleResult,
    SchedulingInput,
)
from .time_utils import add_minutes, format_time, minutes_between, parse_time


@dataclass
class _PlacedInterview:
    student_id: str
    company: str
    round_num: int
    start: datetime
    end: datetime
    panel: int


@dataclass
class _PendingTask:
    student_id: str
    roll: str
    company: str
    round_num: int
    duration_min: int
    earliest_start: datetime


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def _student_busy(
    student_id: str,
    start: datetime,
    end: datetime,
    placed: list[_PlacedInterview],
) -> bool:
    for item in placed:
        if item.student_id == student_id and _overlaps(start, end, item.start, item.end):
            return True
    return False


def _find_free_panel(
    company: str,
    start: datetime,
    end: datetime,
    panel_count: int,
    placed: list[_PlacedInterview],
) -> int | None:
    for panel in range(1, panel_count + 1):
        conflict = False
        for item in placed:
            if (
                item.company == company
                and item.panel == panel
                and _overlaps(start, end, item.start, item.end)
            ):
                conflict = True
                break
        if not conflict:
            return panel
    return None


def _company_round_end(
    student_id: str,
    company: str,
    placed: list[_PlacedInterview],
) -> datetime | None:
    ends = [
        item.end
        for item in placed
        if item.student_id == student_id and item.company == company
    ]
    return max(ends) if ends else None


def _build_tasks(data: SchedulingInput, slot_start: datetime) -> list[_PendingTask]:
    tasks: list[_PendingTask] = []

    def student_load(student_id: str) -> int:
        total = 0
        for st in data.students:
            if st.student_id != student_id:
                continue
            for company_name in st.companies:
                company = data.companies[company_name]
                total += company.duration_min * company.rounds
        return total

    def company_load(company_name: str) -> int:
        company = data.companies[company_name]
        return company.duration_min * company.rounds

    sorted_students = sorted(data.students, key=lambda s: student_load(s.student_id), reverse=True)

    for student in sorted_students:
        ordered_companies = sorted(student.companies, key=company_load, reverse=True)
        for company_name in ordered_companies:
            company = data.companies[company_name]
            for round_num in range(1, company.rounds + 1):
                tasks.append(
                    _PendingTask(
                        student_id=student.student_id,
                        roll=student.roll,
                        company=company_name,
                        round_num=round_num,
                        duration_min=company.duration_min,
                        earliest_start=slot_start,
                    )
                )
    return tasks


def generate_schedule(data: SchedulingInput) -> ScheduleResult:
    slot_start = parse_time(data.slot.start)
    slot_end = parse_time(data.slot.end)

    if slot_end <= slot_start:
        raise ValueError("Slot end time must be after start time.")

    placed: list[_PlacedInterview] = []
    conflicts: list[ConflictReport] = []
    gap = data.transition_gap_min

    tasks = _build_tasks(data, slot_start)

    for task in tasks:
        company = data.companies[task.company]

        prev_end = _company_round_end(task.student_id, task.company, placed)
        if prev_end is not None:
            earliest = add_minutes(prev_end, gap)
        else:
            earliest = slot_start

        if task.round_num > 1:
            prior_rounds = [
                p
                for p in placed
                if p.student_id == task.student_id
                and p.company == task.company
                and p.round_num < task.round_num
            ]
            if len(prior_rounds) < task.round_num - 1:
                conflicts.append(
                    ConflictReport(
                        student_id=task.student_id,
                        roll=task.roll,
                        company=task.company,
                        round_num=task.round_num,
                        reason=(
                            f"Round {task.round_num} cannot be scheduled because "
                            f"round {task.round_num - 1} could not be scheduled."
                        ),
                    )
                )
                continue

        scheduled = False
        cursor = earliest
        slot_limit = add_minutes(slot_end, -task.duration_min)

        while cursor <= slot_limit:
            end_time = add_minutes(cursor, task.duration_min)

            if _student_busy(task.student_id, cursor, end_time, placed):
                cursor = add_minutes(cursor, 1)
                continue

            panel = _find_free_panel(task.company, cursor, end_time, company.panels, placed)
            if panel is None:
                cursor = add_minutes(cursor, 1)
                continue

            placed.append(
                _PlacedInterview(
                    student_id=task.student_id,
                    company=task.company,
                    round_num=task.round_num,
                    start=cursor,
                    end=end_time,
                    panel=panel,
                )
            )
            scheduled = True
            break

        if not scheduled:
            total_needed = task.duration_min
            remaining = minutes_between(slot_start, slot_end)
            conflicts.append(
                ConflictReport(
                    student_id=task.student_id,
                    roll=task.roll,
                    company=task.company,
                    round_num=task.round_num,
                    reason=(
                        f"No conflict-free slot within {format_time(slot_start)}–"
                        f"{format_time(slot_end)}. Required {total_needed} min; "
                        f"student or panel capacity exhausted (window {remaining} min)."
                    ),
                )
            )

    interviews = [
        ScheduledInterview(
            student_id=p.student_id,
            roll=next(s.roll for s in data.students if s.student_id == p.student_id),
            company=p.company,
            round_num=p.round_num,
            start=format_time(p.start),
            end=format_time(p.end),
            panel=p.panel,
        )
        for p in sorted(placed, key=lambda x: (x.student_id, x.start, x.company, x.round_num))
    ]

    return ScheduleResult(interviews=interviews, conflicts=conflicts)
