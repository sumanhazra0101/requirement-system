import { useState } from "react";
import { Link } from "react-router";
import { api, useApi, type S } from "../api/client";
import { RoleGate } from "../components/RoleGate";
import ui from "../components/ui.module.css";

/** Upload a package into ingestion. The case then runs on its own; follow it on the live flow. */
export function Submit() {
  const [files, setFiles] = useState<File[]>([]);
  const [form, setForm] = useState({ case_id: "", account_id: "", classification: "internal", product_area: "", consent_recording: false, consent_external_model: false });
  const { data: accounts } = useApi<S["Account"][]>("/api/accounts");
  const [result, setResult] = useState<S["PackageOut"]>();
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const set = (k: string, v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    const body = new FormData();
    body.append("form", JSON.stringify({ ...form, case_id: form.case_id || null, account_id: form.account_id || null, product_area: form.product_area || null, files: files.map((f) => f.name) }));
    files.forEach((f) => body.append("files", f, f.name));
    try {
      setResult(await api<S["PackageOut"]>("/api/packages", { method: "POST", body }));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <h1>Submit a package</h1>
      <RoleGate roles={["submitter"]} otherwise={<p className={ui.note}>Only a submitter can submit packages.</p>}>
        <form onSubmit={submit}>
          <label className={ui.field}>Case ID (leave empty for a new case)
            <input value={form.case_id} onChange={(e) => set("case_id", e.target.value)} placeholder="RC-2026-0142" />
          </label>
          <label className={ui.field}>Customer account (decides which ticket projects the agents may read)
            <select aria-label="Customer account" value={form.account_id} onChange={(e) => set("account_id", e.target.value)}>
              <option value="">none</option>
              {accounts?.map((a) => <option key={a.account_id} value={a.account_id}>{a.company}</option>)}
            </select>
          </label>
          <label className={ui.field}>Classification
            <select value={form.classification} onChange={(e) => set("classification", e.target.value)}>
              <option value="public">public</option><option value="internal">internal</option><option value="restricted">restricted</option>
            </select>
          </label>
          <label className={ui.field}>Product area
            <input value={form.product_area} onChange={(e) => set("product_area", e.target.value)} />
          </label>
          <label className={ui.field}><span><input type="checkbox" checked={form.consent_recording} onChange={(e) => set("consent_recording", e.target.checked)} /> The people recorded agreed to the recording</span></label>
          <label className={ui.field}><span><input type="checkbox" checked={form.consent_external_model} onChange={(e) => set("consent_external_model", e.target.checked)} /> The content may be sent to an external model</span></label>
          <label className={ui.field}>Files
            <input type="file" multiple aria-label="Files" onChange={(e) => setFiles([...(e.target.files ?? [])])} />
          </label>
          <button className={ui.button} disabled={busy || files.length === 0}>{busy ? "Submitting…" : "Submit"}</button>
        </form>
      </RoleGate>
      {error && <p className={ui.error}>{error}</p>}
      {result && (
        <section role="status">
          <h2>Package {result.package_id}: {result.status}</h2>
          <p>Case <Link to={`/cases/${result.case_id}/flow`}>{result.case_id}</Link>: follow it on the live flow.</p>
          {result.rejections.length > 0 && <ul>{result.rejections.map((r) => <li key={r.file_name}>{r.file_name}: {r.reason.replaceAll("_", " ")}</li>)}</ul>}
        </section>
      )}
    </>
  );
}
