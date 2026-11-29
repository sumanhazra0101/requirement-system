import { useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useMatch } from "react-router";
import { api, roleName, useApi, type Person } from "./api/client";
import styles from "./App.module.css";
import { MeContext, RoleGate } from "./components/RoleGate";
import { CaseDetail } from "./screens/CaseDetail";
import { Cases } from "./screens/Cases";
import { Documents } from "./screens/Documents";
import { Flow } from "./screens/Flow";
import { Hold } from "./screens/Hold";
import { Evals } from "./screens/Evals";
import { Knowledge } from "./screens/Knowledge";
import { Review } from "./screens/Review";
import { SignIn } from "./screens/SignIn";
import { Submit } from "./screens/Submit";
import { Traces } from "./screens/Traces";

export function App() {
  const [me, setMe] = useState<Person | null>();
  useEffect(() => { api<Person>("/api/me").then(setMe).catch(() => setMe(null)); }, []);
  if (me === undefined) return <p style={{ padding: 16 }}>Loading…</p>;
  if (me === null) return <SignIn onSignedIn={setMe} />;
  return (
    <MeContext.Provider value={me}>
      <Layout me={me} onSwitch={setMe}>
        <Routes key={me.person_id}>
          <Route path="/" element={<Navigate to="/cases" replace />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/cases/:caseId" element={<CaseDetail />} />
          <Route path="/cases/:caseId/flow" element={<Flow />} />
          <Route path="/cases/:caseId/documents" element={<Documents />} />
          <Route path="/cases/:caseId/review" element={<Review />} />
          <Route path="/cases/:caseId/traces" element={<Traces />} />
          <Route path="/holds/:holdId" element={<Hold />} />
          <Route path="/submit" element={<Submit />} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/evals" element={<Evals />} />
          <Route path="*" element={<p>Nothing here.</p>} />
        </Routes>
      </Layout>
    </MeContext.Provider>
  );
}

function Layout({ me, onSwitch, children }: { me: Person; onSwitch: (p: Person | null) => void; children: React.ReactNode }) {
  const people = useApi<Person[]>("/api/people").data ?? [];
  const caseId = useMatch("/cases/:caseId/*")?.params.caseId;
  const switchTo = async (personId: string) => onSwitch(await api<Person>("/api/session", { method: "POST", body: JSON.stringify({ person_id: personId }) }));
  const signOut = async () => { await api("/api/session", { method: "DELETE" }); onSwitch(null); };
  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <span className={styles.brand}>Requirement Analysis Agent</span>
        <span className={styles.who}>
          <span data-testid="who">{me.name} · {me.roles.map(roleName).join(", ")}</span>
          <label>
            Switch to{" "}
            <select aria-label="Switch user" value={me.person_id} onChange={(e) => switchTo(e.target.value)}>
              {people.map((p) => <option key={p.person_id} value={p.person_id}>{p.name} ({p.roles.map(roleName).join(", ")})</option>)}
            </select>
          </label>
          <button onClick={signOut}>Sign out</button>
        </span>
      </header>
      <nav className={styles.nav}>
        <NavLink to="/cases" end>Cases</NavLink>
        <RoleGate roles={["submitter"]}><NavLink to="/submit">Submit a package</NavLink></RoleGate>
        <NavLink to="/knowledge">Knowledge base</NavLink>
        <NavLink to="/evals">Evals</NavLink>
        {caseId && (
          <>
            <div className={styles.navHead}>{caseId}</div>
            <NavLink to={`/cases/${caseId}/flow`}>Live flow</NavLink>
            <NavLink to={`/cases/${caseId}`} end>Runs and timeline</NavLink>
            <NavLink to={`/cases/${caseId}/documents`}>Documents</NavLink>
            <NavLink to={`/cases/${caseId}/review`}>Review</NavLink>
            <NavLink to={`/cases/${caseId}/traces`}>Traces</NavLink>
          </>
        )}
      </nav>
      <main className={styles.main}>{children}</main>
    </div>
  );
}
