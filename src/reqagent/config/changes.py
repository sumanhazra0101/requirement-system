"""Proposed configuration and policy changes: a second person with the same role approves before the file is written."""
from dataclasses import dataclass
from pathlib import Path

from reqagent.config.loader import Person

ROLE_FOR = {"config": "config_maintainer", "policies": "policy_owner"}


class ChangeError(PermissionError):
    pass


@dataclass(frozen=True)
class Change:
    path: str  # relative to the project root, e.g. "config/vague_terms.yaml"
    content: str
    proposed_by: str
    role: str


def _role(path: str) -> str:
    return ROLE_FOR[path.split("/")[0]]


def propose_change(root: Path, path: str, content: str, *, by: str, people: dict[str, Person]) -> Change:
    role = _role(path)
    if role not in people[by].roles:
        raise ChangeError(f"{by} lacks {role}")
    if not (Path(root) / path).resolve().is_relative_to(Path(root).resolve()):
        raise ChangeError("path outside the project")
    return Change(path, content, by, role)


def approve_change(root: Path, change: Change, *, by: str, people: dict[str, Person]) -> None:
    if by == change.proposed_by:
        raise ChangeError("the proposer can't approve their own change")
    if change.role not in people[by].roles:
        raise ChangeError(f"{by} lacks {change.role}")
    root = Path(root)
    (root / change.path).write_text(change.content)
    if change.path.startswith("config/"):
        v = root / "config" / "VERSION"
        major, minor, patch = v.read_text().strip().split(".")
        v.write_text(f"{major}.{minor}.{int(patch) + 1}\n")
