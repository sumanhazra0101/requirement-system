import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "react-router";
import type { Person } from "../api/client";
import { MeContext } from "../components/RoleGate";
import { API } from "./mockApi";

export const REVIEWER = API["/api/me"] as Person;
export const SUBMITTER = API["me_submitter"] as Person;

/** Render one screen at a URL, signed in as `me`. */
export function renderAt(url: string, pattern: string, screen: ReactNode, me: Person = REVIEWER) {
  return render(
    <MeContext.Provider value={me}>
      <MemoryRouter initialEntries={[url]}><Routes><Route path={pattern} element={screen} /></Routes></MemoryRouter>
    </MeContext.Provider>,
  );
}
