import { useState } from "react";
import { Link, useParams } from "react-router";
import { api, useApi, type S } from "../api/client";
import { RoleGate } from "../components/RoleGate";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

/** The open review: what the reviewer is asked to look at, and the decision, sent to the review service. */
export function Review() {
  const { caseId } = useParams();
  const { data: r, error, reload } = useApi<S["ReviewView"]>(`/api/cases/${caseId}/review`);
  if (error) return <><h1>{caseId}: review</h1><p className={ui.note}>{error.status === 404 ? "No review has been requested yet." : error.message}</p></>;
  if (!r) return <p>Loading…</p>;
  return (
    <>
      <h1>{caseId}: review, round {r.round}</h1>
      <p>
        {r.open ? <StatusBadge status="open" /> : <StatusBadge status={r.decided?.decision ?? "not open"} />}{" "}
        {r.decided && <>decided by {r.decided.decided_by ?? "?"} at {new Date(r.decided.at).toLocaleString()}. </>}
        {r.rounds_left != null && <>{r.rounds_left} revision round{r.rounds_left === 1 ? "" : "s"} left. </>}
        Read the draft in <Link to={`/cases/${caseId}/documents`}>Documents</Link>.
      </p>

      <h2>Open questions</h2>
      <p>{r.open_question_ids.join(", ") || "None."}</p>
      <h2>Tasks that failed</h2>
      {r.failed_tasks.length ? <ul>{r.failed_tasks.map((t) => <li key={String(t.task_id)}>{String(t.task_id)}: {String(t.reason)}</li>)}</ul> : <p>None.</p>}
      <h2>Policy marks</h2>
      {r.policy_flags.length ? <ul>{r.policy_flags.map((f, i) => <li key={i}>{Object.values(f).join(" · ")}</li>)}</ul> : <p>None.</p>}
      <h2>Review pack</h2>
      {r.pack_visible ? <pre className={ui.pre}>{JSON.stringify(r.pack, null, 2)}</pre>
        : <p className={ui.note}>This case's classification lets only requirement owners and auditors read its content.</p>}

      {r.open && (
        <RoleGate roles={["requirement_owner"]} otherwise={<p className={ui.note}>Only a requirement owner can decide this review.</p>}>
          <Decide review={r} onDone={reload} />
        </RoleGate>
      )}
    </>
  );
}

type Point = { type: string; target: string; comment: string };
const QUESTION = "answer", NO_TARGET = "add", FLAG = "accept_flag";

/** What a point is attached to (§4.2 step 9): an open question, a policy flag, a requirement, or nothing for `add`. */
function about(p: Point): Record<string, string> {
  if (!p.target) return {};
  if (p.type === QUESTION) return { question_id: p.target };
  if (p.type === FLAG) { const [req_id, policy_flag] = p.target.split("|"); return { req_id, policy_flag }; }
  return { req_id: p.target };
}

function Decide({ review: r, onDone }: { review: S["ReviewView"]; onDone: () => void }) {
  const [reason, setReason] = useState("");
  const [points, setPoints] = useState<Point[]>([]);
  const [plan, setPlan] = useState<S["PlanPreview"]>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string>();
  const pack = (r.pack ?? {}) as { requirements?: { req_id: string; statement: string }[]; open_questions?: { question_id: string; question?: string }[] };
  const targets = (type: string): [string, string][] => {
    if (type === QUESTION) return r.open_question_ids.map((q) => [q, `${q}: ${pack.open_questions?.find((x) => x.question_id === q)?.question ?? ""}`]);
    if (type === FLAG) return r.policy_flags.map((f) => [`${f.req_id}|${f.policy_id}`, `${f.req_id} · ${f.policy_id}`]);
    return (pack.requirements ?? []).map((x) => [x.req_id, `${x.req_id}: ${x.statement.slice(0, 90)}`]);
  };
  const feedback = points.map((p) => ({ type: p.type, about: about(p), comment: p.comment }));
  const ready = points.length > 0 && points.every((p) => p.type && (p.type === NO_TARGET || p.target) && p.comment.trim());
  const change = (i: number, part: Partial<Point>) => { setPlan(undefined); setPoints((all) => all.map((p, j) => (j === i ? { ...p, ...part } : p))); };
  const call = async (fn: () => Promise<void>) => {
    setBusy(true);
    setMessage(undefined);
    try { await fn(); } catch (e) { setMessage((e as Error).message); } finally { setBusy(false); }
  };
  const send = (decision: string, extra: object = {}) => call(async () => {
    await api(`/api/reviews/${r.review_id}/decision`, { method: "POST", body: JSON.stringify({ decision, close_reason: decision === "closed" ? reason : null, ...extra }) });
    setMessage(`Sent: ${decision}.`);
    onDone();
  });
  const preview = () => call(async () => {
    setPlan(await api<S["PlanPreview"]>(`/api/reviews/${r.review_id}/plan-preview`, { method: "POST", body: JSON.stringify({ feedback }) }));
  });
  return (
    <section>
      <h2>Your decision</h2>
      {r.choices.includes("approved") && <p><button className={ui.button} disabled={busy} onClick={() => send("approved")}>Approve</button></p>}
      {r.choices.includes("closed") && (
        <div className={ui.field}>
          <label htmlFor="close-reason">Close the case without approving it. Reason:</label>
          <textarea id="close-reason" rows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
          <span><button className={`${ui.button} ${ui.secondary}`} disabled={busy || !reason.trim()} onClick={() => send("closed")}>Close the case</button></span>
        </div>
      )}
      {r.choices.includes("rejected") && (
        <div>
          <h3>Reject with typed feedback</h3>
          {points.map((p, i) => (
            <div key={i} className={ui.row}>
              <select aria-label={`Type of point ${i + 1}`} value={p.type} onChange={(e) => change(i, { type: e.target.value, target: "" })}>
                <option value="">Type…</option>
                {r.feedback_types.map((t) => <option key={t} value={t}>{t.replaceAll("_", " ")}</option>)}
              </select>
              {p.type && p.type !== NO_TARGET && (
                <select aria-label={`Target of point ${i + 1}`} value={p.target} onChange={(e) => change(i, { target: e.target.value })}>
                  <option value="">About…</option>
                  {targets(p.type).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
                </select>
              )}
              <textarea aria-label={`Comment on point ${i + 1}`} rows={2} value={p.comment} onChange={(e) => change(i, { comment: e.target.value })} />
              <button className={`${ui.button} ${ui.secondary}`} onClick={() => { setPlan(undefined); setPoints((all) => all.filter((_, j) => j !== i)); }}>Remove</button>
            </div>
          ))}
          <p>
            <button className={`${ui.button} ${ui.secondary}`} onClick={() => { setPlan(undefined); setPoints((all) => [...all, { type: "", target: "", comment: "" }]); }}>Add a feedback point</button>{" "}
            <button className={ui.button} disabled={busy || !ready} onClick={preview}>Preview the revision plan</button>
          </p>
          {plan && (
            <div aria-label="Revision plan">
              <p>Round {plan.round} will run {plan.brain_started ? "with" : "without"} the Context Brain, then {plan.then}.</p>
              <ul>{plan.actions.map((a) => (
                <li key={a.action_id}>{a.action.replaceAll("_", " ")} for {a.feedback_ids.join(", ")}: {Object.entries(a.targets).map(([k, v]) => `${k.replace("_ids", "")} ${v.join(", ")}`).join("; ")}{a.new_task_id ? ` → new task ${a.new_task_id}` : ""}</li>
              ))}</ul>
              <button className={ui.button} disabled={busy} onClick={() => send("rejected", { feedback, confirm_plan: true })}>Confirm the plan and reject</button>
            </div>
          )}
        </div>
      )}
      {message && <p role="status">{message}</p>}
    </section>
  );
}
