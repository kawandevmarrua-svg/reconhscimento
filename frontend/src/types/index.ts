// ─── Auth ─────────────────────────────────────────────────────────────────────

export interface User {
  id: string;
  name: string;
  email: string;
  role: "superadmin" | "admin" | "manager" | "viewer";
  company_id: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

// ─── Employee ─────────────────────────────────────────────────────────────────

export interface WorkSchedule {
  start: string;
  end: string;
  days: number[];
}

export interface Employee {
  id: string;
  company_id: string;
  name: string;
  email: string | null;
  badge_number: string | null;
  department: string | null;
  position: string | null;
  work_schedule: WorkSchedule | null;
  status: "active" | "inactive" | "suspended";
  photo_url: string | null;
  created_at: string;
  embedding_count: number;
}

export interface EmployeeListResponse {
  total: number;
  items: Employee[];
}

// ─── Attendance ───────────────────────────────────────────────────────────────

export interface AttendanceLog {
  id: string;
  employee_id: string;
  employee_name: string;
  company_id: string;
  camera_id: string | null;
  type: "entry" | "exit";
  confidence: number;
  snapshot_url: string | null;
  is_manual: boolean;
  notes: string | null;
  logged_at: string;
}

export interface AttendanceListResponse {
  total: number;
  items: AttendanceLog[];
}

export interface DashboardStats {
  total_employees: number;
  present_today: number;
  absent_today: number;
  late_today: number;
  entries_today: number;
  exits_today: number;
}

export interface HourlyAttendance {
  hour: number;
  count: number;
}

// ─── Recognition ─────────────────────────────────────────────────────────────

export interface RecognitionResult {
  recognized: boolean;
  employee_id: string | null;
  employee_name: string | null;
  department: string | null;
  confidence: number;
  attendance_logged: boolean;
  attendance_type: "entry" | "exit" | null;
  message: string;
}

// ─── WebSocket events ────────────────────────────────────────────────────────

export type WsEvent =
  | { event: "recognition"; data: RecognitionResult }
  | { event: "attendance"; data: AttendanceLog }
  | { event: "liveness"; data: LivenessStatus }
  | { event: "stats"; data: DashboardStats }
  | { event: "pong" }
  | { event: "error"; data: { message: string } };

export interface LivenessStatus {
  is_live: boolean;
  blink_detected: boolean;
  movement_detected: boolean;
  score: number;
  message: string;
  face_detected?: boolean;
  ear?: number;
  blink_count?: number;
}

// ─── Camera ───────────────────────────────────────────────────────────────────

export interface Camera {
  id: string;
  company_id: string;
  name: string;
  location: string | null;
  stream_url: string | null;
  status: "active" | "inactive" | "error";
}
