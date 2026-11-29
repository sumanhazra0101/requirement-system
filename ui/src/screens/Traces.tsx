import { useParams } from "react-router";
import { useApi, type S } from "../api/client";
import ui from "../components/ui.module.css";

/** The case's one trace, read from Jaeger: each span as a bar on the case's timeline. */
export function Traces() {
  const { caseId } = useParams();
  const { data: t, error } = useApi<S["Trace"]>(`/api/cases/${caseId}/trace`);
  if (error) return <p className={ui.error}>{error.message}</p>;
  if (!t) return <p>Loading…</p>;
  const start = Math.min(...t.spans.map((s) => s.start_ns));
  const end = Math.max(...t.spans.map((s) => s.start_ns + s.duration_ms * 1e6));
  const total = Math.max(end - start, 1);
  const depth = new Map<string, number>();
  for (const s of t.spans) depth.set(s.span_id, s.parent_id && depth.has(s.parent_id) ? depth.get(s.parent_id)! + 1 : 0);
  return (
    <>
      <h1>{caseId}: traces</h1>
      <p>Trace {t.trace_id} · <a href={t.jaeger_url} target="_blank" rel="noreferrer">Open in Jaeger</a></p>
      {!t.available && <p className={ui.note}>Jaeger isn't reachable, so no spans can be shown.</p>}
      {t.available && t.spans.length === 0 && <p className={ui.note}>Jaeger has no spans for this case yet.</p>}
      {t.spans.length > 0 && (
        <table className={ui.table}>
          <thead><tr><th>Span</th><th>Status</th><th className={ui.num}>Took</th><th style={{ width: "40%" }}>When</th></tr></thead>
          <tbody>{t.spans.map((s) => (
            <tr key={s.span_id}>
              <td style={{ paddingLeft: 8 + 14 * (depth.get(s.span_id) ?? 0) }}>{s.name}</td>
              <td>{String(s.attributes.status ?? "")}{s.attributes.reason_code ? ` (${s.attributes.reason_code})` : ""}</td>
              <td className={ui.num}>{s.duration_ms.toFixed(1)} ms</td>
              <td><div style={{ marginLeft: `${((s.start_ns - start) / total) * 100}%`, width: `${Math.max((s.duration_ms * 1e6 / total) * 100, 0.5)}%`, height: 10, background: "#2f6fdb", borderRadius: 2 }} /></td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </>
  );
}
