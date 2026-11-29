import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { expect, test } from "vitest";
import { App } from "./App";
import { API, mockApi } from "./test/mockApi";

test("signs in and shows roles", async () => {
  let signedIn = false;
  const calls = mockApi({
    "/api/me": () => (signedIn ? API["/api/me"] : new Response("{}", { status: 401 })),
    "/api/people": API["/api/people"],
    "POST /api/session": () => { signedIn = true; return API["/api/me"]; },
    "/api/cases": API["/api/cases"],
  });
  render(<MemoryRouter initialEntries={["/cases"]}><App /></MemoryRouter>);
  await userEvent.click(await screen.findByRole("button", { name: "Sign in as Riya Reviewer" }));
  expect(await screen.findByTestId("who")).toHaveTextContent("Riya Reviewer · Requirement owner");
  expect(JSON.parse(calls.find((c) => c.init.method === "POST")!.init.body as string)).toEqual({ person_id: "u-rev-1" });
  expect(await screen.findByRole("link", { name: "RC-2026-0142" })).toBeInTheDocument();
});

test("switches to another demo user from the header", async () => {
  const calls = mockApi({
    "/api/me": API["/api/me"], "/api/people": API["/api/people"], "/api/cases": API["/api/cases"],
    "POST /api/session": API["me_submitter"],
  });
  render(<MemoryRouter initialEntries={["/cases"]}><App /></MemoryRouter>);
  expect(screen.queryByRole("link", { name: "Submit a package" })).not.toBeInTheDocument();
  await screen.findByRole("option", { name: /Sam Submitter/ });
  await userEvent.selectOptions(screen.getByLabelText("Switch user"), "u-sub-1");
  await waitFor(() => expect(screen.getByTestId("who")).toHaveTextContent("Sam Submitter · Submitter"));
  expect(screen.getByRole("link", { name: "Submit a package" })).toBeInTheDocument();
  expect(calls.some((c) => c.init.method === "POST" && c.path === "/api/session")).toBe(true);
});

test("case pages appear in the navigation", async () => {
  mockApi({ "/api/me": API["/api/me"], "/api/people": API["/api/people"], "/api/cases/RC-2026-0142/review": API["/api/cases/RC-2026-0142/review"] });
  render(<MemoryRouter initialEntries={["/cases/RC-2026-0142/review"]}><App /></MemoryRouter>);
  const nav = await screen.findByRole("navigation");
  for (const name of ["Live flow", "Runs and timeline", "Documents", "Review", "Traces"])
    expect(await within(nav).findByRole("link", { name })).toBeInTheDocument();
});
