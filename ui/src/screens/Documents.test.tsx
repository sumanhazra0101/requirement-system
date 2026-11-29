import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { API, CASE, mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Documents } from "./Documents";

const D = `/api/cases/${CASE}/documents`;
const routes = { [D]: API[D], [`${D}/brd/1/md`]: API[`${D}/brd/1/md`], [`${D}/brd/1/json`]: API[`${D}/brd/1/json`] };

test("renders the BRD from Markdown, with its table", async () => {
  mockApi(routes);
  renderAt(`/cases/${CASE}/documents`, "/cases/:caseId/documents", <Documents />);
  expect(await screen.findByRole("heading", { name: `Business requirements: ${CASE}` })).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "BR-1" })).toBeInTheDocument();
});

test("JSON view and PDF link", async () => {
  mockApi(routes);
  renderAt(`/cases/${CASE}/documents`, "/cases/:caseId/documents", <Documents />);
  await userEvent.click(await screen.findByRole("button", { name: "JSON" }));
  expect(await screen.findByText(/"doc_id": "brd-RC-2026-0142"/)).toBeInTheDocument();
  expect(screen.getAllByRole("link", { name: "PDF" })[0]).toHaveAttribute("href", `${D}/brd/1/pdf`);
  expect(screen.getAllByText("draft", { selector: "span" })).toHaveLength(2);
});
