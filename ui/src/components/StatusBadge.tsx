import styles from "./ui.module.css";

const COLOURS: Record<string, string> = {
  done: "#e2f5e9", answered: "#e2f5e9", ok: "#e2f5e9", approved: "#e2f5e9", tasks_closed: "#e2f5e9",
  failed: "#fde4e4", held: "#fff3d6", partial: "#fff3d6", awaiting_review: "#fff3d6", open: "#e3edff", running: "#e3edff",
};

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const s = status ?? "-";
  return <span className={styles.badge} style={{ background: COLOURS[s] }}>{s.replaceAll("_", " ")}</span>;
}
