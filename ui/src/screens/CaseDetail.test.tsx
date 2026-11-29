import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { API, CASE, mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { CaseDetail } from "./CaseDetail";

test("runs, tasks, failures and the timeline with latency and cost", async () => {
  mockApi({ [`/api/cases/${CASE}`]: API[`/api/cases/${CASE}`], [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`] });
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />);
  expect(await screen.findByText("run-RC-2026-0142-01")).toBeInTheDocument();
  expect(screen.getAllByText("tool_unavailable").length).toBeGreaterThan(0);
  const timeline = await screen.findByTestId("timeline");
  const precedent = within(timeline).getAllByRole("row").find((r) => r.textContent?.includes("precedent"))!;
  expect(precedent).toHaveTextContent("1200 / 300");
  expect(precedent.textContent).toMatch(/\$\d+\.\d{4}/);
  expect(within(timeline).getByText("Case total")).toBeInTheDocument();
});

test("a failed case shows where it stopped, and the platform admin resumes it from its checkpoint", async () => {
  const detail = { ...(API[`/api/cases/${CASE}`] as object), stopped_at: "context_run", can_resume: true };
  const calls = mockApi({ [`/api/cases/${CASE}`]: detail, [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`],
    [`POST /api/cases/${CASE}/resume`]: { case_id: CASE, resumed_from: "context_run" } });
  const ADMIN = { person_id: "u-admin-1", name: "Ada Admin", roles: ["platform_admin"] };
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />, ADMIN);
  expect(await screen.findByText(/Stopped in context run/)).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Resume from checkpoint" }));
  expect(await screen.findByText(/Resumed from context run/)).toBeInTheDocument();
  expect(calls.some((c) => c.init.method === "POST" && c.path === `/api/cases/${CASE}/resume`)).toBe(true);
});

test("only the platform admin sees the resume button", async () => {
  const detail = { ...(API[`/api/cases/${CASE}`] as object), stopped_at: "context_run", can_resume: true };
  mockApi({ [`/api/cases/${CASE}`]: detail, [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`] });
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />);
  expect(await screen.findByText(/Stopped in context run/)).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Resume from checkpoint" })).not.toBeInTheDocument();
});

test("every prompt sent to a model is listed, and opens to show what the model saw and answered", async () => {
  const name = "extract_items/20261129T170000000000-abcd1234.json";
  mockApi({ [`/api/cases/${CASE}`]: API[`/api/cases/${CASE}`], [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`],
    [`/api/cases/${CASE}/prompts`]: [{ name, step: "extract_items", model: "claude_service/haiku", outcome: "answered", at: "2026-11-29T17:00:00Z" }],
    [`/api/cases/${CASE}/prompts/${name}`]: { name, step: "extract_items", model: "claude_service/haiku", outcome: "answered", at: "2026-11-29T17:00:00Z",
      run_id: "run-1", prompt: { system: "You read one window of a case.", messages: [{ role: "user", text: "[[ ## window ## ]] parts" }] }, response: { items: [] } } });
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />);
  const row = (await screen.findByText("extract items")).closest("tr")!;
  await userEvent.click(within(row).getByRole("button", { name: "Show" }));
  const opened = row.nextElementSibling as HTMLElement;  // opens right under its row, not at the end of the table
  expect(await within(opened).findByText(/You read one window of a case\./)).toBeInTheDocument();
  expect(within(opened).getByText(/\[\[ ## window ## \]\] parts/)).toBeInTheDocument();
  await userEvent.click(within(row).getByRole("button", { name: "Hide" }));
  expect(screen.queryByText(/You read one window of a case\./)).not.toBeInTheDocument();
});

test("the messages sent about a case show, the Slack post of an approval among them", async () => {
  mockApi({ [`/api/cases/${CASE}`]: API[`/api/cases/${CASE}`], [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`],
    [`/api/cases/${CASE}/messages`]: [{ channel: "slack", recipient: "#proj-genai-dlp", kind: "approved", ref_id: "rev-1",
      links: [`/cases/${CASE}/documents`], sent_at: "2026-11-29T17:45:00Z" }] });
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />);
  const post = (await screen.findByText("#proj-genai-dlp")).closest("li")!;
  expect(within(post).getByText(/Approved/)).toBeInTheDocument();
  expect(within(post).getByRole("link", { name: "documents" })).toHaveAttribute("href", `/cases/${CASE}/documents`);
});

test("what the approval added to the context is shown, by kind", async () => {
  mockApi({ [`/api/cases/${CASE}`]: API[`/api/cases/${CASE}`], [`/api/cases/${CASE}/metrics`]: API[`/api/cases/${CASE}/metrics`],
    [`/api/cases/${CASE}/learned`]: [
      { record_id: `${CASE}:FR-01`, kind: "requirement", text: "Block pastes of card numbers into GenAI chat tools.", created_at: "2026-11-29T17:46:00Z" },
      { record_id: `${CASE}:term-1`, kind: "term", text: "corporate tenant: the ChatGPT Enterprise tenant.", created_at: "2026-11-29T17:46:00Z" }] });
  renderAt(`/cases/${CASE}`, "/cases/:caseId", <CaseDetail />);
  expect(await screen.findByText(/2 records: 1 requirement, 1 term/)).toBeInTheDocument();
  expect(screen.getByText("Block pastes of card numbers into GenAI chat tools.")).toBeInTheDocument();
});
