import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import DashboardPage from "./page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}));

vi.mock("@/lib/api", () => {
  class ApiRequestError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.status = status;
    }
  }
  return {
    ApiRequestError,
    api: {
      me: vi.fn().mockResolvedValue({ user: { id: 1, name: "Avery Morgan", email: "avery@example.com" }, role: "admin", organization_id: 1 }),
      tasks: vi.fn().mockResolvedValue([
        { id: 1, title: "Set up employee onboarding flow", status: "in_progress", priority: "high", deadline: "2026-12-15", effort_hours: 6, assignee_user_id: 2, created_by_user_id: 1 },
      ]),
      leave: vi.fn().mockResolvedValue([{ id: 1, user_id: 2, start_date: "2026-12-19", end_date: "2026-12-20", status: "pending", user_name: "Sam Patel" }]),
      members: vi.fn().mockResolvedValue([{ id: 2, name: "Jordan Lee", email: "jordan@example.com", role: "employee" }]),
      availability: vi.fn().mockResolvedValue([{ user_id: 2, name: "Jordan Lee", email: "jordan@example.com", role: "employee", presence_status: "online", schedule_status: "busy", open_tasks: 2, workload_percent: 85, pending_leave: 0, timezone: "UTC", title: "Platform Engineer" }]),
      logout: vi.fn(),
    },
  };
});

describe("DashboardPage", () => {
  it("renders manager dashboard and key sections", async () => {
    render(<DashboardPage />);
    expect(await screen.findByRole("heading", { name: "Manager dashboard" })).toBeInTheDocument();
    expect(screen.getByText("Task overview")).toBeInTheDocument();
    expect(screen.getByText("Team workload")).toBeInTheDocument();
    expect(screen.getByText("Pending leave requests")).toBeInTheDocument();
    expect(screen.getByText("AI assignment")).toBeInTheDocument();
  });

  it("shows task and people data", async () => {
    render(<DashboardPage />);
    expect(await screen.findByText("Set up employee onboarding flow")).toBeInTheDocument();
    expect(screen.getAllByText("Jordan Lee").length).toBeGreaterThan(0);
  });
});
