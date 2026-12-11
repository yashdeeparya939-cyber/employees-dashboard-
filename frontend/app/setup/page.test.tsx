import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import SetupPage from "./page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/setup",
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
      org: vi.fn().mockResolvedValue({ id: 1, name: "Northwind Labs", timezone: "UTC" }),
      updateOrg: vi.fn(),
      units: vi.fn().mockResolvedValue([]),
      members: vi.fn().mockResolvedValue([]),
      aiPolicy: vi.fn().mockResolvedValue({ mode: "recommendation", auto_assign_enabled: false, config: {} }),
      updateAIPolicy: vi.fn(),
      createUnit: vi.fn(),
      updateUnit: vi.fn(),
      logout: vi.fn(),
    },
  };
});

describe("SetupPage", () => {
  it("renders organization setup controls", async () => {
    render(<SetupPage />);
    expect(await screen.findByRole("heading", { name: "Organization setup" })).toBeInTheDocument();
    expect(screen.getByLabelText("Organization name")).toBeInTheDocument();
    expect(screen.getByLabelText("Assignment mode")).toBeInTheDocument();
    expect(screen.getByText("Organization structure")).toBeInTheDocument();
  });
});
