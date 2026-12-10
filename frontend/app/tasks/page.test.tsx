import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import TasksPage from "./page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/tasks",
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}));

vi.mock("@/lib/api", () => ({
  api: {
    me: vi.fn().mockResolvedValue({ user: { id: 1, name: "Avery Morgan", email: "avery@example.com" }, role: "admin", organization_id: 1 }),
    tasks: vi.fn().mockResolvedValue([]),
    members: vi.fn().mockResolvedValue([]),
    createTask: vi.fn(),
    updateTaskStatus: vi.fn(),
    logout: vi.fn(),
  },
}));

describe("TasksPage", () => {
  it("renders task board columns and create form", async () => {
    render(<TasksPage />);
    expect(await screen.findByRole("heading", { name: "Tasks" })).toBeInTheDocument();
    expect(screen.getByText("Assigned")).toBeInTheDocument();
    expect(screen.getByText("In progress")).toBeInTheDocument();
    expect(screen.getByLabelText("Title")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create task" })).toBeInTheDocument();
  });
});
