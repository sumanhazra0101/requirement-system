"""Sign-in as a demo user from config/people.yaml (no passwords), the session cookie, roles, and the audit of writes.
The cookie is `<person_id>.<HMAC>`, signed with a key from REQAGENT_SESSION_KEY or a random one per process
(restarting the backend signs everyone out). Who may read content follows the case's classification (master §6)."""
import hashlib
import hmac
import os
import secrets
from functools import cache

from fastapi import Depends, HTTPException, Request, Response

from reqagent.api.schemas import Person
from reqagent.config.loader import load_people
from reqagent.ingestion.gateway import ROOT

COOKIE = "reqagent_session"
KEY = (os.environ.get("REQAGENT_SESSION_KEY") or secrets.token_hex(32)).encode()
CONTENT_ROLES = {"requirement_owner", "auditor"}  # may read restricted cases and every step record's input and output
OPEN_CLASSES = {"public", "internal"}  # any signed-in person may read these cases' documents


@cache
def people() -> dict[str, Person]:
    return {p.person_id: Person(person_id=p.person_id, name=p.name, roles=p.roles)
            for p in load_people(ROOT / "config" / "people.yaml").values()}


def _sign(person_id: str) -> str:
    return hmac.new(KEY, person_id.encode(), hashlib.sha256).hexdigest()


def set_session(response: Response, person_id: str) -> None:
    response.set_cookie(COOKIE, f"{person_id}.{_sign(person_id)}", httponly=True, samesite="strict", path="/")


def clear_session(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")


def current_person(request: Request) -> Person:
    person_id, _, sig = request.cookies.get(COOKIE, "").rpartition(".")
    if not person_id or not hmac.compare_digest(sig, _sign(person_id)) or person_id not in people():
        raise HTTPException(401, "sign in first")
    return people()[person_id]


def require_role(*roles: str):
    """A dependency: the signed-in person, who must hold one of `roles` (any role when none are given)."""
    def check(person: Person = Depends(current_person)) -> Person:
        if roles and not set(roles) & set(person.roles):
            raise HTTPException(403, f"needs one of: {', '.join(roles)}")
        return person
    return check


def may_read(person: Person, classification: str) -> bool:
    return classification in OPEN_CLASSES or bool(CONTENT_ROLES & set(person.roles))


def may_read_steps(person: Person) -> bool:
    return bool(CONTENT_ROLES & set(person.roles))


def audit(pool, person: Person | str, action: str, target: str) -> None:
    """Who did what to which ID. IDs only, never content."""
    with pool.connection() as conn:
        conn.execute("INSERT INTO app.api_audit (person_id, action, target) VALUES (%s, %s, %s)",
                     (person if isinstance(person, str) else person.person_id, action, target))
