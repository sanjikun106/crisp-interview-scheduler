import { useCallback, useMemo, useRef, useState } from "react";
import type { Conflict, Interview, ScheduleResponse } from "./types";
import "./App.css";

const API = import.meta.env.VITE_API_URL ?? "";

const COMPANY_COLORS = ["#7a1f2e", "#2c4a6e", "#3d5a40", "#8b5a2b", "#4a3f55", "#1e4f5a"];

function timeToMinutes(t: string): number {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
}

function formatClock(t: string): string {
  const [h, m] = t.split(":").map(Number);
  const suffix = h >= 12 ? "PM" : "AM";
  const hour = h % 12 || 12;
  return `${hour}:${String(m).padStart(2, "0")} ${suffix}`;
}

function companyColor(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  return COMPANY_COLORS[Math.abs(hash) % COMPANY_COLORS.length];
}

function StudentSchedule({ interviews }: { interviews: Interview[] }) {
  const byStudent = useMemo(() => {
    const map = new Map<string, Interview[]>();
    for (const iv of interviews) {
      const list = map.get(iv.student_id) ?? [];
      list.push(iv);
      map.set(iv.student_id, list);
    }
    return [...map.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([id, items]) => ({
        id,
        roll: items[0]?.roll ?? "",
        items: [...items].sort((a, b) => timeToMinutes(a.start) - timeToMinutes(b.start)),
      }));
  }, [interviews]);

  return (
    <div className="student-list">
      {byStudent.map(({ id, roll, items }) => (
        <article key={id} className="student-card">
          <header className="student-head">
            <div>
              <h3 className="student-name">{id}</h3>
              <p className="student-roll">Roll no. {roll}</p>
            </div>
            <span className="student-count">{items.length} interview{items.length !== 1 ? "s" : ""}</span>
          </header>
          <ol className="interview-list">
            {items.map((iv, i) => (
              <li key={i} className="interview-item">
                <span className="time-range mono">
                  {formatClock(iv.start)} – {formatClock(iv.end)}
                </span>
                <span className="company-dot" style={{ background: companyColor(iv.company) }} />
                <span className="interview-company">{iv.company}</span>
                <span className="interview-meta">
                  Round {iv.round_num} · Panel {iv.panel}
                </span>
              </li>
            ))}
          </ol>
        </article>
      ))}
    </div>
  );
}

