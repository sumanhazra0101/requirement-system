import { useEffect, useState } from "react";

export type LiveEvent = { seq?: number; step_io_id?: number; type: string; component: string; status: string; at: string };

/** The case's live stream. The browser's EventSource reconnects by itself and sends Last-Event-ID, so nothing is lost. */
export function useCaseEvents(caseId: string | undefined, onEvent?: (e: LiveEvent) => void) {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  useEffect(() => {
    if (!caseId) return;
    setEvents([]);
    const source = new EventSource(`/api/cases/${encodeURIComponent(caseId)}/events`, { withCredentials: true });
    source.onmessage = (m) => {
      const e = JSON.parse(m.data) as LiveEvent;
      setEvents((all) => [...all, e]);
      onEvent?.(e);
    };
    return () => source.close();
  }, [caseId]); // eslint-disable-line react-hooks/exhaustive-deps
  return events;
}
