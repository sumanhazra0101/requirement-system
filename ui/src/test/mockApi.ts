import { vi } from "vitest";
import fixtures from "./api.json";

export const API = fixtures as Record<string, unknown>;
export const CASE = "RC-2026-0142";
type Handler = unknown | ((init: RequestInit) => unknown);

/** A fake fetch: "METHOD path" or "path" -> body (or a function of the request). Unknown paths are 404. */
export function mockApi(routes: Record<string, Handler> = {}) {
  const calls: { path: string; init: RequestInit }[] = [];
  vi.stubGlobal("fetch", vi.fn(async (path: string, init: RequestInit = {}) => {
    calls.push({ path, init });
    const hit = routes[`${init.method ?? "GET"} ${path}`] ?? routes[path];
    if (hit === undefined) return new Response(JSON.stringify({ detail: "not found" }), { status: 404 });
    const v = typeof hit === "function" ? (hit as (i: RequestInit) => unknown)(init) : hit;
    if (v instanceof Response) return v;
    return new Response(typeof v === "string" ? v : JSON.stringify(v), { status: 200 });
  }));
  return calls;
}

/** A fake EventSource the test pushes events into. */
export class FakeEventSource {
  static last: FakeEventSource | undefined;
  onmessage: ((m: { data: string }) => void) | null = null;
  constructor(public url: string) { FakeEventSource.last = this; }
  emit(data: object) { this.onmessage?.({ data: JSON.stringify(data) }); }
  close() {}
}
