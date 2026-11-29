import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { API, CASE, mockApi } from "../test/mockApi";
import { renderAt, SUBMITTER } from "../test/render";
import { Review } from "./Review";

const PATH = `/api/cases/${CASE}/review`;
const at = (me = undefined as typeof SUBMITTER | undefined) => renderAt(`/cases/${CASE}/review`, "/cases/:caseId/review", <Review />, me);

test("role gate hides approve for submitter", async () => {
  mockApi({ [PATH]: API[`${PATH} as submitter`] });
  at(SUBMITTER);
  expect(await screen.findByText("Only a requirement owner can decide this review.")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
});

test("shows what the reviewer is asked to look at", async () => {
  mockApi({ [PATH]: API[PATH] });
  at();
  expect(await screen.findByText(/round 1/)).toBeInTheDocument();
  expect(screen.getByText(/Q-1/, { selector: "p" })).toBeInTheDocument();
  expect(screen.getByText(/tool_unavailable/)).toBeInTheDocument();
});

test("approve sends the decision to the review service", async () => {
  const calls = mockApi({ [PATH]: API[PATH], "POST /api/reviews/rev-RC-2026-0142-r1/decision": { review_id: "rev-RC-2026-0142-r1", decision: "approved" } });
  at();
  await userEvent.click(await screen.findByRole("button", { name: "Approve" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Sent: approved.");
  const post = calls.find((c) => c.init.method === "POST")!;
  expect(JSON.parse(post.init.body as string)).toEqual({ decision: "approved", close_reason: null });
});

test("close requires reason", async () => {
  const calls = mockApi({ [PATH]: API[PATH], "POST /api/reviews/rev-RC-2026-0142-r1/decision": {} });
  at();
  const close = await screen.findByRole("button", { name: "Close the case" });
  expect(close).toBeDisabled();
  fireEvent.change(screen.getByLabelText(/Reason/), { target: { value: "customer withdrew" } });
  await userEvent.click(close);
  await waitFor(() => expect(calls.some((c) => c.init.method === "POST")).toBe(true));
  expect(JSON.parse(calls.find((c) => c.init.method === "POST")!.init.body as string)).toEqual({ decision: "closed", close_reason: "customer withdrew" });
});

test("only the choices the review offers are shown", async () => {
  mockApi({ [PATH]: { ...(API[PATH] as object), choices: ["approved"] } });
  at();
  expect(await screen.findByRole("button", { name: "Approve" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Close the case" })).not.toBeInTheDocument();
});

const WITH_PACK = { ...(API[PATH] as object), pack: { requirements: [{ req_id: "BR-1", statement: "Acme wants SSO" }], open_questions: [{ question_id: "Q-1", question: "Contractors: block or warn?" }] } };
const PLAN = { revision_id: "rvp-RC-2026-0142-r2", round: 2, from_review_id: "rev-RC-2026-0142-r1", brain_started: false, reused: { task_ids: [] },
  then: "consolidation.run, round 2, with all round 1 feedback",
  actions: [{ action_id: "a1", action: "consolidate_only", feedback_ids: ["fb-r1-01"], targets: { question_ids: ["Q-1"] }, new_task_id: null }] };

test("feedback row requires type target and comment; plan preview shown before reject", async () => {
  const calls = mockApi({ [PATH]: WITH_PACK, "POST /api/reviews/rev-RC-2026-0142-r1/plan-preview": PLAN,
    "POST /api/reviews/rev-RC-2026-0142-r1/decision": { review_id: "rev-RC-2026-0142-r1", decision: "rejected" } });
  at();
  await userEvent.click(await screen.findByRole("button", { name: "Add a feedback point" }));
  const preview = screen.getByRole("button", { name: "Preview the revision plan" });
  expect(preview).toBeDisabled();
  await userEvent.selectOptions(screen.getByLabelText("Type of point 1"), "answer");
  await userEvent.selectOptions(screen.getByLabelText("Target of point 1"), "Q-1");
  expect(preview).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Comment on point 1"), { target: { value: "Block for contractors too." } });
  expect(screen.queryByRole("button", { name: "Confirm the plan and reject" })).not.toBeInTheDocument();
  await userEvent.click(preview);
  expect(await screen.findByText(/consolidate only for fb-r1-01: question Q-1/)).toBeInTheDocument();
  const feedback = [{ type: "answer", about: { question_id: "Q-1" }, comment: "Block for contractors too." }];
  expect(JSON.parse(calls.find((c) => c.path.endsWith("plan-preview"))!.init.body as string)).toEqual({ feedback });
  await userEvent.click(screen.getByRole("button", { name: "Confirm the plan and reject" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Sent: rejected.");
  expect(JSON.parse(calls.find((c) => c.path.endsWith("/decision"))!.init.body as string)).toEqual(
    { decision: "rejected", close_reason: null, feedback, confirm_plan: true });
});

test("changing the feedback after the preview needs a new preview", async () => {
  mockApi({ [PATH]: WITH_PACK, "POST /api/reviews/rev-RC-2026-0142-r1/plan-preview": PLAN });
  at();
  await userEvent.click(await screen.findByRole("button", { name: "Add a feedback point" }));
  await userEvent.selectOptions(screen.getByLabelText("Type of point 1"), "edit");
  await userEvent.selectOptions(screen.getByLabelText("Target of point 1"), "BR-1");
  fireEvent.change(screen.getByLabelText("Comment on point 1"), { target: { value: "x" } });
  await userEvent.click(screen.getByRole("button", { name: "Preview the revision plan" }));
  expect(await screen.findByRole("button", { name: "Confirm the plan and reject" })).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Comment on point 1"), { target: { value: "y" } });
  expect(screen.queryByRole("button", { name: "Confirm the plan and reject" })).not.toBeInTheDocument();
});
