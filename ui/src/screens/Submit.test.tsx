import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { mockApi } from "../test/mockApi";
import { renderAt, REVIEWER, SUBMITTER } from "../test/render";
import { Submit } from "./Submit";

test("upload posts multipart", async () => {
  const calls = mockApi({ "POST /api/packages": { case_id: "RC-2026-0200", package_id: "pkg-2026-11-29-0001", status: "partial",
    rejections: [{ file_name: "bad.exe", reason: "file_type_not_allowed" }] } });
  renderAt("/submit", "/submit", <Submit />, SUBMITTER);
  await userEvent.upload(screen.getByLabelText("Files"), new File(["We need SSO"], "notes.txt", { type: "text/plain" }));
  await userEvent.click(screen.getByRole("button", { name: "Submit" }));
  expect(await screen.findByRole("link", { name: "RC-2026-0200" })).toHaveAttribute("href", "/cases/RC-2026-0200/flow");
  expect(screen.getByText("bad.exe: file type not allowed")).toBeInTheDocument();
  const body = calls.find((c) => c.init.method === "POST")!.init.body as FormData;
  expect(JSON.parse(body.get("form") as string)).toMatchObject({ classification: "internal", files: ["notes.txt"], case_id: null });
  expect((body.get("files") as File).name).toBe("notes.txt");
});

test("only a submitter sees the form", () => {
  mockApi();
  renderAt("/submit", "/submit", <Submit />, REVIEWER);
  expect(screen.queryByRole("button", { name: "Submit" })).not.toBeInTheDocument();
});

test("the customer account is picked from the list and sent with the upload", async () => {
  const calls = mockApi({
    "GET /api/accounts": [{ account_id: "crm-acc-00731", company: "Globex" }, { account_id: "crm-acc-01187", company: "Halden Logistics" }],
    "POST /api/packages": { case_id: "RC-2026-0201", package_id: "pkg-2026-11-29-0002", status: "accepted", rejections: [] } });
  renderAt("/submit", "/submit", <Submit />, SUBMITTER);
  await userEvent.selectOptions(await screen.findByLabelText("Customer account"), "Globex");
  await userEvent.upload(screen.getByLabelText("Files"), new File(["x"], "notes.txt", { type: "text/plain" }));
  await userEvent.click(screen.getByRole("button", { name: "Submit" }));
  await screen.findByRole("link", { name: "RC-2026-0201" });
  const post = calls.find((c) => c.init.method === "POST")!;
  expect(JSON.parse((post.init.body as FormData).get("form") as string)).toMatchObject({ account_id: "crm-acc-00731" });
});
