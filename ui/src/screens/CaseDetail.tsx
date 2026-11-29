import { Fragment, useState } from "react";
import { Link, useParams } from "react-router";
import { api, useApi, type S } from "../api/client";
import { RoleGate } from "../components/RoleGate";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

const secs = (v: number | null | undefined) => (v == null ? "-" : v < 1 ? `${(v * 1000).toFixed(0)} ms` : `${v.toFixed(1)} s`);
const money = (v: number | null | undefined) => (v == null ? "-" : `$${v.toFixed(4)}`);
const num = (v: number | null | undefined) => (v == null ? "-" : String(v));

/** Runs, tasks, failures, and each step with its latency, model use and cost. */
export function CaseDetail() {
  const { caseId } = useParams();
  const { data: d, error, reload } = useApi<S["CaseDetail"]>(`/api/cases/${caseId}`);
  const [resumed, setResumed] = useState<string>();
  const [resumeError, setResumeError] = useState<string>();
  const resume = async () => {
    setResumeError(undefined);
    try {
      const r = await api<S["Resumed"]>(`/api/cases/${caseId}/resume`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      setResumed(r.resumed_from);
      reload();
    } catch (e) {
      setResumeError((e as Error).message);
    }
  };
  const { data: m } = useApi<S["Metrics"]>(`/api/cases/${caseId}/metrics`);
  const { data: prompts } = useApi<S["PromptLogged"][]>(`/api/cases/${caseId}/prompts`);
  const { data: sent } = useApi<S["MessageSent"][]>(`/api/cases/${caseId}/messages`);
  const { data: learned } = useApi<S["Learned"][]>(`/api/cases/${caseId}/learned`);
  const byKind = Object.entries((learned ?? []).reduce<Record<string, number>>((n, r) => ({ ...n, [r.kind]: (n[r.kind] ?? 0) + 1 }), {}));
  const [open, setOpen] = useState<S["PromptRecord"]>();
  const [promptError, setPromptError] = useState<string>();
  const show = async (name: string) => {
    setPromptError(undefined);
    if (open?.name === name) return setOpen(undefined);  // a second click hides it
    try {
      setOpen(await api<S["PromptRecord"]>(`/api/cases/${caseId}/prompts/${name}`));
    } catch (e) {
      setOpen(undefined);
      setPromptError(`${name}: ${(e as Error).message}`);
    }
  };
  if (error) return <p className={ui.error}>{error.message}</p>;
  if (!d) return <p>Loading…</p>;
  return (
    <>
      <h1>{caseId}: runs and timeline</h1>
      <p>State <StatusBadge status={d.case.state} /> · round {d.case.round} · classification {d.classification} · trace {d.case.trace_id}</p>
      {d.stopped_at && !resumed && (
        <section role="status">
          <p>Stopped in {d.stopped_at.replaceAll("_", " ")}. The case keeps its checkpoint: resuming runs that step again with fresh attempts, and each layer starts from its own checkpoint.</p>
          {d.can_resume && (
            <RoleGate roles={["platform_admin"]} otherwise={<p className={ui.note}>A platform admin can resume it from its checkpoint.</p>}>
              <button className={ui.button} onClick={resume}>Resume from checkpoint</button>
            </RoleGate>
          )}
          {resumeError && <p className={ui.error}>{resumeError}</p>}
        </section>
      )}
      {resumed && <p role="status">Resumed from {resumed.replaceAll("_", " ")}: follow it on the <Link to={`/cases/${caseId}/flow`}>live flow</Link>.</p>}
      {d.hold && <p>Held for the {d.hold.owner_role.replaceAll("_", " ")}: <Link to={`/holds/${d.hold.hold_id}`}>decide hold {d.hold.hold_id}</Link> ({d.hold.classes.join(", ").replaceAll("_", " ")}).</p>}

      <h2>Runs</h2>
      <table className={ui.table}>
        <thead><tr><th>Run</th><th>Round</th><th>Started by</th><th>Package</th><th>State</th></tr></thead>
        <tbody>{d.runs.map((r) => (
          <tr key={r.run_id}><td>{r.run_id}</td><td>{r.round}</td><td>{r.started_by}</td><td>{r.package_id ?? "-"}</td><td><StatusBadge status={r.state} /></td></tr>
        ))}</tbody>
      </table>

      <h2>Agent tasks</h2>
      <table className={ui.table}>
        <thead><tr><th>Task</th><th>Agent</th><th>Waits for</th><th>State</th><th className={ui.num}>Attempts</th><th>Reason</th></tr></thead>
        <tbody>{d.tasks.map((t) => (
          <tr key={t.task_id}><td>{t.task_id}</td><td>{t.agent.replaceAll("_", " ")}</td><td>{t.depends_on.join(", ") || "-"}</td>
            <td><StatusBadge status={t.state} /></td><td className={ui.num}>{t.attempts}</td><td>{t.reason_code ?? "-"}</td></tr>
        ))}</tbody>
      </table>

      <h2>Failures</h2>
      {d.failures.length === 0 ? <p className={ui.note}>None.</p> : (
        <table className={ui.table}>
          <thead><tr><th>When</th><th>Step</th><th>Task</th><th>Reason</th><th>Detail</th></tr></thead>
          <tbody>{d.failures.map((f) => (
            <tr key={f.failure_id}><td>{new Date(f.at).toLocaleTimeString()}</td><td>{f.step}</td><td>{f.task_id ?? "-"}</td><td>{f.reason_code}</td><td>{f.detail ?? ""}</td></tr>
          ))}</tbody>
        </table>
      )}

      <h2>Added to the context on approval</h2>
      {!learned?.length ? <p className={ui.note}>Nothing yet: an approval adds the case's approved requirements, decisions, open questions and terms to past data, where later cases find them.</p> : (
        <>
          <p>{learned.length} records: {byKind.map(([k, n]) => `${n} ${k.replaceAll("_", " ")}`).join(", ")}. Later cases find them through the precedent agent's past-data search.</p>
          <table className={ui.table}>
            <thead><tr><th>Kind</th><th>Record</th><th>Text</th></tr></thead>
            <tbody>{learned.map((r) => (
              <tr key={r.record_id}><td>{r.kind.replaceAll("_", " ")}</td><td>{r.record_id}</td><td>{r.text}</td></tr>
            ))}</tbody>
          </table>
        </>
      )}

      <h2>Messages sent</h2>
      <p className={ui.note}>What the channels sent about this case: Slack, email and the in-app inbox. Links only, never document text.</p>
      {!sent?.length ? <p className={ui.note}>None yet.</p> : (
        <ul>{sent.map((msg, i) => (
          <li key={i}>
            <strong>{msg.channel === "slack" ? "Slack" : msg.channel === "email" ? "Email" : "Inbox"}</strong> · <span>{msg.recipient}</span> ·{" "}
            {new Date(msg.sent_at).toLocaleString()}: {msg.kind === "approved" ? "✅ Approved. Read the approved" : msg.kind.replaceAll("_", " ") + ":"}{" "}
            {msg.links.map((l) => <Link key={l} to={l}>{l.split("/").pop()}</Link>)}
          </li>
        ))}</ul>
      )}

      <h2>Prompts sent to the model</h2>
      {!prompts?.length ? <p className={ui.note}>None yet.</p> : (
        <table className={ui.table}>
          <thead><tr><th>When</th><th>Step</th><th>Model</th><th>Outcome</th><th></th></tr></thead>
          <tbody>{prompts.map((p) => (
            <Fragment key={p.name}>
              <tr><td>{new Date(p.at).toLocaleTimeString()}</td><td>{p.step.replaceAll("_", " ")}</td><td>{p.model ?? "-"}</td>
                <td>{p.outcome}</td>
                <td><button className={ui.button} onClick={() => show(p.name)}>{open?.name === p.name ? "Hide" : "Show"}</button></td></tr>
              {open?.name === p.name && (
                <tr><td colSpan={5}>
                  <section aria-label="Prompt">
                    <h4>System</h4>
                    <pre style={{ whiteSpace: "pre-wrap", maxHeight: "24rem", overflow: "auto" }}>{String(open.prompt.system ?? "")}</pre>
                    {((open.prompt.messages ?? []) as { role: string; text: string }[]).map((msg, i) => (
                      <div key={i}><h4>{msg.role}</h4><pre style={{ whiteSpace: "pre-wrap", maxHeight: "24rem", overflow: "auto" }}>{msg.text}</pre></div>
                    ))}
                    <h4>Answer</h4>
                    <pre style={{ whiteSpace: "pre-wrap", maxHeight: "24rem", overflow: "auto" }}>{open.response ? JSON.stringify(open.response, null, 1) : "none"}</pre>
                  </section>
                </td></tr>
              )}
            </Fragment>
          ))}</tbody>
        </table>
      )}
      {promptError && <p className={ui.error}>{promptError}</p>}

      <h2>Step-by-step timeline</h2>
      {m?.totals.tokens_in == null && <p className={ui.note}>Tokens and cost come from the model gateway's spans; they show once Jaeger has the case's trace.</p>}
      {m && (
        <table className={ui.table} data-testid="timeline">
          <thead><tr><th>Step</th><th>Task</th><th>Status</th><th>Started</th><th className={ui.num}>Took</th><th className={ui.num}>Waiting on people</th>
            <th className={ui.num}>Attempts</th><th className={ui.num}>Model calls</th><th className={ui.num}>Tool calls</th>
            <th className={ui.num}>Tokens in / out</th><th className={ui.num}>Cost</th><th>Failures</th></tr></thead>
          <tbody>
            {m.runs.flatMap((r) => [
              <tr key={`run-${r.run_id}`}><th colSpan={12}>{r.run_id ? `${r.run_id}, round ${r.round}` : "Case-level steps"} · {secs(r.elapsed_s)} in all, {secs(r.waiting_s)} waiting on people</th></tr>,
              ...r.steps.map((s, i) => (
                <tr key={`${r.run_id}-${i}`}>
                  <td>{s.step}</td><td>{s.agent ? s.agent.replaceAll("_", " ") : s.task_id ?? "-"}</td><td><StatusBadge status={s.status} /></td>
                  <td>{new Date(s.started_at).toLocaleTimeString()}</td><td className={ui.num}>{secs(s.duration_s)}</td>
                  <td className={ui.num}>{s.kind === "people" ? secs(s.waiting_s) : "-"}</td><td className={ui.num}>{s.attempts}</td>
                  <td className={ui.num}>{s.llm_calls}</td><td className={ui.num}>{s.tool_calls}</td>
                  <td className={ui.num}>{num(s.tokens_in)} / {num(s.tokens_out)}</td><td className={ui.num}>{money(s.cost_usd)}</td>
                  <td>{s.failures.join(", ")}</td>
                </tr>
              )),
            ])}
            <tr><th colSpan={7}>Case total</th><th className={ui.num}>{m.totals.llm_calls}</th><th className={ui.num}>{m.totals.tool_calls}</th>
              <th className={ui.num}>{num(m.totals.tokens_in)} / {num(m.totals.tokens_out)}</th><th className={ui.num}>{money(m.totals.cost_usd)}</th>
              <th>{m.totals.failures} failures</th></tr>
          </tbody>
        </table>
      )}
    </>
  );
}
