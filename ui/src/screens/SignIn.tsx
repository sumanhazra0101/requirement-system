import { api, roleName, useApi, type Person } from "../api/client";
import ui from "../components/ui.module.css";

/** Pick a demo user: no passwords in the prototype. */
export function SignIn({ onSignedIn }: { onSignedIn: (p: Person) => void }) {
  const { data: people, error } = useApi<Person[]>("/api/people");
  const signIn = async (p: Person) => onSignedIn(await api<Person>("/api/session", { method: "POST", body: JSON.stringify({ person_id: p.person_id }) }));
  return (
    <div style={{ maxWidth: 640, margin: "48px auto", padding: "0 16px" }}>
      <h1>Requirement Analysis Agent</h1>
      <p className={ui.note}>Sign in as one of the demo users. Each has the roles shown; what you can see and do follows them.</p>
      {error && <p className={ui.error}>{error.message}</p>}
      <table className={ui.table}>
        <thead><tr><th>Person</th><th>Roles</th><th /></tr></thead>
        <tbody>
          {people?.map((p) => (
            <tr key={p.person_id}>
              <td>{p.name}</td>
              <td>{p.roles.map(roleName).join(", ")}</td>
              <td><button className={ui.button} onClick={() => signIn(p)}>Sign in as {p.name}</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
