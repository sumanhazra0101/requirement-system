import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router";
import { useApi, type Graph, type S } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import ui from "../components/ui.module.css";
import { FlowCanvas } from "../flow/FlowCanvas";
import { useCaseEvents } from "../live/useCaseEvents";

/** The case moving through the system, live: every box of the architecture, coloured by what the records say. */
export function Flow() {
  const { caseId } = useParams();
  const { data: graph, error, reload } = useApi<Graph>(`/api/cases/${caseId}/graph`);
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [selected, setSelected] = useState<string>();
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const events = useCaseEvents(caseId, () => {  // each event re-reads the diagram, at most a few times a second
    clearTimeout(timer.current);
    timer.current = setTimeout(reload, 250);
  });
  useEffect(() => () => clearTimeout(timer.current), []);
  const toggle = (id: string) => setExpanded((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  return (
    <>
      <h1>{caseId}: live flow</h1>
      <p className={ui.note}>
        Grey waiting, blue running, green done, amber held, red failed, dashed skipped. Use + to open a group; click a box for its step records.
        A moving arrow is a message waiting for its reply.
      </p>
      {error && <p className={ui.error}>{error.message}</p>}
      <div className={ui.row} style={{ height: "calc(100vh - 170px)" }}>
        <div style={{ flex: 1, height: "100%" }}>
          {graph && <FlowCanvas graph={graph} expanded={expanded} onToggle={toggle} onSelect={setSelected} />}
        </div>
        <aside style={{ width: 320, overflow: "auto", height: "100%" }}>
          {selected ? <StepPanel caseId={caseId!} component={selected} label={graph?.nodes.find((n) => n.id === selected)?.label} onClose={() => setSelected(undefined)} />
            : <EventLog events={events} />}
        </aside>
      </div>
    </>
  );
}

function EventLog({ events }: { events: ReturnType<typeof useCaseEvents> }) {
  return (
    <>
      <h2>Messages and steps</h2>
      <table className={ui.table} data-testid="event-log">
        <tbody>
          {[...events].reverse().slice(0, 40).map((e) => (
            <tr key={`${e.seq ?? ""}.${e.step_io_id ?? ""}`}>
              <td>{e.type === "step" ? e.component : e.type}</td>
              <td><StatusBadge status={e.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

/** What a memory store holds for the case (counts and IDs): the memory boxes write no step records of their own. */
export function MemoryPanel({ caseId, store }: { caseId: string; store: string }) {
  const { data, error } = useApi<S["MemoryView"]>(`/api/cases/${caseId}/memory/${store}`);
  if (error) return <p className={ui.error}>{error.message}</p>;
  if (!data) return <p>Loading…</p>;
  return (
    <table className={ui.table} aria-label="What this store holds">
      <tbody>{data.rows.map((r) => <tr key={r.label}><th>{r.label}</th><td>{r.value}</td></tr>)}</tbody>
    </table>
  );
}

function StepPanel({ caseId, component, label, onClose }: { caseId: string; component: string; label?: string; onClose: () => void }) {
  const { data: steps } = useApi<S["StepRecord"][]>(`/api/cases/${caseId}/steps?component=${encodeURIComponent(component)}`);
  return (
    <>
      <h2>{label ?? component} <button className={`${ui.button} ${ui.secondary}`} onClick={onClose}>Back to messages</button></h2>
      <p className={ui.note}>Component <code>{component}</code></p>
      {component.startsWith("memory.") && <MemoryPanel caseId={caseId} store={component.slice("memory.".length)} />}
      {steps?.length === 0 && !component.startsWith("memory.") && <p className={ui.note}>No step records for this box in this case.</p>}
      {steps?.map((s) => (
        <div key={s.step_io_id} data-testid="step-record">
          <p><StatusBadge status={s.status} /> {new Date(s.started_at).toLocaleTimeString()} {s.run_id ?? ""}</p>
          {s.content_visible ? <pre className={ui.pre}>{JSON.stringify({ input: s.input, output: s.output, checks: s.checks }, null, 2)}</pre>
            : <p className={ui.note}>Input and output are shown to requirement owners and auditors only.</p>}
        </div>
      ))}
    </>
  );
}
