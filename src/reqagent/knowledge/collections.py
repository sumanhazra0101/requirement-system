"""The knowledge collections, from config/knowledge.yaml (plan Task K.1). `case` and `past_data` are always present;
every reader must be a defined agent."""
from pathlib import Path

import yaml

from reqagent.knowledge.schemas import Collection

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "knowledge.yaml"
AGENTS = ROOT / "config" / "agents"
BUILT_IN = ("case", "past_data")  # filled by ingestion and the context layer, searched with case.search and past_data.search


def agent_ids(agents_dir: Path = AGENTS) -> set[str]:
    return {yaml.safe_load(p.read_text())["agent_id"] for p in Path(agents_dir).glob("*.yaml")}


def load_collections(path: Path = CONFIG, agents_dir: Path = AGENTS) -> dict[str, Collection]:
    cols = [Collection.model_validate(c) for c in yaml.safe_load(Path(path).read_text())["collections"]]
    by_name = {c.name: c for c in cols}
    if len(by_name) != len(cols):
        raise ValueError("a collection is defined twice")
    if missing := [n for n in BUILT_IN if n not in by_name]:
        raise ValueError(f"built-in collections missing: {missing}")
    known = agent_ids(agents_dir)
    for c in cols:
        if unknown := sorted(set(c.readers) - known):
            raise ValueError(f"collection {c.name}: unknown reader agents {unknown}")
    return by_name
