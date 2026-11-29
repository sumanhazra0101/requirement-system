"""Collections in configuration (plan Task K.1)."""
import shutil

import pytest
import yaml

from reqagent.config.changes import ChangeError, approve_change, propose_change
from reqagent.config.loader import load_people
from reqagent.knowledge.collections import CONFIG, load_collections
from tests.capabilities.fakes import ROOT

CORPUS = ["company", "customers", "products", "compliance", "market"]


def write(tmp_path, collections) -> str:
    path = tmp_path / "knowledge.yaml"
    path.write_text(yaml.safe_dump({"collections": collections}))
    return path


def test_builtin_collections_present(tmp_path):
    cols = load_collections()
    assert {"case", "past_data", *CORPUS} == set(cols)
    assert cols["case"].readers == cols["past_data"].readers == []  # searched through their own calls, not knowledge.search
    assert cols["products"].readers == ["precedent", "external_research", "live_system_verifier"]  # the agreed readers
    assert all(cols[n].classification == "public" for n in CORPUS)
    raw = yaml.safe_load(CONFIG.read_text())["collections"]
    with pytest.raises(ValueError, match="past_data"):
        load_collections(write(tmp_path, [c for c in raw if c["name"] != "past_data"]))


def test_unknown_reader_agent_refused(tmp_path):
    raw = yaml.safe_load(CONFIG.read_text())["collections"]
    products = next(c for c in raw if c["name"] == "products")
    products["readers"] = ["precedent"]
    assert load_collections(write(tmp_path, raw))["products"].readers == ["precedent"]
    products["readers"] = ["precedent", "no_such_agent"]
    with pytest.raises(ValueError, match="no_such_agent"):
        load_collections(write(tmp_path, raw))


def test_collection_change_needs_second_approver(tmp_path):
    (tmp_path / "config").mkdir()
    shutil.copy(CONFIG, tmp_path / "config" / "knowledge.yaml")
    (tmp_path / "config" / "VERSION").write_text("1.0.0\n")
    people = load_people(ROOT / "config" / "people.yaml")
    raw = yaml.safe_load(CONFIG.read_text())
    before = load_collections(tmp_path / "config" / "knowledge.yaml")["products"].readers
    next(c for c in raw["collections"] if c["name"] == "products")["readers"] = ["precedent"]
    change = propose_change(tmp_path, "config/knowledge.yaml", yaml.safe_dump(raw), by="u-maint-1", people=people)
    with pytest.raises(ChangeError):
        approve_change(tmp_path, change, by="u-maint-1", people=people)
    assert load_collections(tmp_path / "config" / "knowledge.yaml")["products"].readers == before  # unchanged
    approve_change(tmp_path, change, by="u-maint-2", people=people)
    assert load_collections(tmp_path / "config" / "knowledge.yaml")["products"].readers == ["precedent"]
    assert (tmp_path / "config" / "VERSION").read_text() == "1.0.1\n"
