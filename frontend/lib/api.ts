export type ApiError = { detail?: string };
export type Me = { user: { id: number; name: string; email: string }; role: string | null; organization_id: number | null };

export class ApiRequestError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
    this.name = "ApiRequestError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    credentials: "include",
  });
  if (!res.ok) {
    let msg = "Request failed";
    try {
      const data = (await res.json()) as ApiError;
      msg = data.detail || msg;
    } catch {}
    throw new ApiRequestError(msg, res.status);
  }
  return (await res.json()) as T;
}

export type Member = { id: number; name: string; email: string; role: string };
export type Org = { id: number; name: string; timezone: string };
export type Unit = { id: number; name: string; type: string; parent_id: number | null; manager_user_id?: number | null };
export type Task = { id: number; title: string; description?: string | null; required_skills_json?: string | null; effort_hours?: number | null; priority: "low"|"medium"|"high"|"urgent"; deadline?: string | null; status: "assigned"|"in_progress"|"blocked"|"completed"; assignee_user_id?: number | null; created_by_user_id: number };
export type Leave = { id: number; user_id: number; start_date: string; end_date: string; status: "pending"|"approved"|"rejected"; reason?: string | null; user_name?: string; user_email?: string };
export type AvailabilityRow = { user_id: number; name: string; email: string; role: string; presence_status: string; schedule_status: string; open_tasks: number; workload_percent: number; pending_leave: number; timezone: string; work_hours_start?: string|null; work_hours_end?: string|null; title?: string|null };
export type AIPolicy = { mode: "off" | "recommendation" | "automatic"; auto_assign_enabled: boolean; config: Record<string, unknown> };
export type Profile = { id: number; organization_id: number; user_id: number; org_unit_id: number|null; title: string|null; work_email: string|null; timezone: string; work_hours_start: string|null; work_hours_end: string|null; presence_status: "online"|"offline" };
export type ChatMessage = { id: number; role: "user" | "assistant"; content: string; created_at: string };

export const api = {
  register: (body: { organization_name: string; admin_name: string; email: string; password: string; timezone?: string }) =>
    request("/api/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),
  me: () => request<Me>("/api/auth/me"),
  acceptInvite: (body: { token: string; name: string; password: string }) =>
    request("/api/auth/invitations/accept", { method: "POST", body: JSON.stringify(body) }),
  invite: (body: { email: string; role: string }) =>
    request<{ token: string; email: string; role: string }>("/api/auth/invitations", { method: "POST", body: JSON.stringify(body) }),
  members: () => request<Member[]>("/api/org/members"),
  org: () => request<Org>("/api/org/current"),
  updateOrg: (body: { name: string; timezone: string }) => request<{ ok: boolean }>("/api/org/current", { method: "PATCH", body: JSON.stringify(body) }),
  units: () => request<Unit[]>("/api/units"),
  createUnit: (body: { name: string; type: string; parent_id: number | null }) => request<Unit>("/api/units", { method: "POST", body: JSON.stringify(body) }),
  updateUnit: (id: number, body: { manager_user_id: number | null }) =>
    request<Unit>(`/api/units/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  aiPolicy: () => request<AIPolicy>("/api/org/ai-policy"),
  updateAIPolicy: (body: { mode: "off"|"recommendation"|"automatic"; auto_assign_enabled: boolean; config: Record<string, unknown> }) =>
    request<{ ok: boolean }>("/api/org/ai-policy", { method: "PATCH", body: JSON.stringify(body) }),
  tasks: () => request<Task[]>("/api/tasks"),
  createTask: (body: { title: string; description?: string; required_skills: string[]; effort_hours?: number; priority: string; deadline?: string; assignee_user_id?: number | null }) =>
    request<Task>("/api/tasks", { method: "POST", body: JSON.stringify(body) }),
  updateTaskStatus: (id: number, body: { status: string; note?: string }) => request<Task>(`/api/tasks/${id}/status`, { method: "POST", body: JSON.stringify(body) }),
  assignTask: (id: number, assignee_user_id: number | null) =>
    request<Task>(`/api/tasks/${id}/assign`, { method: "POST", body: JSON.stringify({ assignee_user_id }) }),
  leave: () => request<Leave[]>("/api/leave"),
  createLeave: (body: { start_date: string; end_date: string; reason?: string }) => request<Leave>("/api/leave", { method: "POST", body: JSON.stringify(body) }),
  decideLeave: (id: number, body: { status: "approved"|"rejected" }) => request<Leave>(`/api/leave/${id}/decision`, { method: "POST", body: JSON.stringify(body) }),
  availability: () => request<AvailabilityRow[]>("/api/availability/summary"),
  aiRecommend: (body: { task_id: number; mode: "recommendation" | "automatic" }) =>
    request<{ recommendation_id: number; task_id: number; recommended_user_id: number | null; explanation: string; confidence?: number; needs_human_review: boolean; applied: boolean; candidates: any[] }>("/api/ai/recommend", { method: "POST", body: JSON.stringify(body) }),
  aiHealth: () => request<{ ok: boolean; model: string; answer: string }>("/api/ai/health"),
  aiChat: (body: { message: string; task_id?: number }) =>
    request<{ reply: string }>("/api/ai/chat", { method: "POST", body: JSON.stringify(body) }),
  chatHistory: () => request<ChatMessage[]>("/api/ai/chat/history"),
  myProfile: () => request<{ profile: Profile|null; skills: string[] }>("/api/me/profile"),
  updateMyProfile: (body: { title?: string; org_unit_id?: number|null; timezone: string; work_hours_start?: string|null; work_hours_end?: string|null; skills: string[]; presence_status: "online"|"offline" }) =>
    request<{ ok: boolean }>("/api/me/profile", { method: "PUT", body: JSON.stringify(body) }),
};
