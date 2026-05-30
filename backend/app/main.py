from __future__ import annotations

import csv
import io
from dataclasses import asdict

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from .csv_parser import CSVParseError, parse_scheduling_csv, schedule_to_csv_rows
from .models import SchedulingInput, Student, Company, TimeSlot
from .scheduler import generate_schedule

app = FastAPI(title="CRISP Interview Scheduler", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StudentIn(BaseModel):
    student_id: str
    roll: str
    companies: list[str]


class CompanyIn(BaseModel):
    name: str
    duration_min: int = Field(gt=0)
    rounds: int = Field(ge=1)
    panels: int = Field(ge=1)


class SlotIn(BaseModel):
    start: str
    end: str


class ScheduleRequest(BaseModel):
    students: list[StudentIn]
    companies: list[CompanyIn]
    slot: SlotIn
    transition_gap_min: int = Field(default=0, ge=0)


def _to_input(payload: ScheduleRequest) -> SchedulingInput:
    company_map = {c.name: Company(**c.model_dump()) for c in payload.companies}
    for student in payload.students:
        for name in student.companies:
            if name not in company_map:
                raise HTTPException(status_code=400, detail=f"Unknown company: {name}")
    return SchedulingInput(
        students=[Student(**s.model_dump()) for s in payload.students],
        companies=company_map,
        slot=TimeSlot(**payload.slot.model_dump()),
        transition_gap_min=payload.transition_gap_min,
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/schedule")
def schedule_json(payload: ScheduleRequest) -> dict:
    try:
        data = _to_input(payload)
        result = generate_schedule(data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "interviews": [asdict(i) for i in result.interviews],
        "conflicts": [asdict(c) for c in result.conflicts],
    }


@app.post("/api/schedule/upload")
async def schedule_upload(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")

    raw = (await file.read()).decode("utf-8-sig")
    try:
        data = parse_scheduling_csv(raw)
        result = generate_schedule(data)
    except CSVParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "interviews": [asdict(i) for i in result.interviews],
        "conflicts": [asdict(c) for c in result.conflicts],
    }


@app.post("/api/export/csv")
def export_csv(payload: ScheduleRequest) -> StreamingResponse:
    data = _to_input(payload)
    result = generate_schedule(data)
    rows = schedule_to_csv_rows(result)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerows(rows)
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="schedule.csv"'},
    )


@app.post("/api/export/pdf")
def export_pdf(payload: ScheduleRequest) -> Response:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise HTTPException(status_code=500, detail="PDF export unavailable") from exc

    data = _to_input(payload)
    result = generate_schedule(data)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), title="Interview Schedule")
    styles = getSampleStyleSheet()
    elements = [Paragraph("CRISP Interview Schedule", styles["Title"]), Spacer(1, 12)]

    table_data = [["Student", "Roll", "Company", "Round", "Start", "End", "Panel"]]
    for i in result.interviews:
        table_data.append(
            [i.student_id, i.roll, i.company, str(i.round_num), i.start, i.end, str(i.panel)]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
            ]
        )
    )
    elements.append(table)

    if result.conflicts:
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("Conflicts", styles["Heading2"]))
        conflict_data = [["Student", "Roll", "Company", "Round", "Reason"]]
        for c in result.conflicts:
            conflict_data.append([c.student_id, c.roll, c.company, str(c.round_num), c.reason])
        ctable = Table(conflict_data, repeatRows=1)
        ctable.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7f1d1d")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(ctable)

    doc.build(elements)
    pdf_bytes = buffer.getvalue()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="schedule.pdf"'},
    )
