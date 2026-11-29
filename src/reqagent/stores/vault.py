"""Token vault: the real value behind every personal-data token, encrypted with Fernet under the Keychain's
`vault_key`. Tokens are keyed hashes, so the same value always gets the same token, and the same person the same
participant ID, in every case (ingestion-layer-spec.md §3, §7 hop 5). Only a privacy owner or the ingestion service
may resolve a token."""
import hashlib
import hmac
from pathlib import Path

from cryptography.fernet import Fernet

from reqagent.config.loader import load_people
from reqagent.core.settings import MissingSecret, get_secret

KINDS = {"email": ("EMAIL", "e"), "person": ("PERSON", "p"), "phone": ("PHONE", "ph")}
RESOLVERS = {"svc:ingestion"}  # services allowed to resolve; people need the privacy_owner role
PEOPLE = Path(__file__).resolve().parents[3] / "config" / "people.yaml"


def _normal(value: str, kind: str) -> str:
    v = " ".join(value.split())
    if kind == "phone":
        return "".join(c for c in v if c.isdigit() or c == "+")
    return v.lower()


class Vault:
    def __init__(self, pool):
        key = get_secret("vault_key")
        if not key:
            raise MissingSecret("vault_key is not set: run `reqagent secrets set vault_key` with a Fernet key")
        self.pool = pool
        self._fernet = Fernet(key)
        self._hmac_key = hashlib.sha256(b"reqagent-token|" + key.encode()).digest()

    def _hex(self, value: str, kind: str) -> str:
        # ponytail: 6 hex digits as in the spec's tokens; collisions start around a few thousand values, widen if needed
        return hmac.new(self._hmac_key, f"{kind}|{_normal(value, kind)}".encode(), hashlib.sha256).hexdigest()[:6]

    def token(self, value: str, kind: str) -> str:
        label, short = KINDS[kind]
        return f"<{label}:{short}_{self._hex(value, kind)}>"

    def participant_id(self, name: str) -> str:
        """Derived from the person's token, so a person has one ID everywhere."""
        # ponytail: keyed on the normalised name, so two people with the same name share an ID; key on email if that bites
        return f"pt_{self._hex(name, 'person')}"

    def put(self, value: str, kind: str, *, case_id: str, classification: str) -> str:
        token = self.token(value, kind)
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.vault_tokens (token, case_id, kind, value_enc, classification)
                            VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                         (token, case_id, kind, self._fernet.encrypt(value.strip().encode()), classification))
        return token

    def resolve(self, token: str, actor: str) -> str:
        if actor not in RESOLVERS:
            person = load_people(PEOPLE).get(actor)
            if not person or "privacy_owner" not in person.roles:
                raise PermissionError(f"{actor} may not resolve vault tokens")
        with self.pool.connection() as conn:
            row = conn.execute("SELECT value_enc FROM app.vault_tokens WHERE token = %s LIMIT 1", (token,)).fetchone()
        if row is None:
            raise KeyError(token)
        return self._fernet.decrypt(bytes(row[0])).decode()
