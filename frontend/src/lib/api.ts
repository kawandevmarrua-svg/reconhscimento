import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import Cookies from "js-cookie";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  timeout: 30000,
});

// ── Request interceptor: attach JWT ──────────────────────────────────────────
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = Cookies.get("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: handle 401 ─────────────────────────────────────────
api.interceptors.response.use(
  (res) => res,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      Cookies.remove("access_token");
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  login: (email: string, password: string) =>
    api.post("/auth/login", { email, password }),
  me: () => api.get("/auth/me"),
  register: (data: { name: string; email: string; password: string; role: string }) =>
    api.post("/auth/register", data),
};

// ─── Employees ────────────────────────────────────────────────────────────────

export const employeesApi = {
  list: (params?: { search?: string; status?: string; department?: string; skip?: number; limit?: number }) =>
    api.get("/employees", { params }),
  get: (id: string) => api.get(`/employees/${id}`),
  create: (data: object) => api.post("/employees", data),
  update: (id: string, data: object) => api.patch(`/employees/${id}`, data),
  delete: (id: string) => api.delete(`/employees/${id}`),
  uploadPhotos: (id: string, files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return api.post(`/employees/${id}/photos`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  deleteEmbeddings: (id: string) => api.delete(`/employees/${id}/embeddings`),
};

// ─── Attendance ───────────────────────────────────────────────────────────────

export const attendanceApi = {
  stats: () => api.get("/attendance/stats"),
  list: (params?: {
    employee_id?: string;
    start_date?: string;
    end_date?: string;
    type?: string;
    skip?: number;
    limit?: number;
  }) => api.get("/attendance", { params }),
  hourly: () => api.get("/attendance/hourly"),
  manual: (data: { employee_id: string; type: string; notes?: string }) =>
    api.post("/attendance/manual", data),
};

// ─── Reports ─────────────────────────────────────────────────────────────────

export const reportsApi = {
  excel: (params: { start_date: string; end_date: string; employee_id?: string }) =>
    api.get("/reports/excel", { params, responseType: "blob" }),
  pdf: (params: { start_date: string; end_date: string; employee_id?: string }) =>
    api.get("/reports/pdf", { params, responseType: "blob" }),
};

// ─── Cameras ─────────────────────────────────────────────────────────────────

export const camerasApi = {
  list: () => api.get("/cameras"),
  create: (data: object) => api.post("/cameras", data),
  delete: (id: string) => api.delete(`/cameras/${id}`),
};
