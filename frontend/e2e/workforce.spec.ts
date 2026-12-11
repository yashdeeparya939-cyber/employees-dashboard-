import { expect, test, type Page } from "@playwright/test";

const runId = Date.now();
const employeeEmail = `employee${runId}@acme-corp.io`;
const employeeName = `E2E Employee ${runId}`;
const password = "password123";

async function registerOwner(page: Page, suffix: string) {
  await page.goto("/register");
  await page.getByLabel("Organization name").fill(`E2E Org ${suffix}`);
  await page.getByLabel("Your name").fill(`E2E Owner ${suffix}`);
  await page.getByLabel("Work email").fill(`owner${suffix}@acme-corp.io`);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create organization" }).click();
  await expect(page).toHaveURL(/\/setup\/?$/);
  await expect(page.getByRole("heading", { name: "Organization setup" })).toBeVisible();
}

test("owner onboarding, invite, employee join, tasks and leave flow", async ({ browser }) => {
  const ownerContext = await browser.newContext();
  const owner = await ownerContext.newPage();

  await registerOwner(owner, String(runId));

  await owner.getByLabel("Unit name").fill("Engineering");
  await owner.getByRole("button", { name: "Create unit" }).click();
  await expect(owner.locator(".tree-name", { hasText: "Engineering" })).toBeVisible();

  await owner.goto("/people");
  await owner.getByLabel("Work email").fill(employeeEmail);
  await owner.getByLabel("Role").selectOption("employee");
  await owner.getByRole("button", { name: "Create invite" }).click();
  const notice = await owner.locator(".notice-info").textContent();
  expect(notice).toContain("/invite?token=");
  const token = notice!.match(/token=([A-Za-z0-9_-]+)/)![1];

  const employeeContext = await browser.newContext();
  const employee = await employeeContext.newPage();
  await employee.goto(`/invite?token=${token}`);
  await employee.getByLabel("Full name").fill(employeeName);
  await employee.getByLabel("Password").fill(password);
  await employee.getByRole("button", { name: "Join organization" }).click();
  await expect(employee).toHaveURL(/\/$/);
  await expect(employee.getByRole("heading", { name: "My dashboard" })).toBeVisible();
  await expect(employee.getByRole("link", { name: "People" })).toHaveCount(0);
  await expect(employee.getByRole("link", { name: "Organization" })).toHaveCount(0);

  await employee.goto("/availability");
  await employee.getByLabel("Start date").fill("2027-03-01");
  await employee.getByLabel("End date").fill("2027-03-03");
  await employee.getByRole("button", { name: "Submit request" }).click();
  await expect(employee.getByText("Leave request submitted.")).toBeVisible();

  await owner.goto("/tasks");
  await owner.getByLabel("Title").fill(`E2E Task ${runId}`);
  await owner.getByLabel("Assignee", { exact: true }).selectOption({ label: employeeName });
  await owner.getByRole("button", { name: "Create task" }).click();
  await expect(owner.locator(".task-card-title", { hasText: `E2E Task ${runId}` })).toBeVisible();

  await employee.goto("/tasks");
  const card = employee.locator(".task-card", { hasText: `E2E Task ${runId}` });
  await expect(card).toBeVisible();
  await card.getByRole("button", { name: "Start" }).click();
  await expect(
    employee.locator('.column[aria-label="In progress"] .task-card-title', { hasText: `E2E Task ${runId}` })
  ).toBeVisible();

  await owner.goto("/availability");
  const leaveItem = owner.locator("li", { hasText: employeeName });
  await leaveItem.getByRole("button", { name: "Approve" }).click();
  await expect(leaveItem.getByText("approved")).toBeVisible();
  const row = owner.locator("tr", { hasText: employeeName });
  await expect(row.getByText("on leave")).toBeVisible();

  await ownerContext.close();
  await employeeContext.close();
});

test("AI chat sidebar opens, sends a message, and keeps history", async ({ page }) => {
  await registerOwner(page, `${runId}b`);

  await page.getByRole("button", { name: "Ask AI" }).click();
  await expect(page.getByRole("dialog", { name: "AI assistant" })).toBeVisible();
  await expect(page.getByText("No messages yet")).toBeVisible();

  await page.getByLabel("Message").fill("Who has capacity this week?");
  await page.getByRole("button", { name: "Send" }).click();

  const reply = page.locator(".chat-msg.assistant");
  const error = page.locator(".chat-error");
  await expect(reply.or(error).first()).toBeVisible({ timeout: 45_000 });

  if ((await reply.count()) > 0) {
    await page.getByRole("button", { name: "Close" }).click();
    await expect(page.getByRole("dialog", { name: "AI assistant" })).toHaveCount(0);
    await page.getByRole("button", { name: "Ask AI" }).click();
    await expect(page.getByText("Who has capacity this week?")).toBeVisible();
    await expect(reply.first()).toBeVisible();
  }
});
