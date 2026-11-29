import type { Edge, Node } from "@xyflow/react";
import type { Graph } from "../api/client";

/** Where each box goes. The top-level groups sit in rows in the order a case flows through them; an expanded group
 *  grows to hold its children in a grid, and the boxes after it move along. */
export const ROWS = [
  ["sources", "ingestion", "orchestrator", "context"],
  ["review_publishing", "consolidation", "agents"],
  ["capabilities", "services"],
];
const W = 180, H = 64, GAP = 40, INNER = 12, HEAD = 34, COLS = 3;

export type BoxData = { label: string; status: string; calls: number; retries: number; group: boolean; expanded: boolean };
type Size = { w: number; h: number };
const EDGE_RANK = ["waiting", "done", "active"];

export function layout(graph: Graph, expanded: Set<string>) {
  const children = new Map<string, string[]>();
  for (const n of graph.nodes) if (n.parent) children.set(n.parent, [...(children.get(n.parent) ?? []), n.id]);
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));
  const sizes = new Map<string, Size>();

  const size = (id: string): Size => {
    const kids = children.get(id) ?? [];
    let s: Size = { w: W, h: H };
    if (expanded.has(id) && kids.length) {
      const rows: string[][] = [];
      kids.forEach((k, i) => (i % COLS ? rows[rows.length - 1].push(k) : rows.push([k])));
      const dims = rows.map((r) => r.map(size));
      s = {
        w: Math.max(...dims.map((r) => r.reduce((a, d) => a + d.w, 0) + (r.length - 1) * INNER)) + 2 * INNER,
        h: HEAD + dims.reduce((a, r) => a + Math.max(...r.map((d) => d.h)), 0) + (rows.length - 1) * INNER + INNER,
      };
    }
    sizes.set(id, s);
    return s;
  };

  const nodes: Node<BoxData>[] = [];
  const place = (id: string, x: number, y: number, parentId?: string) => {
    const n = byId.get(id)!;
    const s = sizes.get(id)!;
    const kids = children.get(id) ?? [];
    const open = expanded.has(id) && kids.length > 0;
    nodes.push({
      id, type: "box", position: { x, y }, ...(parentId ? { parentId, extent: "parent" as const } : {}),
      style: { width: s.w, height: s.h }, draggable: false,
      data: { label: n.label, status: n.status, calls: n.calls, retries: n.retries, group: kids.length > 0, expanded: open },
    });
    if (!open) return;
    let cy = HEAD;
    for (let i = 0; i < kids.length; i += COLS) {
      let cx = INNER;
      const row = kids.slice(i, i + COLS);
      for (const k of row) { place(k, cx, cy, id); cx += sizes.get(k)!.w + INNER; }
      cy += Math.max(...row.map((k) => sizes.get(k)!.h)) + INNER;
    }
  };

  let y = 0;
  for (const row of ROWS) {
    let x = 0;
    const present = row.filter((id) => byId.has(id));
    for (const id of present) { size(id); place(id, x, y); x += sizes.get(id)!.w + GAP; }
    y += Math.max(0, ...present.map((id) => sizes.get(id)!.h)) + GAP * 2;
  }

  // An arrow to a box that is folded away goes to the nearest box that shows.
  const shown = new Set(nodes.map((n) => n.id));
  const visible = (id: string): string | undefined => {
    for (let cur: string | null | undefined = id; cur; cur = byId.get(cur)?.parent) if (shown.has(cur)) return cur;
    return undefined;
  };
  const merged = new Map<string, { source: string; target: string; status: string; messages: string[] }>();
  for (const e of graph.edges) {
    const source = visible(e.source), target = visible(e.target);
    if (!source || !target || source === target) continue;
    const key = `${source}>${target}`;
    const m = merged.get(key) ?? { source, target, status: "waiting", messages: [] };
    if (EDGE_RANK.indexOf(e.status) > EDGE_RANK.indexOf(m.status)) m.status = e.status;
    if (!m.messages.includes(e.message)) m.messages.push(e.message);
    merged.set(key, m);
  }
  const edges: Edge[] = [...merged.entries()].map(([id, m]) => ({
    id, source: m.source, target: m.target, animated: m.status === "active", className: `edge-${m.status}`,
    label: m.status === "active" ? m.messages.join(", ") : undefined, data: { messages: m.messages, status: m.status },
  }));
  return { nodes, edges };
}
