export interface Interview {
  student_id: string;
  roll: string;
  company: string;
  round_num: number;
  start: string;
  end: string;
  panel: number;
}

export interface Conflict {
  student_id: string;
  roll: string;
  company: string;
  round_num: number;
  reason: string;
}

export interface ScheduleResponse {
  interviews: Interview[];
  conflicts: Conflict[];
}
