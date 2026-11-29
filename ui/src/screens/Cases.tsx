import { Link } from "react-router";
import { useApi, type S } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

export function Cases() {
  const { data: cases, error } = useApi<S["CaseSummary"][]>("/api/cases");
  return (
    <>
      <h1>Cases</h1>
      {error && <p className={ui.error}>{error.message}</p>}
      {cases?.length === 0 && <p className={ui.note}>No cases yet. A submitter can submit a package.</p>}
      <table className={ui.table}>
        <thead><tr><th>Case</th><th>State</th><th>Round</th><th>Waiting for review</th><th>Last update</th></tr></thead>
        <tbody>
          {cases?.map((c) => (
            <tr key={c.case_id}>
              <td><Link to={`/cases/${c.case_id}/flow`}>{c.case_id}</Link></td>
              <td><StatusBadge status={c.state} /></td>
              <td>{c.round}</td>
              <td>{c.review_open ? <Link to={`/cases/${c.case_id}/review`}>yes, open the review</Link> : "no"}</td>
              <td>{new Date(c.updated_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
