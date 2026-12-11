import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChatSidebar } from "./ChatSidebar";

vi.mock("@/lib/api", () => ({
  api: {
    chatHistory: vi.fn().mockResolvedValue([
      { id: 1, role: "user", content: "Earlier question", created_at: "2026-12-11T10:00:00" },
      { id: 2, role: "assistant", content: "Earlier answer", created_at: "2026-12-11T10:00:01" },
    ]),
    aiChat: vi.fn().mockResolvedValue({ reply: "Capacity looks fine." }),
  },
}));

describe("ChatSidebar", () => {
  it("loads conversation history when opened", async () => {
    render(<ChatSidebar open={true} onClose={() => {}} />);
    expect(await screen.findByText("Earlier question")).toBeInTheDocument();
    expect(screen.getByText("Earlier answer")).toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "AI assistant" })).toBeInTheDocument();
  });

  it("sends a message and shows the reply", async () => {
    render(<ChatSidebar open={true} onClose={() => {}} />);
    const input = await screen.findByLabelText("Message");
    await userEvent.type(input, "Who has capacity?");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Who has capacity?")).toBeInTheDocument();
    expect(await screen.findByText("Capacity looks fine.")).toBeInTheDocument();
    expect(input).toHaveValue("");
  });

  it("renders nothing while closed", () => {
    const { container } = render(<ChatSidebar open={false} onClose={() => {}} />);
    expect(container.querySelector(".chat-panel")).toBeNull();
  });
});
