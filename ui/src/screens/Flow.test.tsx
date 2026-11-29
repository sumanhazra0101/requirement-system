import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import type { Graph } from "../api/client";
import { layout, ROWS } from "../flow/layout";
import { API, CASE, FakeEventSource, mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Flow } from "./Flow";

const GRAPH = API[`/api/cases/${CASE}/graph`] as Graph;
const at = (url = `/cases/${CASE}/flow`) => renderAt(url, "/cases/:caseId/flow", <Flow />);

beforeEach(() => { vi.stubGlobal("EventSource", FakeEventSource); });

test("renders a node for every catalogue entry", () => {
  const groups = new Set(GRAPH.nodes.map((n) => n.parent).filter(Boolean) as string[]);
  const all = layout(GRAPH, groups).nodes.map((n) => n.id);
  expect(new Set(all)).toEqual(new Set(GRAPH.nodes.map((n) => n.id)));
  expect(GRAPH.nodes.length).toBeGreaterThan(90);
  const top = layout(GRAPH, new Set()).nodes.map((n) => n.id);
  expect(top).toEqual(ROWS.flat());
});

test("shows the top-level boxes coloured by status", async () => {
  mockApi({ [`/api/cases/${CASE}/graph`]: GRAPH });
  at();
  expect(await screen.findByTestId("node-orchestrator")).toBeInTheDocument();
  // one task failed among answered ones: amber, not red (consolidation still runs on the answers)
  expect(screen.getByTestId("node-agents")).toHaveAttribute("data-status", "partial");
  expect(screen.getByTestId("node-agents").className).toContain("partial");
  expect(screen.getByTestId("node-agents")).toHaveTextContent("some failed");
  expect(screen.getByTestId("node-ingestion")).toHaveAttribute("data-status", "done");
});

test("node colour follows status events", async () => {
  let graph = { ...GRAPH, nodes: GRAPH.nodes.map((n) => (n.id === "review_publishing" ? { ...n, status: "waiting" as const } : n)) };
  mockApi({ [`/api/cases/${CASE}/graph`]: () => graph });
  at();
  expect(await screen.findByTestId("node-review_publishing")).toHaveAttribute("data-status", "waiting");
  graph = GRAPH;
  act(() => FakeEventSource.last!.emit({ seq: 30, type: "review.request", component: "review.human", status: "sent", at: "" }));
  await waitFor(() => expect(screen.getByTestId("node-review_publishing")).toHaveAttribute("data-status", "running"));
  expect(FakeEventSource.last!.url).toBe(`/api/cases/${CASE}/events`);
  expect(screen.getByTestId("event-log")).toHaveTextContent("review.request");
});

test("group expands to children", async () => {
  mockApi({ [`/api/cases/${CASE}/graph`]: GRAPH });
  at();
  fireEvent.click(await screen.findByLabelText("Open Agents"));
  expect(await screen.findByTestId("node-agent.precedent")).toHaveAttribute("data-status", "done");
  expect(screen.getByTestId("node-agent.external_research")).toHaveAttribute("data-status", "failed");
  fireEvent.click(screen.getByLabelText("Open Precedent Agent"));
  expect(await screen.findByTestId("node-agent.precedent.step_runner")).toBeInTheDocument();
});

test("clicking a node shows its step records", async () => {
  const calls = mockApi({
    [`/api/cases/${CASE}/graph`]: GRAPH,
    [`/api/cases/${CASE}/steps?component=ingestion`]: [],
  });
  at();
  fireEvent.click(await screen.findByTestId("node-ingestion"));
  expect(await screen.findByText("No step records for this box in this case.")).toBeInTheDocument();
  expect(calls.map((c) => c.path)).toContain(`/api/cases/${CASE}/steps?component=ingestion`);
});

test("an arrow to a folded box goes to the box that shows, and moves while its message waits", () => {
  const { edges } = layout(GRAPH, new Set());
  const review = edges.find((e) => e.source === "orchestrator" && e.target === "review_publishing")!;
  expect(review.animated).toBe(true);
  expect(review.label).toContain("review.request");
  expect(edges.find((e) => e.source === "orchestrator" && e.target === "context")!.animated).toBe(false);
  expect(edges.every((e) => e.source !== e.target)).toBe(true);
});

test("a memory box shows what the store holds for the case", async () => {
  const { MemoryPanel } = await import("./Flow");
  mockApi({ [`/api/cases/${CASE}/memory/case`]: { store: "case", rows: [
    { label: "Parts", value: "25 (0 quarantined)" }, { label: "Topics", value: "T1 Paste control, T2 Reporting" }] } });
  renderAt(`/cases/${CASE}/flow`, "/cases/:caseId/flow", <MemoryPanel caseId={CASE} store="case" />);
  expect(await screen.findByText("25 (0 quarantined)")).toBeInTheDocument();
  expect(screen.getByText("T1 Paste control, T2 Reporting")).toBeInTheDocument();
});
