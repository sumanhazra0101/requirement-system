"""Scenario files: what each fake layer answers, round by round."""
from pathlib import Path
from typing import Literal

import yaml

from reqagent.core.envelope import Strict

DIR = Path(__file__).parent / "scenarios"


class ScenarioTask(Strict):
    task_id: str
    topic_id: str
    need_id: str
    agent: str
    depends_on: list[str] = []


class ContextOutcome(Strict):
    tasks: list[ScenarioTask]
    open_question_ids: list[str] = []


class ReviewOutcome(Strict):
    decision: Literal["approved", "rejected", "closed"]
    feedback: list[dict] = []
    close_reason: str | None = None


class Round(Strict):
    context: ContextOutcome | None = None
    agents: dict[str, str] = {}  # task_id -> answered | not_found | needs_human | failed:<reason_code>
    consolidation: str = "completed"
    publish: Literal["ok", "fail"] = "ok"
    review: ReviewOutcome
    holds: list[list[dict]] = []  # each consolidation pass of the round that stops: its findings (finding_id, class, req_id, location)
    hold_decisions: list[list[dict]] = []  # the class owner's decisions, one list per hold (finding_id, decision, comment|reason)


class Scenario(Strict):
    case_id: str
    trace_id: str
    packages: list[str]
    rounds: list[Round]


def load_scenario(name: str) -> Scenario:
    return Scenario.model_validate(yaml.safe_load((DIR / f"{name}.yaml").read_text()))
