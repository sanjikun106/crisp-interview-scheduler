#!/usr/bin/env python3
"""Generate CRISP project presentation (PPTX + PDF)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT_PPTX = ROOT / "CRISP_Project_Presentation.pptx"
OUT_PDF = ROOT / "CRISP_Project_Presentation.pdf"

MAROON = RGBColor(0x7A, 0x1F, 0x2E)
INK = RGBColor(0x1C, 0x19, 0x16)
MUTED = RGBColor(0x73, 0x6B, 0x5E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BG = RGBColor(0xF8, 0xF7, 0xF4)

SLIDES = [
    {
        "type": "cover",
        "title": "CRISP",
        "subtitle": "Campus Recruitment Interview Scheduling Platform",
        "meta": "Darshan Sonawane · 23B1541\nIIT Bombay · IPT 2026–27",
    },
    {
        "type": "content",
        "action": "CRISP replaces manual timetabling with automated, conflict-free schedules in under one second",
        "bullets": [
            "Problem: placement cells juggle hundreds of students, company panels, and multi-round interviews on a single day",
            "Solution: upload a CSV → get per-student schedules + explicit conflict reports",
            "Result: 10/10 automated tests pass; deployable via Docker in one command",
        ],
    },
    {
        "type": "content",
        "action": "Manual scheduling breaks down when panel capacity and round order collide",
        "bullets": [
            "Students shortlisted across multiple companies — each with different durations and rounds",
            "Companies have limited interview panels (simultaneous capacity caps)",
            "Round 2 cannot start before Round 1 for the same company",
            "All interviews must fit a single-day slot window (e.g. 9 AM – 6 PM)",
        ],
    },
    {
        "type": "content",
        "action": "Four hard constraints define every valid schedule",
        "bullets": [
            "No student overlap — one interview at a time per student",
            "Panel capacity — at most N simultaneous interviews per company",
            "Round precedence — sequential rounds within the same company",
            "Slot window — every interview starts and ends within the day window",
        ],
    },
    {
        "type": "content",
        "action": "The system accepts structured CSV input and returns schedules plus conflict diagnostics",
        "bullets": [
            "Input: [students], [companies], [slot] CSV sections",
            "Output: student · company · round · start · end · panel",
            "On failure: structured conflict report (student, company, round, reason)",
            "No partial invalid output — unschedulable interviews are flagged explicitly",
        ],
    },
    {
        "type": "two_col",
        "action": "Six features cover the full assignment from algorithm to deployment",
        "left_title": "Core engine (Tasks 1–4)",
        "left": [
            "Earliest-fit greedy scheduler",
            "CLI for batch CSV processing",
            "Algorithm documentation + complexity analysis",
            "10 automated test cases (TC1–TC3 + edge cases)",
        ],
        "right_title": "Web application (Task 5)",
        "right": [
            "CSV upload with validation & error messages",
            "By-student, table, and timeline views",
            "Conflict dashboard",
            "CSV / PDF export · docker-compose deployment",
        ],
    },
    {
        "type": "content",
        "action": "A three-tier architecture separates UI, API, and scheduling logic",
        "bullets": [
            "Frontend — React + TypeScript + Vite (upload, views, export triggers)",
            "Backend — FastAPI (REST API, CSV parse, PDF generation)",
            "Scheduler — Python module (constraint checks, panel assignment, conflict detection)",
            "Deployment — Docker Compose (nginx frontend + uvicorn backend)",
        ],
    },
    {
        "type": "table",
        "action": "The tech stack prioritises clarity, testability, and fast local development",
        "headers": ["Layer", "Technologies", "Role"],
        "rows": [
            ["Algorithm", "Python 3.12", "Scheduling engine + CLI"],
            ["Backend", "FastAPI, Uvicorn, ReportLab", "API, validation, PDF export"],
            ["Frontend", "React, TypeScript, Vite", "Upload UI + schedule views"],
            ["Testing", "pytest (10 tests)", "Automated regression coverage"],
            ["DevOps", "Docker, docker-compose, nginx", "One-command deployment"],
        ],
    },
    {
        "type": "content",
        "action": "Earliest-fit greedy scheduling runs in O(N²·T·P) — fast enough for interactive use",
        "bullets": [
            "Tasks ordered by student load; rounds processed sequentially per company",
            "At each minute offset: check student free, assign lowest free panel",
            "Typical campus day (540 min, <500 interviews) completes in <1 second",
            "Trade-off: greedy vs ILP — chosen for speed, simplicity, and explicit failure modes",
        ],
    },
    {
        "type": "content",
        "action": "All 10 automated tests pass — covering scheduling, conflicts, and invalid input",
        "bullets": [
            "TC1 Basic scheduling · TC2 Panel limitation · TC3 Conflict detection",
            "Panel-capacity overflow · Duration exceeds slot · Round precedence",
            "Invalid CSV: missing fields, negative duration, end-before-start",
            "Example input: 6 interviews scheduled, 0 conflicts",
        ],
    },
    {
        "type": "contributions",
        "action": "Darshan Sonawane (23B1541) — sole contributor across the full stack",
        "items": [
            ("Algorithm & CLI", "Designed earliest-fit greedy scheduler; constraint propagation, panel assignment, conflict reporting; CLI + ALGORITHM.md"),
            ("Backend API", "FastAPI service: CSV upload, input validation, JSON/CSV/PDF export endpoints"),
            ("Frontend UI", "React app: upload flow, by-student/table/timeline views, conflict dashboard"),
            ("Testing & DevOps", "10 pytest cases, test_report.txt, docker-compose.yml, documentation, presentation"),
        ],
    },
    {
        "type": "closing",
        "action": "CRISP delivers a production-ready scheduling pipeline — not just an algorithm on paper",
        "bullets": [
            "Automates a real placement-cell workflow end to end",
            "Fails gracefully with readable conflict reports",
            "Deployable, tested, and documented for IPT submission",
        ],
        "closing": "Thank you · Questions?",
    },
]


def _set_slide_bg(slide, rgb: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb


def _add_textbox(slide, left, top, width, height, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = align
    return tf


def _add_bullets(tf, items, size=16, color=INK, level=0):
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = level
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.space_after = Pt(8)


def build_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    for spec in SLIDES:
        slide = prs.slides.add_slide(blank)
        _set_slide_bg(slide, BG)

        # Maroon top bar
        bar = slide.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, Inches(0.12))
        bar.fill.solid()
        bar.fill.fore_color.rgb = MAROON
        bar.line.fill.background()

        if spec["type"] == "cover":
            _add_textbox(slide, Inches(1), Inches(2.2), Inches(11), Inches(1.2), spec["title"], size=54, bold=True, color=MAROON)
            _add_textbox(slide, Inches(1), Inches(3.3), Inches(11), Inches(0.8), spec["subtitle"], size=24, color=INK)
            _add_textbox(slide, Inches(1), Inches(4.3), Inches(11), Inches(1), spec["meta"], size=16, color=MUTED)
            continue

        # Action title
        _add_textbox(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(1.1), spec["action"], size=22, bold=True, color=INK)

        if spec["type"] == "content":
            tf = _add_textbox(slide, Inches(0.9), Inches(1.75), Inches(11.5), Inches(5), "", size=16)
            _add_bullets(tf, spec["bullets"], size=17)

        elif spec["type"] == "two_col":
            y = Inches(1.85)
            for col, title_key, items_key, x in [
                ("left", "left_title", "left", Inches(0.7)),
                ("right", "right_title", "right", Inches(6.8)),
            ]:
                _add_textbox(slide, x, y, Inches(5.8), Inches(0.4), spec[title_key], size=14, bold=True, color=MAROON)
                tf = _add_textbox(slide, x, y + Inches(0.45), Inches(5.8), Inches(4.5), "", size=15)
                _add_bullets(tf, spec[items_key], size=15)

        elif spec["type"] == "table":
            rows = [spec["headers"]] + spec["rows"]
            table = slide.shapes.add_table(len(rows), 3, Inches(0.7), Inches(1.85), Inches(12), Inches(0.55 * len(rows))).table
            for r, row in enumerate(rows):
                for c, val in enumerate(row):
                    cell = table.cell(r, c)
                    cell.text = val
                    for p in cell.text_frame.paragraphs:
                        p.font.size = Pt(13 if r else 12)
                        p.font.bold = r == 0
                        p.font.color.rgb = WHITE if r == 0 else INK
                    if r == 0:
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = MAROON

        elif spec["type"] == "contributions":
            y = Inches(1.85)
            for title, desc in spec["items"]:
                _add_textbox(slide, Inches(0.8), y, Inches(11.5), Inches(0.35), title, size=15, bold=True, color=MAROON)
                tf = _add_textbox(slide, Inches(0.8), y + Inches(0.32), Inches(11.5), Inches(0.7), desc, size=14, color=INK)
                y += Inches(1.15)

        elif spec["type"] == "closing":
            tf = _add_textbox(slide, Inches(0.9), Inches(1.85), Inches(11.5), Inches(3.5), "", size=16)
            _add_bullets(tf, spec["bullets"], size=17)
            _add_textbox(slide, Inches(0.9), Inches(5.8), Inches(11), Inches(0.6), spec["closing"], size=28, bold=True, color=MAROON, align=PP_ALIGN.CENTER)

    prs.save(OUT_PPTX)


def build_pdf() -> None:
    page_w, page_h = landscape(A4)
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=landscape(A4),
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title="CRISP Project Presentation",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("T", parent=styles["Heading1"], fontSize=28, textColor=colors.HexColor("#7a1f2e"), spaceAfter=6)
    action_style = ParagraphStyle("A", parent=styles["Heading2"], fontSize=16, textColor=colors.HexColor("#1c1916"), spaceAfter=10, leading=20)
    body_style = ParagraphStyle("B", parent=styles["BodyText"], fontSize=11, textColor=colors.HexColor("#3d3830"), spaceAfter=6, leading=15)
    muted_style = ParagraphStyle("M", parent=body_style, fontSize=10, textColor=colors.HexColor("#736b5e"))

    story = []
    for i, spec in enumerate(SLIDES):
        if i:
            story.append(Spacer(1, 0.15 * inch))

        if spec["type"] == "cover":
            story.append(Paragraph(spec["title"], title_style))
            story.append(Paragraph(spec["subtitle"], action_style))
            story.append(Paragraph(spec["meta"].replace("\n", "<br/>"), muted_style))
            story.append(Spacer(1, 0.3 * inch))
            continue

        story.append(Paragraph(f"<b>{spec['action']}</b>", action_style))

        if spec["type"] in ("content", "closing"):
            for b in spec["bullets"]:
                story.append(Paragraph(f"• {b}", body_style))
            if spec["type"] == "closing":
                story.append(Spacer(1, 0.2 * inch))
                story.append(Paragraph(f"<b>{spec['closing']}</b>", title_style))

        elif spec["type"] == "two_col":
            data = [
                [Paragraph(f"<b>{spec['left_title']}</b>", body_style), Paragraph(f"<b>{spec['right_title']}</b>", body_style)],
            ]
            max_len = max(len(spec["left"]), len(spec["right"]))
            for j in range(max_len):
                l = f"• {spec['left'][j]}" if j < len(spec["left"]) else ""
                r = f"• {spec['right'][j]}" if j < len(spec["right"]) else ""
                data.append([Paragraph(l, body_style), Paragraph(r, body_style)])
            t = Table(data, colWidths=[3.8 * inch, 3.8 * inch])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e3e0d9"))]))
            story.append(t)

        elif spec["type"] == "table":
            data = [[Paragraph(f"<b>{h}</b>", body_style) for h in spec["headers"]]] + [
                [Paragraph(c, body_style) for c in row] for row in spec["rows"]
            ]
            t = Table(data, colWidths=[1.4 * inch, 2.4 * inch, 3.2 * inch])
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7a1f2e")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cfc7b8")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(t)

        elif spec["type"] == "contributions":
            for title, desc in spec["items"]:
                story.append(Paragraph(f"<b>{title}</b>", body_style))
                story.append(Paragraph(desc, muted_style))
                story.append(Spacer(1, 0.08 * inch))

        story.append(Spacer(1, 0.35 * inch))
        story.append(Paragraph(f"<font color='#a89f8e'>— Slide {i + 1} of {len(SLIDES)} —</font>", muted_style))

    doc.build(story)


if __name__ == "__main__":
    build_pptx()
    build_pdf()
    print(f"Created:\n  {OUT_PPTX}\n  {OUT_PDF}")
