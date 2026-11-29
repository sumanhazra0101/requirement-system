"""Reads the master architecture straight from docs/architecture-overview.md and its sequence diagram,
so the conformance tests check the orchestrator against the spec itself, not a copy of it."""
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2] / "docs"
MASTER = DOCS / "architecture-overview.md"
DIAGRAM = DOCS / "img" / "architecture-orchestrator.mmd"
PARTICIPANTS = {"ING": "ingestion", "ORC": "orchestrator", "CTX": "context", "MAL": "agents", "CON": "consolidation",
                "OWN": "class_owner", "PUB": "publisher", "HUM": "human_review", "ARC": "case_archive"}
MESSAGE = re.compile(r"[a-z]+(?:\.[a-z_]+)+")


@dataclass(frozen=True)
class Arrow:
    n: int  # the number Mermaid's autonumber gives it
    frm: str
    to: str
    message: str


@dataclass(frozen=True)
class Step:
    step: str
    messages: tuple[str, ...]


@dataclass(frozen=True)
class Rule:
    id: str
    text: str


@cache
def arrows() -> list[Arrow]:
    out = []
    for line in DIAGRAM.read_text().splitlines():
        m = re.match(r"\s*(\w+)->>(\w+):\s*(.+)", line)
        if m:
            out.append(Arrow(len(out) + 1, PARTICIPANTS[m[1]], PARTICIPANTS[m[2]], MESSAGE.match(m[3]).group(0)))
    return out


def _section(title: str) -> str:
    text = MASTER.read_text()
    start = text.index(title)
    nxt = re.search(r"\n#{2,3} ", text[start + len(title):])
    return text[start: start + len(title) + (nxt.start() if nxt else len(text))]


def _table_after(text: str, marker: str) -> list[list[str]]:
    """The data rows of the first table at or after the marker (the header row is the marker's own line or the first row)."""
    lines = text[text.index(marker):].splitlines()
    rows = []
    for line in lines:
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not set(cells[0]) <= set("-: "):
            rows.append(cells)
    return rows[1:]  # without the header row


@cache
def flow_table() -> list[Step]:
    rows = _table_after(_section("## 3. Flow of one case"), "| # | From")
    return [Step(r[0], tuple(MESSAGE.findall(" ".join(re.findall(r"`([^`]+)`", r[2]))))) for r in rows]


@cache
def state_tables() -> dict[str, list[str]]:
    sec = _section("### 4.3 The run record and the case record")
    first = lambda rows: [re.findall(r"`([^`]+)`", r[0])[0] for r in rows]  # noqa: E731
    return {"run": first(_table_after(sec, "**Run states:**")), "case": first(_table_after(sec, "**Case states:**"))}


@cache
def task_states() -> set[str]:
    sec = _section("### 4.3 The run record and the case record")
    sentence = sec[sec.index("**Task states**"):].split("A task is **closed**")[0]
    return set(re.findall(r"`([a-z_]+)`", sentence))


@cache
def rules() -> list[Rule]:
    rows = _table_after(_section("### 4.4 Rules"), "| Rule | Why |")
    return [Rule(f"R{i:02d}", r[0]) for i, r in enumerate(rows, 1)]
