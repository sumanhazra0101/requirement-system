import shutil
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from reqagent.config.loader import Policy, load_config, load_people, load_policies
from reqagent.config.changes import ChangeError, approve_change, propose_change

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"
POLICIES = ROOT / "policies"


def test_load_dataset_config():
    cfg = load_config(CONFIG)
    assert cfg.release == "2026.11.0" and len(cfg.version) == 12
    assert cfg.playbook.id == "calls_to_brd_erd@1.0.0"
    assert cfg.playbook.settings.window_max_parts == 50
    assert {n.need for n in cfg.needs.catalogue} == {"system_state", "prior_decision", "unknown_term", "external_fact", "confirmation"}
    assert cfg.needs.handled_by("confirmation") is None
    assert cfg.needs.handled_by("system_state") == "live_system_verifier"
    assert cfg.feedback_types["recheck"].action == "rerun_task"
    assert cfg.stopping_classes["personal_data"].owner_role == "privacy_owner"
    assert cfg.glossaries[0].product_area == "GenAI DLP"


def test_policy_check_types():
    for t in ("numeric_limit", "allowed_values", "forbidden_values", "text"):
        assert t in Policy.model_fields["check"].annotation.model_fields["type"].annotation.__args__
    with pytest.raises(ValidationError):
        Policy.model_validate(_policy(check={"type": "regex"}))


def test_rule_policy_without_field_rejected():
    with pytest.raises(ValidationError):
        Policy.model_validate(_policy(check={"type": "numeric_limit", "max": 20}))
    with pytest.raises(ValidationError):
        Policy.model_validate(_policy(check={"type": "allowed_values", "field": "channel"}))


def test_policy_versions_kept():
    reg = load_policies(POLICIES)
    assert reg.get("POL-COM-004", "2").check.max == 25
    assert reg.get("POL-COM-004", "3").check.max == 20
    assert reg.active("POL-COM-004", date(2026, 3, 1)).version == "3"
    assert reg.active("POL-COM-004", date(2025, 6, 1)).version == "2"
    assert reg.get("POL-SEC-017", "4").check.type == "text"


def test_limits_have_every_named_threshold():
    lim = load_config(CONFIG).limits
    # master §4.7
    assert (lim.case.review_rounds, lim.case.parallel_runs, lim.case.model_calls, lim.case.tool_calls) == (3, 5, 400, 600)
    assert lim.round.tasks == 30 and lim.task.attempts == 3
    assert lim.task.deadline_minutes == {"precedent": 5, "live_system_verifier": 5, "external_research": 15, "policy": 10}
    assert (lim.review.reminder_days, lim.review.escalate_days) == (1, 3)
    assert (lim.tool.timeout_seconds, lim.tool.retries) == (20, 2)
    # GAP-013
    t = lim.thresholds
    for name in ("context_run_deadline_minutes", "image_megapixels", "zip_ratio", "injection_cutoff",
                 "low_confidence", "search_max_results", "search_max_tokens", "calls_per_second_per_system",
                 "backoff_seconds", "hold_timeout_hours"):
        assert getattr(t, name) is not None
    assert t.chars_per_kb["text"] > 0


def test_change_needs_second_approver(tmp_path):
    root = _copy(tmp_path)
    people = load_people(CONFIG / "people.yaml")
    ch = propose_change(root, "config/vague_terms.yaml", "terms: [fast]\n", by="u-maint-1", people=people)
    with pytest.raises(ChangeError):
        approve_change(root, ch, by="u-maint-1", people=people)  # proposer can't approve
    with pytest.raises(ChangeError):
        approve_change(root, ch, by="u-sub-1", people=people)  # not a config_maintainer


def test_approved_change_bumps_version(tmp_path):
    root = _copy(tmp_path)
    people = load_people(CONFIG / "people.yaml")
    before = load_config(root / "config")
    ch = propose_change(root, "config/vague_terms.yaml", "terms: [fast, quick]\n", by="u-maint-1", people=people)
    approve_change(root, ch, by="u-maint-2", people=people)
    after = load_config(root / "config")
    assert after.vague_terms == ["fast", "quick"]
    assert after.release == "2026.11.1" and after.version != before.version


def _policy(**over):
    p = {"policy_id": "POL-X-1", "version": "1", "kind": "commercial", "title": "t", "statement": "s",
         "scope": {"case_types": ["*"], "product_areas": ["*"], "regions": ["*"]},
         "check": {"type": "text"}, "owner": "finance", "effective_from": "2026-01-01"}
    p.update(over)
    return p


def _copy(tmp_path):
    shutil.copytree(CONFIG, tmp_path / "config")
    shutil.copytree(POLICIES, tmp_path / "policies")
    return tmp_path
