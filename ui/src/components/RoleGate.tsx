import { createContext, useContext, type ReactNode } from "react";
import type { Person } from "../api/client";

export const MeContext = createContext<Person | null>(null);
export const useMe = () => useContext(MeContext);
export const hasRole = (me: Person | null, roles: string[]) => !!me && me.roles.some((r) => roles.includes(r));

/** Shows its children only to someone holding one of `roles`; hides actions a role can't take. */
export function RoleGate({ roles, children, otherwise = null }: { roles: string[]; children: ReactNode; otherwise?: ReactNode }) {
  return <>{hasRole(useMe(), roles) ? children : otherwise}</>;
}
