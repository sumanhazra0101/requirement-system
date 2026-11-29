import { screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Knowledge } from "./Knowledge";

test("lists collections with their documents and chunk counts", async () => {
  mockApi({ "/api/knowledge": [
    { name: "products", description: "Product sheets.", owner_role: "config_maintainer", classification: "internal",
      documents: [{ doc_id: "kd-1", title: "Prisma Access overview", version: 2, chunks: 14 }] },
    { name: "market", description: "Market notes.", owner_role: "config_maintainer", classification: "public", documents: [] },
  ] });
  renderAt("/knowledge", "/knowledge", <Knowledge />);
  expect(await screen.findByRole("cell", { name: "Prisma Access overview" })).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "14" })).toBeInTheDocument();
  expect(screen.getByText("Nothing indexed.")).toBeInTheDocument();
});

test("each document shows what the Guardrails screen kept and quarantined when it was indexed", async () => {
  mockApi({ "/api/knowledge": [{ name: "products", description: "Product docs.", owner_role: "knowledge_owner", classification: "public",
    documents: [{ doc_id: "prisma-browser", title: "Prisma Browser", version: 1, chunks: 12, guardrails: { kept: 8, quarantined: 1 } }] }] });
  renderAt("/knowledge", "/knowledge", <Knowledge />);
  const row = (await screen.findByText("prisma-browser")).closest("tr")!;
  expect(within(row).getByText("8 kept, 1 quarantined")).toBeInTheDocument();
});
