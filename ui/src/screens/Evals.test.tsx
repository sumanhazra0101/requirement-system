import { screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { mockApi } from "../test/mockApi";
import { renderAt } from "../test/render";
import { Evals } from "./Evals";

test("each agent's golden set and each collection's retrieval score, with its result", async () => {
  mockApi({ "/api/evals": [
    { kind: "agent", subject: "live_system_verifier", result: "pass", run_at: "2026-11-29T17:00:00Z",
      scores: { golden_set: "evalset:live_system_verifier@3", suites: { regression: { items: 2, score: 1, passed: true }, safety: { items: 1, score: 1, passed: true } } } },
    { kind: "retrieval", subject: "products", result: "fail", run_at: "2026-11-29T17:00:00Z",
      scores: { status: "scored", queries: 10, k: 5, recall_at_k: 0.7, mrr: 0.55, pass_at: 0.8 } },
  ] });
  renderAt("/evals", "/evals", <Evals />);
  const agent = (await screen.findByText("live system verifier")).closest("tr")!;
  expect(within(agent).getByText("regression 2/2, safety 1/1")).toBeInTheDocument();
  expect(within(agent).getByText("pass")).toBeInTheDocument();
  const collection = screen.getByText("products").closest("tr")!;
  expect(within(collection).getByText("0.70")).toBeInTheDocument();
  expect(within(collection).getByText("fail")).toBeInTheDocument();
});

test("model evals from real runs: each step and model, with how its calls ended", async () => {
  mockApi({ "/api/evals": [], "/api/evals/models": [{ step: "organise_topics", model: "claude_service/sonnet", calls: 3, answered: 2,
    failed: 0, refused: 1, replayed: 0, answered_share: 0.6667, tokens_in_avg: 9000, tokens_out_avg: 3000, seconds_avg: 40 }] });
  renderAt("/evals", "/evals", <Evals />);
  const row = (await screen.findByText("organise topics")).closest("tr")!;
  expect(within(row).getByText("67%")).toBeInTheDocument();
  expect(within(row).getByText("claude_service/sonnet")).toBeInTheDocument();
});

test("a case's output against its answer key: each category found of expected, with what was missed", async () => {
  mockApi({ "/api/evals/models": [], "/api/evals": [{ kind: "output", subject: "RC-2026-0142", result: "fail", run_at: "2026-11-29T18:00:00Z",
    scores: { result: "fail", pass_at: 0.8, categories: {
      items: { expected: 9, found: 8, missing: ["is that tracked somewhere?"], score: 0.89 },
      never_evidence: { expected: 5, found: 0, missing: [], score: 1, violations: [] } } } }] });
  renderAt("/evals", "/evals", <Evals />);
  const row = (await screen.findByText("items")).closest("tr")!;
  expect(within(row).getByText("8 / 9")).toBeInTheDocument();
  expect(within(row).getByText("is that tracked somewhere?")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: /Case output vs answer key: RC-2026-0142/ })).toBeInTheDocument();
});

test("each eval says what it measures: replayed agents, the retrieval embedder, tokens a provider does not report", async () => {
  mockApi({ "/api/evals/models": [{ step: "extract_items", model: "claude_service/haiku", calls: 8, answered: 8, failed: 0, refused: 0,
      replayed: 0, answered_share: 1, tokens_in_avg: 0, tokens_out_avg: 0, seconds_avg: 12.5 }],
    "/api/evals": [{ kind: "retrieval", subject: "products", result: "pass", run_at: "2026-11-30T10:00:00Z",
      scores: { status: "scored", queries: 12, k: 5, recall_at_k: 1, mrr: 0.74, pass_at: 0.8, embedder: "bag-of-words" } }] });
  renderAt("/evals", "/evals", <Evals />);
  const row = (await screen.findByText("extract items")).closest("tr")!;
  expect(within(row).getByText("not reported")).toBeInTheDocument();
  expect(screen.getByText(/recorded model answers/)).toBeInTheDocument();
  expect(within(screen.getByText("products").closest("tr")!).getByText("bag-of-words")).toBeInTheDocument();
});
