from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Company:
    name: str
    duration_min: int
    rounds: int
    panels: int


@dataclass
class Student:
    student_id: str
    roll: str
    companies: list[str]


@dataclass
class TimeSlot:
    start: str  # HH:MM 24h
    end: str


@dataclass
class ScheduledInterview:
    student_id: str
    roll: str
    company: str
    round_num: int
    start: str
    end: str
    panel: int


@dataclass
class ConflictReport:
    student_id: str
    roll: str
    company: str
    round_num: int
    reason: str


@dataclass
class ScheduleResult:
    interviews: list[ScheduledInterview] = field(default_factory=list)
    conflicts: list[ConflictReport] = field(default_factory=list)


@dataclass
class SchedulingInput:
    students: list[Student]
    companies: dict[str, Company]
    slot: TimeSlot
    transition_gap_min: int = 0
