import { screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { API, CASE, mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Traces } from "./Traces";

test("spans from Jaeger and a link to the trace", async () => {
  mockApi({ [`/api/cases/${CASE}/trace`]: API[`/api/cases/${CASE}/trace`] });
  renderAt(`/cases/${CASE}/traces`, "/cases/:caseId/traces", <Traces />);
  expect(await screen.findByRole("link", { name: "Open in Jaeger" })).toHaveAttribute("href", expect.stringContaining("localhost:16686/trace/"));
  expect(screen.getByText("agent.external_research")).toBeInTheDocument();
  expect(screen.getByText("failed (tool_unavailable)")).toBeInTheDocument();
});

test("says so when Jaeger is down", async () => {
  mockApi({ [`/api/cases/${CASE}/trace`]: { trace_id: "tr-1", jaeger_url: "http://localhost:16686/trace/1", available: false, spans: [] } });
  renderAt(`/cases/${CASE}/traces`, "/cases/:caseId/traces", <Traces />);
  expect(await screen.findByText("Jaeger isn't reachable, so no spans can be shown.")).toBeInTheDocument();
});
