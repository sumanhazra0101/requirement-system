import { useApi, type S } from "../api/client";
import ui from "../components/ui.module.css";

/** The knowledge base: each collection, the documents indexed in it and their chunk counts. */
export function Knowledge() {
  const { data: cols, error } = useApi<S["KnowledgeCollection"][]>("/api/knowledge");
  return (
    <>
      <h1>Knowledge base</h1>
      <p className={ui.note}>Documents are added with <code>make seed</code> or <code>reqagent knowledge index &lt;collection&gt; &lt;folder&gt;</code>. Every file passes the Guardrails screen before it is chunked (parts aimed at the AI or hidden are quarantined and never indexed), and every chunk is checked again when it is retrieved. Retrieval quality is on the <a href="/evals">Evals</a> screen.</p>
      {error && <p className={ui.error}>{error.message}</p>}
      {cols?.map((c) => (
        <section key={c.name}>
          <h2>{c.name}</h2>
          <p className={ui.note}>{c.description} Classification {c.classification}; owned by {c.owner_role.replaceAll("_", " ")}.</p>
          {c.documents.length === 0 ? <p className={ui.note}>Nothing indexed.</p> : (
            <table className={ui.table}>
              <thead><tr><th>Document</th><th>Title</th><th className={ui.num}>Version</th><th className={ui.num}>Chunks</th><th>Guardrails when indexed</th></tr></thead>
              <tbody>{c.documents.map((d) => (
                <tr key={d.doc_id}><td>{d.doc_id}</td><td>{d.title}</td><td className={ui.num}>{d.version}</td><td className={ui.num}>{d.chunks}</td>
                  <td>{d.guardrails ? `${d.guardrails.kept} kept, ${d.guardrails.quarantined} quarantined` : "-"}</td></tr>
              ))}</tbody>
            </table>
          )}
        </section>
      ))}
    </>
  );
}
