import { useApi, type S } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

type Suite = { items: number; score: number; passed: boolean };

const suites = (scores: Record<string, unknown>) =>
  Object.entries((scores.suites ?? {}) as Record<string, Suite>)
    .map(([name, s]) => `${name} ${Math.round(s.score * s.items)}/${s.items}`).join(", ");

const two = (v: unknown) => (typeof v === "number" ? v.toFixed(2) : "-");

/** The latest eval of each agent (its golden set, replayed with no model call) and of each knowledge collection
 * (its golden queries through the retrieval pipeline). `make seed` runs them. */
export function Evals() {
  const { data, error } = useApi<S["EvalResult"][]>("/api/evals");
  const { data: models } = useApi<S["ModelEval"][]>("/api/evals/models");
  const agents = data?.filter((e) => e.kind === "agent") ?? [];
  const retrieval = data?.filter((e) => e.kind === "retrieval") ?? [];
  const outputs = data?.filter((e) => e.kind === "output") ?? [];
  return (
    <>
      <h1>Evals</h1>
      <p className={ui.note}>Run by <code>make seed</code>: each agent's golden set through its real plan with recorded tools and model answers, and each knowledge collection's golden queries through the retrieval pipeline.</p>
      {error && <p className={ui.error}>{error.message}</p>}
      {data && data.length === 0 && <p className={ui.note}>No evals yet: run <code>make seed</code>.</p>}

      {outputs.map((e) => {
        const cats = Object.entries((e.scores.categories ?? {}) as Record<string, { expected: number; found: number; missing: string[]; violations?: string[] }>);
        return (
          <section key={e.subject}>
            <h2>Case output vs answer key: {e.subject} <StatusBadge status={e.result} /></h2>
            <p className={ui.note}>The run's results against <code>dataset/answer_key/{e.subject}.yaml</code>. A category passes at {Math.round(Number(e.scores.pass_at ?? 0.8) * 100)}%; quoting anything listed under never-evidence fails the case.</p>
            <table className={ui.table}>
              <thead><tr><th>Category</th><th className={ui.num}>Found / expected</th><th>Missed (or cited when it must never be)</th></tr></thead>
              <tbody>{cats.map(([name, c]) => (
                <tr key={name}><td>{name.replaceAll("_", " ")}</td>
                  <td className={ui.num}>{name === "never_evidence" ? `${c.found} cited` : `${c.found} / ${c.expected}`}</td>
                  <td>{[...(c.missing ?? []), ...(c.violations ?? [])].map((m) => <div key={m}>{m}</div>)}</td></tr>
              ))}</tbody>
            </table>
          </section>
        );
      })}

      <h2>Model steps (from real runs)</h2>
      <p className={ui.note}>Every call each model step made, and how it ended: answered, failed, or refused by the provider's safety filter. A failed call is charged to the model the step meant to use.</p>
      {!models?.length ? <p className={ui.note}>No model calls yet.</p> : (
        <table className={ui.table}>
          <thead><tr><th>Step</th><th>Model</th><th className={ui.num}>Calls</th><th className={ui.num}>Answered</th><th className={ui.num}>Failed</th>
            <th className={ui.num}>Refused</th><th className={ui.num}>Replayed</th><th className={ui.num}>Answer rate</th>
            <th className={ui.num}>Tokens in / out (avg)</th><th className={ui.num}>Seconds (avg)</th></tr></thead>
          <tbody>{models.map((r) => (
            <tr key={`${r.step}-${r.model}`}><td>{r.step.replaceAll("_", " ")}</td><td>{r.model ?? "-"}</td><td className={ui.num}>{r.calls}</td>
              <td className={ui.num}>{r.answered}</td><td className={ui.num}>{r.failed}</td><td className={ui.num}>{r.refused}</td>
              <td className={ui.num}>{r.replayed}</td><td className={ui.num}>{Math.round(r.answered_share * 100)}%</td>
              <td className={ui.num}>{r.tokens_in_avg || r.tokens_out_avg ? `${r.tokens_in_avg} / ${r.tokens_out_avg}` : "not reported"}</td>
              <td className={ui.num}>{r.seconds_avg ?? "-"}</td></tr>
          ))}</tbody>
        </table>
      )}

      <h2>Agents (replayed)</h2>
      <p className={ui.note}>Each agent's real plan, permissions and reply checks run over its golden items, with recorded tool results and recorded model answers. This checks the agent's logic and checks for regressions, not the live model's quality (that is the case output vs answer key, above). The golden sets are small: two or three items per agent.</p>
      <table className={ui.table}>
        <thead><tr><th>Agent</th><th>Golden set</th><th>Suites (passed / items)</th><th>Result</th><th>Run</th></tr></thead>
        <tbody>{agents.map((e) => (
          <tr key={e.subject}><td>{e.subject.replaceAll("_", " ")}</td><td>{String(e.scores.golden_set ?? "-")}</td>
            <td>{suites(e.scores)}</td><td><StatusBadge status={e.result} /></td><td>{new Date(e.run_at).toLocaleString()}</td></tr>
        ))}</tbody>
      </table>

      <h2>Retrieval (knowledge base)</h2>
      <p className={ui.note}>Each collection's golden queries through the retrieval pipeline over the indexed documents. With the bag-of-words embedder (REQAGENT_EMBEDDINGS=hash) this measures keyword retrieval, not semantic search.</p>
      <table className={ui.table}>
        <thead><tr><th>Collection</th><th className={ui.num}>Queries</th><th className={ui.num}>Recall@k</th><th className={ui.num}>MRR</th><th className={ui.num}>Pass at</th><th>Embedder</th><th>Result</th></tr></thead>
        <tbody>{retrieval.map((e) => (
          <tr key={e.subject}><td>{e.subject}</td><td className={ui.num}>{String(e.scores.queries ?? "-")}</td>
            <td className={ui.num}>{two(e.scores.recall_at_k)}</td><td className={ui.num}>{two(e.scores.mrr)}</td>
            <td className={ui.num}>{two(e.scores.pass_at)}</td><td>{String(e.scores.embedder ?? "-")}</td><td><StatusBadge status={e.result} /></td></tr>
        ))}</tbody>
      </table>
    </>
  );
}
