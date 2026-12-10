import { Employee, LeaveRequest, OrgUnit, Task } from "./types";

export const org = {
  name: "Northwind Labs",
  timezone: "UTC",
  aiMode: "recommendation" as const,
};

export const units: OrgUnit[] = [
  { id: "org", name: "Northwind Labs", type: "organization", parentId: null },
  { id: "eng", name: "Engineering", type: "department", parentId: "org" },
  { id: "ops", name: "Operations", type: "department", parentId: "org" },
  { id: "platform", name: "Platform Team", type: "team", parentId: "eng" },
  { id: "product", name: "Product Team", type: "team", parentId: "eng" },
  { id: "support", name: "Support Team", type: "team", parentId: "ops" },
];

export const employees: Employee[] = [
  { id: "e1", name: "Avery Morgan", email: "avery@northwind.example", title: "Engineering Manager", role: "department_manager", unitId: "eng", skills: ["leadership", "backend"], hours: "09:00-17:00", timezone: "UTC", availability: "available", workload: 62 },
  { id: "e2", name: "Jordan Lee", email: "jordan@northwind.example", title: "Platform Engineer", role: "employee", unitId: "platform", skills: ["python", "fastapi", "sql"], hours: "09:00-17:00", timezone: "UTC", availability: "busy", workload: 85 },
  { id: "e3", name: "Sam Patel", email: "sam@northwind.example", title: "Frontend Engineer", role: "employee", unitId: "product", skills: ["react", "typescript", "ui"], hours: "10:00-18:00", timezone: "UTC", availability: "available", workload: 45 },
  { id: "e4", name: "Riley Chen", email: "riley@northwind.example", title: "Team Lead", role: "team_leader", unitId: "platform", skills: ["python", "devops", "leadership"], hours: "08:00-16:00", timezone: "UTC", availability: "offline", workload: 55 },
  { id: "e5", name: "Casey Brooks", email: "casey@northwind.example", title: "Support Specialist", role: "employee", unitId: "support", skills: ["support", "communication"], hours: "09:00-17:00", timezone: "UTC", availability: "on_leave", workload: 20 },
];

export const tasks: Task[] = [
  { id: "t1", title: "Set up employee onboarding flow", description: "Create invite and onboarding steps for new hires.", requiredSkills: ["typescript", "ui"], effortHours: 6, priority: "high", deadline: "2026-12-15", status: "in_progress", assigneeId: "e3", creator: "Avery Morgan" },
  { id: "t2", title: "Design task assignment API", description: "Define endpoints for task CRUD and assignment.", requiredSkills: ["python", "fastapi"], effortHours: 8, priority: "urgent", deadline: "2026-12-14", status: "assigned", assigneeId: "e2", creator: "Avery Morgan" },
  { id: "t3", title: "Add workload summary report", description: "Summarize team capacity for managers.", requiredSkills: ["python", "sql"], effortHours: 5, priority: "medium", deadline: "2026-12-18", status: "assigned", assigneeId: "e4", creator: "Avery Morgan" },
  { id: "t4", title: "Update support rota", description: "Adjust rota to cover leave period.", requiredSkills: ["support"], effortHours: 2, priority: "low", deadline: "2026-12-13", status: "blocked", assigneeId: "e5", creator: "Avery Morgan" },
  { id: "t5", title: "Prepare Q4 staffing review", description: "Review capacity and open roles.", requiredSkills: ["leadership"], effortHours: 3, priority: "medium", deadline: "2026-12-20", status: "completed", assigneeId: "e1", creator: "Avery Morgan" },
];

export const leaveRequests: LeaveRequest[] = [
  { id: "l1", employeeId: "e5", startDate: "2026-12-10", endDate: "2026-12-13", status: "approved", reason: "Personal leave" },
  { id: "l2", employeeId: "e3", startDate: "2026-12-19", endDate: "2026-12-20", status: "pending", reason: "Appointment" },
];

export function getEmployee(id: string | null) {
  return employees.find((e) => e.id === id);
}

export function getUnit(id: string) {
  return units.find((u) => u.id === id);
}

export function unitChildren(parentId: string | null) {
  return units.filter((u) => u.parentId === parentId);
}
