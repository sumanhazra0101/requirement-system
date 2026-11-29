import { useEffect, useState } from "react";
import Markdown from "react-markdown";
import { useParams } from "react-router";
import remarkGfm from "remark-gfm";
import { text, useApi, type S } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";

const NAMES: Record<string, string> = { brd: "Business requirements (BRD)", erd: "Engineering requirements (ERD)", review_pack: "Review pack", provenance: "Provenance" };
type Doc = S["Document"];

/** The BRD and ERD of each round, read as Markdown, as JSON, or as the PDF. */
export function Documents() {
  const { caseId } = useParams();
  const { data: docs, error } = useApi<Doc[]>(`/api/cases/${caseId}/documents`);
  const [open, setOpen] = useState<Doc>();
  useEffect(() => { if (docs?.length && !open) setOpen(docs[0]); }, [docs, open]);
  const url = (d: Doc, fmt: string) => `/api/cases/${caseId}/documents/${d.kind}/${d.version}/${fmt}`;
  return (
    <>
      <h1>{caseId}: documents</h1>
      {error && <p className={ui.error}>{error.message}</p>}
      {docs?.length === 0 && <p className={ui.note}>No documents yet: they appear when consolidation finishes.</p>}
      <table className={ui.table}>
        <thead><tr><th>Document</th><th>Version</th><th>Round</th><th>Status</th><th>Files</th></tr></thead>
        <tbody>{docs?.map((d) => (
          <tr key={`${d.kind}-${d.version}`}>
            <td><button className={`${ui.tab} ${open === d ? ui.tabOn : ""}`} onClick={() => setOpen(d)}>{NAMES[d.kind]}</button></td>
            <td>{d.version}</td><td>{d.round ?? "-"}</td><td><StatusBadge status={d.status ?? "not published"} /></td>
            <td>{d.formats.map((f) => <a key={f} href={url(d, f)} target="_blank" rel="noreferrer" style={{ marginRight: 8 }}>{f.toUpperCase()}</a>)}</td>
          </tr>
        ))}</tbody>
      </table>
      {open && <Viewer key={url(open, "")} doc={open} base={url(open, "")} />}
    </>
  );
}

function Viewer({ doc, base }: { doc: Doc; base: string }) {
  const [view, setView] = useState(doc.formats.includes("md") ? "md" : "json");
  const [loaded, setLoaded] = useState<{ view: string; body: string }>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    if (view === "pdf") return;
    text(base + view).then((body) => setLoaded({ view, body })).catch((e) => setError(e.message));
  }, [view, base]);
  const body = loaded?.view === view ? loaded.body : undefined;
  return (
    <section>
      <h2>{NAMES[doc.kind]}, version {doc.version}</h2>
      <div className={ui.tabs}>
        {doc.formats.map((f) => (
          <button key={f} className={`${ui.tab} ${view === f ? ui.tabOn : ""}`} onClick={() => setView(f)}>
            {{ md: "Document", json: "JSON", pdf: "PDF" }[f]}
          </button>
        ))}
      </div>
      {error && <p className={ui.error}>{error}</p>}
      {view === "md" && body !== undefined && <article data-testid="markdown"><Markdown remarkPlugins={[remarkGfm]}>{body}</Markdown></article>}
      {view === "json" && body !== undefined && <pre className={ui.pre}>{JSON.stringify(JSON.parse(body), null, 2)}</pre>}
      {view === "pdf" && <iframe title="PDF" src={base + "pdf"} style={{ width: "100%", height: "70vh", border: "1px solid #ddd" }} />}
    </section>
  );
}
