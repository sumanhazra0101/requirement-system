import { fireEvent, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import type { Person, S } from "../api/client";
import { mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Hold } from "./Hold";

const HOLD = "hold-RC-2026-0142-r1-01";
const PATH = `/api/holds/${HOLD}`;
const OWNER: Person = { person_id: "u-priv-1", name: "Priya Privacy", roles: ["privacy_owner"] };
const VIEW: S["HoldView"] = { hold_id: HOLD, case_id: "RC-2026-0142", round: 1, open: true, mine: ["gr-r1-01"], findings: [
  { finding_id: "gr-r1-01", class: "personal_data", req_id: "FR-11", location: { field: "details", chars: "112-138" }, owner_role: "privacy_owner",
    state: "open", decision: null, comment: null, reason: null, decided_by: null }] };
const at = () => renderAt(`/holds/${HOLD}`, "/holds/:holdId", <Hold />, OWNER);

test("shows each finding by id, class and location", async () => {
  mockApi({ [PATH]: VIEW });
  at();
  expect(await screen.findByText("personal data")).toBeInTheDocument();
  expect(screen.getByText("FR-11")).toBeInTheDocument();
  expect(screen.getByText("field details, chars 112-138")).toBeInTheDocument();
});

test("fix requires a comment, then the decision is sent", async () => {
  const calls = mockApi({ [PATH]: VIEW, [`POST ${PATH}/decision`]: { hold_id: HOLD, decided: ["gr-r1-01"] } });
  at();
  await userEvent.click(await screen.findByLabelText("Fix it"));
  const send = screen.getByRole("button", { name: "Send the decision" });
  expect(send).toBeDisabled();
  fireEvent.change(screen.getByLabelText("What to change in gr-r1-01"), { target: { value: "Use the person's token." } });
  await userEvent.click(send);
  expect(await screen.findByRole("status")).toHaveTextContent("Sent.");
  expect(JSON.parse(calls.find((c) => c.init.method === "POST")!.init.body as string)).toEqual(
    { decisions: [{ finding_id: "gr-r1-01", decision: "fix", comment: "Use the person's token." }] });
});

test("only the class owner sees the finding", async () => {
  mockApi({ [PATH]: new Response(JSON.stringify({ detail: "no" }), { status: 403 }) });
  at();
  expect(await screen.findByText("Only the owner of a class in this hold sees its findings.")).toBeInTheDocument();
});

test("no decision form for someone who decides nothing", async () => {
  mockApi({ [PATH]: { ...VIEW, mine: [] } });
  at();
  expect(await screen.findByText("FR-11")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Send the decision" })).not.toBeInTheDocument();
});
