import { useCallback, useEffect, useState } from "react";
import type { components } from "./types.gen";

export type S = components["schemas"];
export type Person = S["Person"];
export type Graph = S["Graph"];

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

/** fetch against the backend with the session cookie; JSON in, JSON out. */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = init.body && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : undefined;
  const r = await fetch(path, { credentials: "same-origin", headers, ...init });
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new ApiError(r.status, typeof body.detail === "string" ? body.detail : r.statusText);
  }
  return r.json() as Promise<T>;
}

export async function text(path: string): Promise<string> {
  const r = await fetch(path, { credentials: "same-origin" });
  if (!r.ok) throw new ApiError(r.status, (await r.json().catch(() => ({}))).detail ?? r.statusText);
  return r.text();
}

/** One GET, with a reload. `path` null waits. */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<ApiError>();
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!path) return;
    let live = true;
    api<T>(path).then((d) => { if (live) { setData(d); setError(undefined); } })
      .catch((e) => { if (live) setError(e); });
    return () => { live = false; };
  }, [path, tick]);
  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, reload };
}

export const roleName = (role: string) => role.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
