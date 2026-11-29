import { useState } from "react";
import { Link, useParams } from "react-router";
import { api, useApi, type S } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

type Choice = { decision: "fix" | "allow" | ""; text: string };

/** A Guardrails hold (§4.10): each finding by ID, class and location; the class owner fixes it with a comment or allows it with a reason. */
export function Hold() {
  const { holdId } = useParams();
  const { data: h, error, reload } = useApi<S["HoldView"]>(`/api/holds/${holdId}`);
  const [choices, setChoices] = useState<Record<string, Choice>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string>();
  if (error) return <><h1>Hold {holdId}</h1><p className={ui.note}>{error.status === 403 ? "Only the owner of a class in this hold sees its findings." : error.message}</p></>;
  if (!h) return <p>Loading…</p>;
  const pick = (id: string, part: Partial<Choice>) => setChoices((c) => ({ ...c, [id]: { ...(c[id] ?? { decision: "", text: "" }), ...part } }));
  const ready = h.mine.length > 0 && h.mine.every((id) => choices[id]?.decision && choices[id].text.trim());
  const send = async () => {
    setBusy(true);
    setMessage(undefined);
    const decisions = h.mine.map((id) => ({ finding_id: id, decision: choices[id].decision,
      ...(choices[id].decision === "fix" ? { comment: choices[id].text } : { reason: choices[id].text }) }));
    try {
      await api(`/api/holds/${holdId}/decision`, { method: "POST", body: JSON.stringify({ decisions }) });
      setMessage("Sent. Consolidation resumes with your decisions.");
      reload();
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <h1>Guardrails hold {h.hold_id}</h1>
      <p>Case <Link to={`/cases/${h.case_id}`}>{h.case_id}</Link>, round {h.round}. {h.open ? <StatusBadge status="held" /> : <StatusBadge status="done" />}</p>
      <table className={ui.table}>
        <thead><tr><th>Finding</th><th>Class</th><th>Requirement</th><th>Where</th><th>Owner</th><th>Decision</th></tr></thead>
        <tbody>{h.findings.map((f) => (
          <tr key={f.finding_id}>
            <td>{f.finding_id}</td><td>{f.class.replaceAll("_", " ")}</td><td>{f.req_id ?? "-"}</td>
            <td>{Object.entries(f.location).map(([k, v]) => `${k} ${v}`).join(", ")}</td><td>{f.owner_role.replaceAll("_", " ")}</td>
            <td>{f.decision ? `${f.decision} by ${f.decided_by}: ${f.comment ?? f.reason}` : <StatusBadge status={f.state} />}</td>
          </tr>
        ))}</tbody>
      </table>
      {h.mine.length > 0 && (
        <section>
          <h2>Your decision</h2>
          {h.mine.map((id) => (
            <fieldset key={id} className={ui.field}>
              <legend>{id}</legend>
              <label><input type="radio" name={id} checked={choices[id]?.decision === "fix"} onChange={() => pick(id, { decision: "fix" })} /> Fix it</label>
              <label><input type="radio" name={id} checked={choices[id]?.decision === "allow"} onChange={() => pick(id, { decision: "allow" })} /> Allow it</label>
              {choices[id]?.decision && (
                <textarea aria-label={choices[id].decision === "fix" ? `What to change in ${id}` : `Why ${id} is allowed`} rows={2}
                  value={choices[id].text} onChange={(e) => pick(id, { text: e.target.value })} />
              )}
            </fieldset>
          ))}
          <button className={ui.button} disabled={busy || !ready} onClick={send}>Send the decision</button>
        </section>
      )}
      {message && <p role="status">{message}</p>}
    </>
  );
}
