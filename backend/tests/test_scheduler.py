from __future__ import annotations

import pytest

from app.csv_parser import CSVParseError, parse_scheduling_csv
from app.models import Company, SchedulingInput, Student, TimeSlot
from app.scheduler import generate_schedule


def _run(students, companies, slot_start="09:00", slot_end="12:00"):
    company_map = {c.name: c for c in companies}
    data = SchedulingInput(
        students=students,
        companies=company_map,
        slot=TimeSlot(start=slot_start, end=slot_end),
    )
    return generate_schedule(data)


# --- PDF example (Section 4) ---
def test_example_from_problem_statement():
    students = [
        Student("S1", "101", ["CompanyA", "CompanyB"]),
        Student("S2", "102", ["CompanyA"]),
        Student("S3", "103", ["CompanyB"]),
    ]
    companies = [
        Company("CompanyA", 30, 2, 2),
        Company("CompanyB", 45, 1, 1),
    ]
    result = _run(students, companies, "09:00", "12:00")
    assert not result.conflicts
    assert len(result.interviews) == 6  # S1×3 + S2×2 + S3×1

    s1 = [i for i in result.interviews if i.student_id == "S1"]
    assert len(s1) == 3
    rounds_a = sorted([i for i in s1 if i.company == "CompanyA"], key=lambda x: x.round_num)
    assert rounds_a[0].round_num == 1
    assert rounds_a[1].round_num == 2


# TC1: Basic Scheduling
def test_tc1_basic_scheduling():
    students = [
        Student("S1", "201", ["CompanyA"]),
        Student("S2", "202", ["CompanyB"]),
    ]
    companies = [
        Company("CompanyA", 30, 2, 2),
        Company("CompanyB", 45, 1, 1),
    ]
    result = _run(students, companies, "09:00", "11:00")
    assert not result.conflicts
    assert len(result.interviews) == 3


# TC2: Panel Limitation
def test_tc2_panel_limitation():
    students = [
        Student("S1", "301", ["CompanyA"]),
        Student("S2", "302", ["CompanyA"]),
        Student("S3", "303", ["CompanyA"]),
    ]
    companies = [Company("CompanyA", 30, 1, 2)]
    result = _run(students, companies, "09:00", "10:00")
    assert not result.conflicts
    assert len(result.interviews) == 3
    starts = sorted(i.start for i in result.interviews)
    assert starts.count("09:00") == 2
    assert "09:30" in starts


# TC3: Conflict Detection
def test_tc3_conflict_detection():
    students = [Student("S1", "401", ["CoA", "CoB", "CoC"])]
    companies = [
        Company("CoA", 60, 1, 1),
        Company("CoB", 60, 1, 1),
        Company("CoC", 60, 1, 1),
    ]
    result = _run(students, companies, "09:00", "11:00")
    assert len(result.interviews) == 2
    assert len(result.conflicts) == 1
    assert result.conflicts[0].company == "CoC"


def test_panel_capacity_conflict():
    students = [Student(f"S{i}", f"5{i}", ["CompanyA"]) for i in range(1, 5)]
    companies = [Company("CompanyA", 60, 1, 1)]
    result = _run(students, companies, "09:00", "11:00")
    scheduled = len(result.interviews)
    assert scheduled == 2
    assert len(result.conflicts) == 2


def test_student_overlap_duration_exceeds_slot():
    students = [Student("S1", "601", ["CompanyA", "CompanyB"])]
    companies = [
        Company("CompanyA", 90, 1, 1),
        Company("CompanyB", 90, 1, 1),
    ]
    result = _run(students, companies, "09:00", "11:00")
    assert len(result.interviews) == 1
    assert len(result.conflicts) == 1


def test_round_precedence():
    students = [Student("S1", "701", ["CompanyA"])]
    companies = [Company("CompanyA", 30, 2, 1)]
    result = _run(students, companies, "09:00", "12:00")
    rounds = sorted(result.interviews, key=lambda x: x.round_num)
    assert rounds[0].round_num == 1
    assert rounds[1].round_num == 2
    assert rounds[0].end <= rounds[1].start


def test_invalid_csv_missing_field():
    csv_text = """[students]
student_id,roll,companies
S1,101,

[companies]
name,duration_min,rounds,panels
CompanyA,30,2,2

[slot]
start,end
09:00,12:00
"""
    with pytest.raises(CSVParseError):
        parse_scheduling_csv(csv_text)


def test_invalid_csv_negative_duration():
    csv_text = """[students]
student_id,roll,companies
S1,101,CompanyA

[companies]
name,duration_min,rounds,panels
CompanyA,-30,2,2

[slot]
start,end
09:00,12:00
"""
    with pytest.raises(CSVParseError):
        parse_scheduling_csv(csv_text)


def test_invalid_csv_end_before_start():
    csv_text = """[students]
student_id,roll,companies
S1,101,CompanyA

[companies]
name,duration_min,rounds,panels
CompanyA,30,2,2

[slot]
start,end
12:00,09:00
"""
    data = parse_scheduling_csv(csv_text)
    with pytest.raises(ValueError, match="after start"):
        generate_schedule(data)
