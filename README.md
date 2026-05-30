# CRISP — Campus Recruitment Interview Scheduling Platform

IIT Bombay IPT 2026-27 · Automated conflict-free interview scheduling with a deployable web UI.

## Features

- **Scheduling engine** — earliest-fit greedy algorithm with panel capacity, student overlap, and round-precedence constraints
- **CLI** — run scheduling from CSV (Tasks 1–4)
- **Web app** — CSV upload, timeline/table views, conflict dashboard, CSV/PDF export
- **Docker** — one-command deployment via `docker-compose`

## Quick start (Docker)

```bash
cd crisp
docker compose up --build
```

- **Web UI:** http://localhost:8080  
- **API:** http://localhost:8000/api/health  

Use **Load example** or upload `sample_input.csv` in the UI. Use **Load conflict case** for TC3-style conflicts.

## Local development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (API proxied to port 8000).

### CLI (Tasks 1–4)

```bash
cd backend
python cli.py ../sample_input.csv
python cli.py ../sample_input.csv -o schedule_out.csv
```

## CSV input format

Multi-section CSV (section headers in square brackets):

```csv
[students]
student_id,roll,companies
S1,101,"CompanyA,CompanyB"

[companies]
name,duration_min,rounds,panels
CompanyA,30,2,2

[slot]
start,end
09:00,12:00

[settings]
transition_gap_min
0
```

Optional `[settings]` adds minutes between consecutive rounds of the same company.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/schedule` | JSON body → schedule |
| POST | `/api/schedule/upload` | CSV file upload |
| POST | `/api/export/csv` | Download schedule CSV |
| POST | `/api/export/pdf` | Download schedule PDF |

## Project structure

```
crisp/
├── backend/
│   ├── app/
│   │   ├── scheduler.py    # Core algorithm
│   │   ├── csv_parser.py     # Input validation
│   │   └── main.py           # FastAPI
│   ├── tests/
│   └── cli.py
├── frontend/                 # React + Vite UI
├── docs/ALGORITHM.md         # Algorithm & complexity
├── sample_input.csv
├── sample_conflict.csv
├── docker-compose.yml
└── test_report.txt
```

## Algorithm

See [docs/ALGORITHM.md](docs/ALGORITHM.md) for design rationale and time-complexity analysis.

**Summary:** Tasks are ordered by student load; each interview is placed at the earliest minute where the student is free, a panel is available, and the slot window allows it. Unschedulable tasks produce explicit conflict reports.

## Tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

Results are recorded in `test_report.txt`.

## Assumptions

- Single-day scheduling; 24-hour `HH:MM` times internally
- Rounds within the same company are sequential; different companies may interleave
- Negligible transition time unless `transition_gap_min` is set
- All students and companies known upfront

## Author

**Darshan Sonawane** · Roll No. 23B1541

Built for IIT Bombay IPT CRISP recruitment problem statement (May 2026).
