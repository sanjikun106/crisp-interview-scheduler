# CRISP — Algorithm & Complexity

## Problem summary

Allocate interview slots for campus recruitment such that:

1. No student has overlapping interviews.
2. Each company's panel capacity is never exceeded.
3. Rounds for the same student–company pair run sequentially (round *k* before round *k+1).
4. All interviews fit within the global slot window.

When scheduling is impossible, the system reports structured conflicts instead of producing invalid output.

## Algorithm: Earliest-Fit Greedy with Constraint Propagation

### High-level steps

1. **Expand** each student's shortlist into atomic tasks `(student, company, round)`.
2. **Order tasks** using a load-based heuristic:
   - Students with more total interview minutes first.
   - Within a student, companies with longer total commitment first.
   - Rounds always appear in ascending order for the same company.
3. **For each task**, scan forward from the earliest legal start minute:
   - Earliest start = global slot start, or end of the previous round for the same student–company pair (plus optional transition gap).
   - At each candidate minute, verify student availability and assign the lowest-numbered free panel.
   - First feasible window wins (earliest-fit).
4. **If no window fits**, append a conflict record with student, company, round, and reason.

### Why greedy earliest-fit?

Campus scheduling inputs are typically moderate in size (hundreds of interviews, one day window). Earliest-fit:

- Respects hard constraints by construction.
- Produces readable schedules (interviews packed toward the start of the day).
- Runs fast enough for interactive web use without complex optimizers.
- Fails explicitly when capacity is insufficient (required by the spec).

Backtracking or ILP could yield higher utilization but add implementation complexity disproportionate to typical IPT inputs. The heuristic ordering reduces cases where low-priority students consume panels needed later.

### Data structures

| Structure | Purpose |
|-----------|---------|
| `placed: list[_PlacedInterview]` | All committed interviews; used for overlap checks |
| Per-company panel scan | For candidate `[start, end)`, pick panel `p` with no overlapping interview on `(company, p)` |
| `_company_round_end` | Ensures round precedence within a student–company pair |

### Constraint checking

**Student overlap:** interval intersection test  
`a_start < b_end AND b_start < a_end`

**Panel capacity:** explicit panel assignment (panels `1..N`). A new interview may use panel `p` only if no existing interview on `(company, p)` overlaps the candidate interval. This enforces the "at most `panels` simultaneous interviews" rule exactly.

**Round precedence:** round *r* for `(student, company)` cannot start before round *r−1* ends for that pair. If round *r−1* failed to schedule, round *r* is marked as a cascading conflict.

**Slot window:** candidate `end` must be ≤ global slot end.

## Time complexity

Let:

- **S** = number of students  
- **C** = average companies per student  
- **R** = average rounds per company  
- **T** = slot length in minutes  
- **N** ≈ **S·C·R** = total tasks  
- **P** = max panels per company  

For each of **N** tasks, the algorithm scans up to **T** minute offsets. At each offset:

- Student conflict check: **O(N)** in worst case (scan all placed interviews)  
- Panel check: **O(P · N)**  

**Worst-case:** **O(N · T · (N + P·N)) = O(N² · T · P)**  

**Typical campus day:** T ≈ 540, N < 500 → well under one second in Python.

Space: **O(N)** for placed interviews and output.

## Assumptions (stated)

- All interviews occur on a single day.
- Times use 24-hour `HH:MM` internally.
- Transition time between interviews is negligible unless `[settings] transition_gap_min` is set in CSV.
- Rounds of different companies for the same student may be interleaved.
- All students and companies are known before scheduling begins.

## Example trace (PDF Section 4)

**Input:** S1→A,B; S2→A; S3→B; slot 09:00–12:00; A=(30min,2 rounds,2 panels); B=(45min,1 round,1 panel).

**Order:** S1 (heaviest load) scheduled first — CompanyA R1, R2, then CompanyB R1. S2 and S3 fill remaining panel capacity without student overlap.

**Result:** 5 interviews, 0 conflicts (matches expected behavior).

## Test scenarios covered

| ID | Scenario | Expected |
|----|----------|----------|
| TC1 | Two students, different companies | Full schedule, no conflicts |
| TC2 | Three students, one company, 2 panels | Two at 09:00, third at 09:30 |
| TC3 | One student, 3×60min in 120min window | 2 scheduled, 1 conflict |
| — | Panel capacity | Excess students → conflicts |
| — | Student duration > slot | Partial schedule + conflict |
| — | Round precedence | R2.start ≥ R1.end always |
| — | Invalid CSV | Descriptive parse/validation errors |
