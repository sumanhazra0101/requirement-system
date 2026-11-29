import { Background, Controls, Handle, Position, ReactFlow, type NodeProps } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useMemo } from "react";
import type { Graph } from "../api/client";
import styles from "./Flow.module.css";
import { layout, type BoxData } from "./layout";

const STATUS_TEXT: Record<string, string> = { waiting: "waiting", running: "running", done: "done", partial: "some failed", held: "held", failed: "failed", skipped: "skipped", rejected: "file rejected" };

function Box({ id, data }: NodeProps & { data: BoxData }) {
  const counts = [data.calls && `ran ${data.calls}×`, data.retries && `${data.retries} retr${data.retries > 1 ? "ies" : "y"}`].filter(Boolean);
  return (
    <div className={`${styles.box} ${styles[data.status]} ${data.expanded ? styles.open : ""}`} data-testid={`node-${id}`} data-status={data.status}>
      <Handle type="target" position={Position.Left} />
      <div className={styles.title}>
        <span>{data.label}</span>
        {data.group && (
          <button className={`${styles.toggle} nodrag`} data-toggle={id} aria-label={`${data.expanded ? "Fold" : "Open"} ${data.label}`}>
            {data.expanded ? "−" : "+"}
          </button>
        )}
      </div>
      {!data.expanded && <div className={styles.counts}>{STATUS_TEXT[data.status]}{counts.length ? ` · ${counts.join(" · ")}` : ""}</div>}
      <Handle type="source" position={Position.Right} />
    </div>
  );
}
const nodeTypes = { box: Box };

export function FlowCanvas({ graph, expanded, onToggle, onSelect }: {
  graph: Graph; expanded: Set<string>; onToggle: (id: string) => void; onSelect: (id: string) => void;
}) {
  const { nodes, edges } = useMemo(() => layout(graph, expanded), [graph, expanded]);
  return (
    <div className={styles.canvas}>
      <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} fitView minZoom={0.2} nodesConnectable={false}
        onNodeClick={(ev, node) => ((ev.target as HTMLElement).closest("[data-toggle]") ? onToggle(node.id) : onSelect(node.id))}>
        <Background />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