function Timeline({ interviews }: { interviews: Interview[] }) {
  const minStart = Math.min(...interviews.map((i) => timeToMinutes(i.start)));
  const maxEnd = Math.max(...interviews.map((i) => timeToMinutes(i.end)));
  const span = Math.max(maxEnd - minStart, 60);

  const byStudent = useMemo(() => {
    const map = new Map<string, Interview[]>();
    for (const iv of interviews) {
      const list = map.get(iv.student_id) ?? [];
      list.push(iv);
      map.set(iv.student_id, list);
    }
    return [...map.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [interviews]);

  const ticks: number[] = [];
  for (let t = minStart; t <= maxEnd; t += 30) ticks.push(t);

  const companies = [...new Set(interviews.map((i) => i.company))];

  return (
    <>
      <div className="legend">
        {companies.map((name) => (
          <span key={name} className="legend-item">
            <span className="legend-dot" style={{ background: companyColor(name) }} />
            {name}
          </span>
        ))}
      </div>
      <div className="timetable">
        <div className="timetable-ruler">
          <div className="timetable-corner">Student</div>
          <div className="timetable-scale">
            {ticks.map((t) => (
              <span key={t} className="scale-mark" style={{ left: `${((t - minStart) / span) * 100}%` }}>
                {formatClock(`${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`)}
              </span>
            ))}
          </div>
        </div>
        {byStudent.map(([studentId, items]) => (
          <div key={studentId} className="timetable-row">
            <div className="row-meta">
              <span className="row-id">{studentId}</span>
              <span className="row-roll mono">{items[0]?.roll}</span>
            </div>
            <div className="row-track">
              {items.map((iv, idx) => {
                const left = ((timeToMinutes(iv.start) - minStart) / span) * 100;
                const width = ((timeToMinutes(iv.end) - timeToMinutes(iv.start)) / span) * 100;
                const color = companyColor(iv.company);
                return (
                  <div
                    key={`${iv.company}-${iv.round_num}-${idx}`}
                    className="slot-block"
                    style={{
                      left: `${left}%`,
                      width: `${Math.max(width, 4)}%`,
                      background: color,
                    }}
                    title={`${iv.company}, Round ${iv.round_num}, Panel ${iv.panel}`}
                  >
                    <span className="slot-label">{iv.company}</span>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}

function ScheduleTable({ interviews }: { interviews: Interview[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Student</th>
            <th>Roll</th>
            <th>Company</th>
            <th>Round</th>
            <th>Start</th>
            <th>End</th>
            <th>Panel</th>
          </tr>
        </thead>
        <tbody>
          {interviews.map((iv, i) => (
            <tr key={i}>
              <td>{iv.student_id}</td>
              <td className="mono">{iv.roll}</td>
              <td>
                <span className="table-company">
                  <span className="legend-dot" style={{ background: companyColor(iv.company) }} />
                  {iv.company}
                </span>
              </td>
              <td>{iv.round_num}</td>
              <td className="mono">{formatClock(iv.start)}</td>
              <td className="mono">{formatClock(iv.end)}</td>
              <td>{iv.panel}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ConflictPanel({ conflicts }: { conflicts: Conflict[] }) {
  if (!conflicts.length) {
    return (
      <div className="notice ok">
        <strong>All clear</strong>
        <p>Every interview was scheduled without conflicts.</p>
      </div>
    );
  }

  return (
    <div className="conflict-list">
      {conflicts.map((c, i) => (
        <div key={i} className="conflict-item">
          <p className="conflict-who">
            <strong>{c.student_id}</strong> (Roll {c.roll}) · {c.company} · Round {c.round_num}
          </p>
          <p className="conflict-why">{c.reason}</p>
        </div>
      ))}
    </div>
  );
}

export default function App() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<ScheduleResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const [view, setView] = useState<"students" | "table" | "timeline">("students");

  const upload = useCallback(async (file: File) => {
    setLoading(true);
    setError(null);
    setFileName(file.name);
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch(`${API}/api/schedule/upload`, { method: "POST", body: form });
      const body = await res.json();
      if (!res.ok) throw new Error(body.detail ?? "Upload failed");
      setResult(body);
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadSample = useCallback(
    async (name: string) => {
      setLoading(true);
      setError(null);
      setFileName(name);
      try {
        const res = await fetch(`/${name}`);
        const text = await res.text();
        await upload(new File([new Blob([text], { type: "text/csv" })], name, { type: "text/csv" }));
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load sample");
        setLoading(false);
      }
    },
    [upload]
  );

  const downloadCsv = () => {
    if (!result) return;
    const header = "student_id,roll,company,round,start,end,panel\n";
    const rows = result.interviews
      .map((i) => `${i.student_id},${i.roll},${i.company},${i.round_num},${i.start},${i.end},${i.panel}`)
      .join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([header + rows], { type: "text/csv" }));
    a.download = "schedule.csv";
    a.click();
  };

  const downloadPdf = async () => {
    if (!result || !fileName) return;
    setError(null);
    try {
      const csvRes = await fetch(`/${fileName}`);
      const parsed = parseCsvForExport(await csvRes.text());
      const res = await fetch(`${API}/api/export/pdf`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      if (!res.ok) {
        const body = await res.json();
        throw new Error(body.detail ?? "PDF export failed");
      }
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await res.blob());
      a.download = "schedule.pdf";
      a.click();
    } catch (e) {
      setError(e instanceof Error ? e.message : "PDF export failed");
    }
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div>
            <p className="eyebrow">IIT Bombay · IPT 2026–27</p>
            <h1>CRISP Interview Scheduler</h1>
            <p className="subtitle">Upload a CSV to generate conflict-free interview timetables.</p>
          </div>
        </div>
      </header>

      <main className="main">
        <section className="section">
          <div className="step-label">Step 1 · Upload data</div>
          <div className="upload-bar">
            <button className="btn primary" onClick={() => fileRef.current?.click()} disabled={loading}>
              {loading ? "Scheduling…" : "Choose CSV file"}
            </button>
            <button className="btn secondary" onClick={() => loadSample("sample_input.csv")} disabled={loading}>
              Try example
            </button>
            <button className="btn secondary" onClick={() => loadSample("sample_conflict.csv")} disabled={loading}>
              Try conflict case
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".csv"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) upload(f);
              }}
            />
          </div>
          <p className="help-text">
            Your CSV needs three sections: <code>[students]</code>, <code>[companies]</code>, and <code>[slot]</code>.
          </p>
          {fileName && <p className="file-tag">Loaded: {fileName}</p>}
          {error && <div className="notice error">{error}</div>}
        </section>

        {!result ? (
          <section className="section placeholder">
            <div className="step-label">Step 2 · View schedule</div>
            <p className="placeholder-text">Your schedule will appear here after you upload a file.</p>
          </section>
        ) : (
          <>
            <section className="section">
              <div className="step-label">Step 2 · Results</div>
              <div className="result-bar">
                <div className="result-stat">
                  <span className="result-num">{result.interviews.length}</span>
                  <span className="result-label">Interviews scheduled</span>
                </div>
                <div className="result-stat">
                  <span className={`result-num ${result.conflicts.length ? "warn" : ""}`}>
                    {result.conflicts.length}
                  </span>
                  <span className="result-label">Conflicts found</span>
                </div>
                <div className="result-actions">
                  <button className="btn secondary" onClick={downloadCsv}>Export CSV</button>
                  <button className="btn secondary" onClick={downloadPdf}>Export PDF</button>
                </div>
              </div>
            </section>

            <section className="section">
              <div className="section-top">
                <div>
                  <div className="step-label">Step 3 · Interview schedule</div>
                  <p className="section-desc">Pick the view that’s easiest for you.</p>
                </div>
                <div className="tabs">
                  <button className={view === "students" ? "tab on" : "tab"} onClick={() => setView("students")}>
                    By student
                  </button>
                  <button className={view === "table" ? "tab on" : "tab"} onClick={() => setView("table")}>
                    Full table
                  </button>
                  <button className={view === "timeline" ? "tab on" : "tab"} onClick={() => setView("timeline")}>
                    Timeline
                  </button>
                </div>
              </div>

              {view === "students" && <StudentSchedule interviews={result.interviews} />}
              {view === "table" && <ScheduleTable interviews={result.interviews} />}
              {view === "timeline" && <Timeline interviews={result.interviews} />}
            </section>

            <section className="section">
              <div className="step-label">Step 4 · Conflicts</div>
              <p className="section-desc">Interviews that could not be placed in the available time window.</p>
              <ConflictPanel conflicts={result.conflicts} />
            </section>
          </>
        )}
      </main>
    </div>
  );
}

function parseCsvForExport(content: string) {
  const lines = content.split(/\r?\n/);
  let section = "";
  const students: { student_id: string; roll: string; companies: string[] }[] = [];
  const companies: { name: string; duration_min: number; rounds: number; panels: number }[] = [];
  let slot = { start: "09:00", end: "18:00" };
  let transition_gap_min = 0;

  for (const line of lines) {
    if (!line.trim()) continue;
    if (line.startsWith("[") && line.endsWith("]")) {
      section = line.slice(1, -1).toLowerCase();
      continue;
    }
    const parts = line.split(",").map((p) => p.trim().replace(/^"|"$/g, ""));
    if (section === "students" && parts[0] !== "student_id") {
      students.push({ student_id: parts[0], roll: parts[1], companies: parts[2].split(",").map((c) => c.trim()) });
    } else if (section === "companies" && parts[0] !== "name") {
      companies.push({ name: parts[0], duration_min: Number(parts[1]), rounds: Number(parts[2]), panels: Number(parts[3]) });
    } else if (section === "slot" && parts[0] !== "start") {
      slot = { start: parts[0], end: parts[1] };
    } else if (section === "settings" && parts[0] !== "transition_gap_min") {
      transition_gap_min = Number(parts[0]);
    }
  }
  return { students, companies, slot, transition_gap_min };
}
