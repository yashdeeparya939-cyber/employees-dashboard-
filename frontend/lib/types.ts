export type Role = "owner" | "admin" | "department_manager" | "team_leader" | "employee";

export type TaskStatus = "assigned" | "in_progress" | "blocked" | "completed";
export type TaskPriority = "low" | "medium" | "high" | "urgent";
export type Availability = "available" | "busy" | "offline" | "on_leave";
export type LeaveStatus = "pending" | "approved" | "rejected";

export interface OrgUnit {
  id: string;
  name: string;
  type: "organization" | "department" | "team" | "custom";
  parentId: string | null;
}

export interface Employee {
  id: string;
  name: string;
  email: string;
  title: string;
  role: Role;
  unitId: string;
  skills: string[];
  hours: string;
  timezone: string;
  availability: Availability;
  workload: number; // 0-100
}

export interface Task {
  id: string;
  title: string;
  description: string;
  requiredSkills: string[];
  effortHours: number;
  priority: TaskPriority;
  deadline: string;
  status: TaskStatus;
  assigneeId: string | null;
  creator: string;
}

export interface LeaveRequest {
  id: string;
  employeeId: string;
  startDate: string;
  endDate: string;
  status: LeaveStatus;
  reason?: string;
}
