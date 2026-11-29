"""The revision plan (architecture-overview.md §4.8, step 12): built by rule from each feedback point's type
(config/feedback_types.yaml) and the requirement's provenance (topics and tasks, IDs only), never from the comment
text. The orchestrator posts it to the review channel before it runs (arrow 19).

- consolidate_only (answer, edit, remove, accept_flag): one action; consolidation uses the feedback.
- rerun_task (recheck): the requirement's tasks run again as new tasks. A recheck is about a fact that may be out of
  date, so the tasks re-run are those whose agents read changing facts (`rerun_agents` in the rule); a requirement
  with none re-runs every task behind it.
- revise_context (missing_or_wrong, add): a scoped context.revise, on the requirement's topics, or a new topic.
"""
from reqagent.core import ids
from reqagent.core import messages as m

TARGET_OF = {"req_id": "req_ids", "question_id": "question_ids", "policy_id": "policy_ids", "policy_flag": "policy_ids",
             "topic_id": "topic_ids"}


def _targets(points: list[dict]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for f in points:
        for name, value in (f.get("about") or {}).items():
            if name in TARGET_OF and value not in out.setdefault(TARGET_OF[name], []):
                out[TARGET_OF[name]].append(value)
    return dict(sorted(out.items(), key=lambda kv: ["question_ids", "req_ids", "policy_ids", "topic_ids"].index(kv[0])))


def _next_numbers(case_id: str, tasks: dict[str, str]) -> dict[str, int]:
    """The next free number per agent, after every task ID the case already uses."""
    nums: dict[str, int] = {}
    for task_id, agent in tasks.items():
        n = int(task_id.rsplit("-", 1)[1])
        nums[agent] = max(nums.get(agent, 0), n)
    return nums


def build_plan(*, case_id: str, round_: int, review_id: str, feedback: list[dict], provenance: dict, tasks: dict[str, str],
               config, channels: list[dict], failed: list[str] = ()) -> m.RevisionPlan:
    """`feedback`: the decision's points as {feedback_id, type, about}; `tasks`: every task ID of the case -> its agent;
    `failed`: tasks that failed in earlier rounds, sent again in this one from their checkpoint (§4.5 step 4)."""
    rules, reqs = config.feedback_types, provenance.get("requirements", {})
    by_action: dict[str, list[dict]] = {}
    for f in feedback:
        by_action.setdefault(rules[f["type"]].action, []).append(f)

    actions: list[m.RevisionAction] = []
    numbers = _next_numbers(case_id, tasks)
    rerun: dict[str, list[str]] = {}  # task -> the feedback that re-runs it
    for f in by_action.get("rerun_task", []):
        req = reqs.get((f.get("about") or {}).get("req_id"), {})
        behind = [t for t in req.get("task_ids", []) if t in tasks]
        if not behind:  # no agent finding backs it: re-read its topic, so new needs become new tasks for the agents
            by_action.setdefault("revise_context", []).append(f)
            continue
        stale = [t for t in behind if tasks[t] in rules[f["type"]].rerun_agents]
        for t in stale or behind:
            rerun.setdefault(t, []).append(f["feedback_id"])
    for task_id in failed:  # §4.5 step 4: no feedback needed
        rerun.setdefault(task_id, [])
    for task_id, fb_ids in rerun.items():
        agent = tasks[task_id]
        numbers[agent] = numbers.get(agent, 0) + 1
        req_ids = [r for r, p in reqs.items() if task_id in p.get("task_ids", []) and any(
            (f.get("about") or {}).get("req_id") == r for f in feedback if f["feedback_id"] in fb_ids)]
        actions.append(m.RevisionAction(action_id=f"a{len(actions) + 1}", action="rerun_task", feedback_ids=fb_ids,
                                        targets={"req_ids": req_ids, "task_ids": [task_id]},
                                        new_task_id=ids.task_id(case_id, agent, numbers[agent])))
    for f in by_action.get("revise_context", []):
        about = f.get("about") or {}
        new_topic = f["type"] == "add"
        req_id = about.get("req_id")
        scope = m.RevisionScope(topic_ids=[] if new_topic else list(reqs.get(req_id, {}).get("topic_ids", [])),
                                req_ids=[req_id] if req_id and not new_topic else [], new_topic=new_topic)
        actions.append(m.RevisionAction(action_id=f"a{len(actions) + 1}", action="revise_context",
                                        feedback_ids=[f["feedback_id"]], targets=_targets([f]), scope=scope))
    if points := by_action.get("consolidate_only"):
        actions.append(m.RevisionAction(action_id=f"a{len(actions) + 1}", action="consolidate_only",
                                        feedback_ids=[f["feedback_id"] for f in points], targets=_targets(points)))
    return m.RevisionPlan(
        command="revision.plan", revision_id=f"rvp-{case_id}-r{round_}", case_id=case_id, round=round_, from_review_id=review_id,
        actions=actions, brain_started=any(a.action == "revise_context" for a in actions),
        reused={"task_ids": [t for t in tasks if t not in rerun]},
        then=f"consolidation.run, round {round_}, with all round {round_ - 1} feedback",
        posted_to=[m.Channel(**c) for c in channels])
