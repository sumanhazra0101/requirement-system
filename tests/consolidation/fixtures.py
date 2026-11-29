"""Case RC-2026-0142, round 1, as the consolidation layer finds it: case memory as the context layer leaves it, the four
result documents in the case store, and the model's answers. Everything is taken from the consolidation spec's own worked
examples (consolidation-layer-spec.md §3), so the layer is tested against exactly what the spec says it gets and gives."""
import copy
import functools
import hashlib
import json

from reqagent.agents.schemas import RESULT_MODELS
from reqagent.config.loader import load_config, load_policies
from reqagent.context import schemas as cs
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.schema_registry import ROOT, spec_examples

CASE = "RC-2026-0142"
SPEC = "consolidation-layer-spec.md"
POLICIES = load_policies(ROOT / "policies")


@functools.cache
def config():
    return load_config(ROOT / "config")


def spec(ref: str):
    """A worked example of the consolidation spec, by heading and position."""
    return copy.deepcopy(next(e.data for e in spec_examples([SPEC]) if e.ref == f"{SPEC}#{ref}"))


def drop_none(data):
    """The spec's examples leave out empty optional fields (null, []); compare without them."""
    if isinstance(data, dict):
        return {k: drop_none(v) for k, v in data.items() if v is not None and v != []}
    return [drop_none(v) for v in data] if isinstance(data, list) else data


def run_command(round_: int = 1) -> m.ConsolidationRun:
    return m.ConsolidationRun.model_validate(spec("K1 Intake#1" if round_ == 1 else "5. Revision rounds#1"))


# --- case memory, as the context layer leaves it --------------------------------------------------------------------
CISO = {"label": "SPEAKER_2", "proposed_participant": "pt_51c0e9", "org": "Globex", "side": "customer", "role": "CISO",
        "confidence": 0.64, "status": "proposed"}
DIRECTOR = {"label": "SPEAKER_1", "proposed_participant": "pt_2b81d4", "org": "Northwind", "side": "internal",
            "role": "Director of Product", "confidence": 0.71, "status": "proposed"}
CALL, PRD, SLACK = "call_globex_2026-10-14.mp3", "prd_v0.3.md", "slack_proj-genai-dlp.json"
PARTS = {  # part_id: (source, text, locator, speaker)
    "part_4be1c09d_e1_0042": (CALL, "Prompts with source code can't leave the browser. For us blocking is a must, logging is not enough.",
                              {"start": "00:14:41.200", "end": "00:14:49.900"}, CISO),
    "part_4be1c09d_e1_0047": (CALL, "And the blocking you showed, is that tracked somewhere?", {"start": "00:15:55.000"}, CISO),
    "part_4be1c09d_e1_0048": (CALL, "Is that covered under DLP-482? I'll check.", {"start": "00:16:02.100"}, DIRECTOR),
    "part_4be1c09d_e1_0063": (CALL, "As we agreed last quarter, logging is fine for internal tools.", {"start": "00:25:31.000"}, DIRECTOR),
    "part_4be1c09d_e1_0101": (CALL, "Does your engine also cover the new Copilot Workspace plugin?", {"start": "00:33:02.000"}, CISO),
    "part_4be1c09d_e1_0122": (CALL, "Is Copilot Workspace tracked in DLP-517?", {"start": "00:35:18.200"}, CISO),
    "part_4be1c09d_e1_0158": (CALL, "Do we block or only warn for contractors?", {"start": "00:38:40.000"}, CISO),
    "part_a91f03be_e1_0014": (PRD, "Block uploads of source code to GenAI tools (tracked in DLP-482).",
                              {"heading_path": ["Scope", "Enforcement"], "line_start": 14}, None),
    "part_77ad31f0_e1_0094": (SLACK, "FYI DLP-482 is only about file uploads, not pasted prompts.", {"message_id": "1697358200.000700"}, None),
}
TASKS = {  # task_id: (topic_id, need_id, agent)
    "task-RC-2026-0142-live-0001": ("T4", "T4-n1", "live_system_verifier"),
    "task-RC-2026-0142-research-0001": ("T7", "T7-n1", "external_research"),
    "task-RC-2026-0142-live-0002": ("T7", "T7-n2", "live_system_verifier"),
    "task-RC-2026-0142-past-0001": ("T9", "T9-n1", "precedent"),
}


class Embedder:
    def embed(self, texts):
        return [[1.0] + [0.0] * 1023 for _ in texts]


PRD_FRONT_MATTER = ("part_a91f03be_e1_0001", '---\ntitle: "PRD: GenAI data loss prevention for Globex Bank"\nversion: 0.3 (draft)\n---')
PACKAGE = "pkg-2026-10-15-0007"


def parts() -> list[cs.StoredPart]:
    """The parts, and the PRD's front matter, which the text adapter keeps as a metadata part (ingestion spec §4)."""
    pid, text = PRD_FRONT_MATTER
    front = cs.StoredPart(part_id=pid, kind="text", source=PRD, text=text, llm_content=[{"type": "text", "text": text}],
                          locator={"heading_path": [], "line_start": 1, "line_end": 4}, visibility="metadata")
    return [cs.StoredPart(part_id=pid, kind="audio_clip" if src == CALL else "chat_message" if src == SLACK else "text",
                          source=src, text=text, llm_content=[{"type": "text", "text": text}], locator=loc, speaker=who)
            for pid, (src, text, loc, who) in PARTS.items()] + [front]


def stored_case() -> cs.StoredCase:
    """The case record as ingestion and the context layer leave it; the call's meeting comes from the calendar (ingestion
    spec §7 hop 2)."""
    from reqagent.ingestion.schemas import Account, Meeting, Metadata

    meeting = Meeting(meeting_id="mtg-globex-2026-10-14", file=CALL, title="Globex x Northwind: GenAI DLP requirements",
                      scheduled_at="2026-10-14T16:00:00Z")
    return cs.StoredCase(case_id=CASE, created_from=PACKAGE, classification="internal", l6_version="2026.11.0", packages=[PACKAGE],
                         metadata=Metadata(account=Account(account_id="crm-acc-00731", company="Globex"), product_area="GenAI DLP",
                                           meetings=[meeting]))


def package_objects() -> dict[str, dict]:
    """The package manifest and the call's file record (ingestion spec §4, §7 hop 4: 2,384 s), and the public page the
    research task stored (multi-agent spec §4.6 W7): its title and the section of the quoted block."""
    manifest = ids.manifest_key(CASE, PACKAGE)
    page = {"source_id": "src-1", "url": "https://docs.vendor.example/workspace-plugin", "page_key": ids.page_key(CASE, "task-RC-2026-0142-research-0001/src-1"),
            "fetched_at": "2026-10-15T09:19:12Z", "page_check": "pass", "task_id": "task-RC-2026-0142-research-0001",
            "blocks": [{"block_id": "b1", "locator": "heading 1", "text": "The Copilot Workspace plugin"},
                       {"block_id": "b2", "locator": "heading 2", "text": "What the plugin sends"},
                       {"block_id": "b3", "locator": "paragraph 1",
                        "text": "When enabled, the plugin sends repository content to the assistant service."}]}
    return {manifest: {"package_id": PACKAGE, "case_id": CASE, "status": "accepted",
                       "files": [{"artifact_id": "sha256:4be1c09d", "file_name": CALL, "status": "accepted",
                                  "record_key": "parts/sha256-4be1c09d.json"}]},
            manifest.removesuffix("manifest.json") + "parts/sha256-4be1c09d.json":
                {"artifact_id": "sha256:4be1c09d", "file_name": CALL, "detected_type": "audio/mpeg",
                 "extraction": {"method": "transcription", "adapter": "audio@1.0.0", "extraction_version": "e1",
                                "quality": {"confidence": 0.88, "duration_s": 2384}}},
            ids.page_key(CASE, "task-RC-2026-0142-research-0001/src-1"): page}


def topics_and_items() -> tuple[list[cs.Topic], list[cs.PassOneItem]]:
    topics, items = [], []
    for t in spec("K1 Intake#2")["topics"]:
        topics.append(cs.Topic(topic_id=t["topic_id"], label=t["label"], status="open", confidence=0.9,
                               members=[cs.Member(item_id=x["item_id"], quote=x["quote"]) for x in t["members"]]))
        items += [cs.PassOneItem(item_id=x["item_id"], part_ids=[x["part_id"]], quote=x["quote"], kind="need", need=None,
                                 inputs={}, confidence=0.9) for x in t["members"]]
    return topics, items


def seed_memory(memory) -> None:
    """Writes what the context layer keeps for the case: record, brief, parts, topics, items, tasks, open question."""
    from reqagent.ingestion.schemas import Account

    memory.put_case(stored_case())
    memory.put_brief(cs.CaseBrief(case_id=CASE, playbook="calls_to_brd_erd@1.0.0", account=Account(account_id="crm-acc-00731", company="Globex"),
                                  product_area="GenAI DLP", known_terms=cs.KnownTerms(from_glossary=[], from_history=[]),
                                  history=cs.History(), policy_index=[cs.PolicyIndexEntry(**p) for p in spec("K1 Intake#2")["policy_index"]]))
    memory.put_parts(CASE, "pkg-2026-10-15-0007", parts())
    topics, items = topics_and_items()
    memory.put_topics(CASE, topics, items)
    first = {t.topic_id: t.members[0] for t in topics}
    for task_id, (topic, need_id, agent) in TASKS.items():
        trig = cs.TriggeredBy(item_id=first[topic].item_id, part_id=PARTS_BY_ITEM[first[topic].item_id], quote=first[topic].quote)
        line = cs.DispatchLine(task_id=task_id, topic_id=topic, need_id=need_id, topic_label=topic, triggered_by=trig, need="system_state",
                               inputs={}, why="x", agent=agent, depends_on=[], status="ready")
        body = m.AgentTask(task_id=task_id, dispatch_id=f"dsp-{CASE}-01", topic_id=topic, depends_on=[], need=need_id, agent=agent,
                           inputs={}, evidence=[], tools=[], budget={}, reply_schema="reqagent.agent.verdicts/1.0",
                           policies=[sec017()] if topic == "T4" else [])  # the task builder's rule (context layer, D14)
        memory.put_task(CASE, line, body)
    trig = cs.TriggeredBy(item_id="w04-i02", part_id="part_4be1c09d_e1_0158", quote="Do we block or only warn for contractors?")
    memory.put_open_questions(CASE, [cs.OpenQuestion(question_id="T11-n1", topic_id="T11", topic_label="Contractors: block or warn",
                                                     triggered_by=trig, why="Only a person can answer it.")])


def sec017() -> m.TaskPolicy:
    p = POLICIES.get("POL-SEC-017", "4")
    return m.TaskPolicy(policy_id=p.policy_id, version=p.version, kind=p.kind, title=p.title, statement=p.statement,
                        check=p.check.model_dump(exclude_none=True))


PARTS_BY_ITEM = {x["item_id"]: x["part_id"] for t in spec("K1 Intake#2")["topics"] for x in t["members"]}


# --- result documents in the case store -----------------------------------------------------------------------------
def _result(task_id, agent, status, answer, sources, schema="reqagent.agent.verdicts/1.0"):
    doc = {"task_id": task_id, "agent": agent, "definition_version": "1.0.0", "status": status, "answer": answer,
           "sources": sources, "finished_at": "2026-10-15T09:30:00Z"}
    RESULT_MODELS[schema].model_validate(doc)
    return doc


def result_docs() -> dict[str, dict]:
    live1 = _result("task-RC-2026-0142-live-0001", "live_system_verifier", "answered",
                    {"entity_id": "DLP-482", "system": "ticket_system", "read_at": "2026-10-15T09:17:30Z",
                     "record_summary": {"status": "Open", "title": "Block file uploads containing source code to unsanctioned GenAI tools"},
                     "summary_verdict": "consistent"},
                    [{"source_id": "src-1", "kind": "live_record", "ref": "ticket_system:DLP-482#title", "retrieved_at": "2026-10-15T09:17:30Z",
                      "quote": "Block file uploads containing source code to unsanctioned GenAI tools"},
                     {"source_id": "src-2", "kind": "live_record", "ref": "ticket_system:DLP-482#description",
                      "retrieved_at": "2026-10-15T09:17:30Z", "quote": "Out of scope: text pasted into prompts."}])
    research = _result("task-RC-2026-0142-research-0001", "external_research", "answered",
                       {"term": "Copilot Workspace plugin",
                        "meaning": "A plugin that lets a coding assistant work across a whole code repository from the developer's editor."},
                       [{"source_id": "src-1-b3", "kind": "public_page", "ref": "https://docs.vendor.example/workspace-plugin#b3",
                         "retrieved_at": "2026-10-15T09:19:12Z", "quote": "sends repository content to the assistant service"}],
                       schema="reqagent.agent.term_meaning/1.0")
    live2 = _result("task-RC-2026-0142-live-0002", "live_system_verifier", "answered",
                    {"entity_id": "DLP-517", "system": "ticket_system", "read_at": "2026-10-15T09:21:00Z",
                     "record_summary": {"status": "Open", "title": "Evaluate blocking for coding-assistant plugins"}, "summary_verdict": "consistent"},
                    [{"source_id": "src-1", "kind": "live_record", "ref": "ticket_system:DLP-517#title", "retrieved_at": "2026-10-15T09:21:00Z",
                      "quote": "Evaluate blocking for coding-assistant plugins"}])
    past = _result("task-RC-2026-0142-past-0001", "precedent", "not_found", {"matched_records": [], "summary_verdict": "no_record"}, [])
    past["search_record"] = next(e.data for e in spec_examples(["multi-agent-layer-spec.md"]) if isinstance(e.data, dict)
                                 and e.data.get("task_id") == past["task_id"] and "search_record" in e.data)["search_record"]
    RESULT_MODELS["reqagent.agent.verdicts/1.0"].model_validate(past)
    return {ids.result_key(CASE, d["task_id"]): d for d in (live1, research, live2, past)}


class MemoryObjects:
    """The object store's get/put/exists, in memory; write-once like the real store."""

    def __init__(self, objects: dict[str, bytes] | None = None):
        self.objects = dict(objects or {})

    def get(self, key: str) -> bytes:
        return self.objects[key]

    def put(self, key: str, data: bytes, *, write_once: bool = True, **_) -> str:
        if write_once and key in self.objects and self.objects[key] != data:
            raise FileExistsError(key)
        self.objects[key] = data
        return hashlib.sha256(data).hexdigest()

    def exists(self, key: str) -> bool:
        return key in self.objects

    def json(self, key: str):
        return json.loads(self.objects[key])


def objects() -> MemoryObjects:
    return MemoryObjects({k: json.dumps(v).encode() for k, v in (result_docs() | package_objects()).items()})


# --- the model's answers ----------------------------------------------------------------------------------------------
def draft_answer(topic_id: str) -> dict:
    """The drafter's answer for a topic: the spec's K2 output (T4) or the other topics' drafts (T7, T9)."""
    out = spec("K2 Requirement drafter#2") if topic_id == "T4" else spec("K2 Requirement drafter#3")[topic_id]
    reasoning = out.get("reasoning") or {"steps": [{"n": n, "thought": f"Step {n}.", "refs": []} for n in (1, 2, 3)],
                                         "conclusion": "As drafted."}
    # The spec's K2 examples leave out the BRD's title and user need, and FR-02's inference is worded a little differently
    # from the BRD's conclusion: the drafter's answer carries the BRD's own text, so the documents can match the spec's.
    brd = {r["req_id"]: r for r in spec("Canonical JSON#1")["requirements"]}
    for r in out["requirements"]:
        want = brd[r["req_id"]]
        r |= {"title": want["title"], "user_need": want["user_need"]}
        [x for x in r["rationale"] if x["type"] == "inference"][-1]["text"] = want["conclusion"]
    return {"reasoning": reasoning, "requirements": out["requirements"]}


def critic_answer() -> dict:
    out = spec("K5 Critics#1")
    findings = [{k: v for k, v in f.items() if k != "finding_id"} for f in out["model_findings"]]
    return {"reasoning": out["reasoning"], "findings": findings}


def fix_answer(topic_id: str) -> dict:
    """The fix pass: FR-09 gains the acceptance criterion the spec shows; FR-07 stays as it was (no source states it)."""
    a = draft_answer(topic_id)
    if topic_id == "T7":
        a["requirements"][0]["acceptance_criteria"] = spec("K5 Critics#2")["fixed"][0]["acceptance_criteria"]
    return a


class ScriptedGateway:
    """Stands in for the model gateway. Answers each call from `script[key]`, where the key is the step with the topic
    (`draft_requirements:T4`) or the step alone. An entry is an answer, an exception, a callable(inputs), or a list of
    those used in turn. Every call is recorded."""

    def __init__(self, script: dict):
        self.script = {k: list(v) if isinstance(v, list) else v for k, v in script.items()}
        self.calls: list[dict] = []

    def run(self, module, inputs, *, step, case_id, run_id=None, part_policies=()):
        topic = (inputs.get("draft_input") or {}).get("topic") or {}
        key = f"{step}:{topic['topic_id']}" if topic and f"{step}:{topic['topic_id']}" in self.script else step
        self.calls.append({"step": step, "key": key, "inputs": inputs})
        entry = self.script[key]
        answer = (entry.pop(0) if len(entry) > 1 else entry[0]) if isinstance(entry, list) else entry
        answer = answer(inputs) if callable(answer) else answer
        if isinstance(answer, BaseException):
            raise answer
        return copy.deepcopy(answer)

    def steps(self) -> list[str]:
        return [c["key"] for c in self.calls]


def script() -> dict:
    """Round 1: one draft per topic, the critic, then the fix pass for FR-07 (T9) and FR-09 (T7)."""
    return {"draft_requirements:T4": lambda i: draft_answer("T4"),
            "draft_requirements:T7": lambda i: fix_answer("T7") if i["draft_input"]["errors"] else draft_answer("T7"),
            "draft_requirements:T9": lambda i: draft_answer("T9"),
            "critique_requirements": lambda i: critic_answer()}


# --- the Policy Agent -------------------------------------------------------------------------------------------------
class FakePolicyAgent:
    """Stands in for the Policy Agent's check_policies(...): answers as the multi-agent spec's §7 example and the
    consolidation spec's K6 output (FR-04, FR-02 and FR-09 match POL-SEC-017; FR-07 does not). `fail_times` calls fail
    first; `answer=False` answers like an agent that failed (agent.completed with no result)."""

    def __init__(self, fail_times: int = 0, answer: bool = True, mismatch=("FR-07",)):
        self.calls: list = []
        self.fail_times, self.answer, self.mismatch = fail_times, answer, set(mismatch)

    def __call__(self, request, *, deadline, attempt):
        from reqagent.agents.schemas import PolicyResults

        self.calls.append((request, deadline, attempt))
        if len(self.calls) <= self.fail_times:
            raise RuntimeError("policy agent down")
        if not self.answer:
            return None
        flags = [f for f in spec("K6 Policy Agent#1")["policy_flags"] if f["req_id"] in {r.req_id for r in request.requirements} & self.mismatch]
        results = [{"req_id": r.req_id, "policy_id": "POL-SEC-017", "version": "4", "checked_by": "agent",
                    "result": "does_not_match_policy" if r.req_id in self.mismatch else "matches_policy"} |
                   ({"policy_quote": "Logging alone is not sufficient.", "reason": flags[0]["reason"]} if r.req_id in self.mismatch else {})
                   for r in request.requirements]
        return PolicyResults(case_id=request.case_id, round=request.round, draft_key=request.draft_key, results=results,
                             policy_flags=flags, usage=m.Usage(llm_calls=2, tool_calls={"policy_registry.read": 2}))


# --- round 2 (§5) -----------------------------------------------------------------------------------------------------
FB_R1 = [  # the master's round 1 feedback (architecture-overview.md §4.2 step 9; consolidation spec §5)
    {"feedback_id": "fb-r1-01", "type": "answer", "about": {"question_id": "T11-n1"},
     "comment": "Block for contractors too. They are covered like employees."},
    {"feedback_id": "fb-r1-02", "type": "edit", "about": {"req_id": "FR-07"},
     "comment": "Internal tools must block restricted data as well. Logging only is not acceptable."},
    {"feedback_id": "fb-r1-03", "type": "recheck", "about": {"req_id": "FR-09"}, "comment": "Check DLP-517 again. I think it was closed last week."},
]
LIVE3 = "task-RC-2026-0142-live-0003"


def answer_amendments() -> dict:
    """The drafter's answer for T11 in round 2 (§5.1): the answer amends FR-02 and FR-04 of T4, each with a decision step
    citing fb-r1-01. Its reasoning can name only what the call was given: the answer and the earlier requirements."""
    t4 = round2_answers()["T4"]
    reasoning = {"steps": [{"n": 1, "thought": "Contractors are covered like employees, so FR-02 and FR-04 apply to both.",
                            "refs": ["fb-r1-01", "FR-02", "FR-04"]}], "conclusion": "FR-02 and FR-04 are amended."}
    return {"reasoning": reasoning, "requirements": [r | {"reasoning_steps": [1]} for r in t4["requirements"]]}


def review_record() -> dict:
    return {"event": "review.decided", "run_id": f"run-{CASE}-01", "case_id": CASE, "review_id": f"rev-{CASE}-r1", "round": 1,
            "decision": "rejected", "decided_by": "u-1042", "role": "requirement_owner", "channel": "slack", "feedback": FB_R1,
            "feedback_key": f"case/{CASE}/reviews/rev-{CASE}-r1.json", "decided_at": "2026-10-17T11:30:00Z"}


def live3_doc() -> dict:
    return _result(LIVE3, "live_system_verifier", "answered",
                   {"entity_id": "DLP-517", "system": "ticket_system", "read_at": "2026-10-17T12:00:00Z",
                    "record_summary": {"status": "Done", "title": "Evaluate blocking for coding-assistant plugins"},
                    "summary_verdict": "contradicted"},
                   [{"source_id": "src-1", "kind": "live_record", "ref": "ticket_system:DLP-517#resolution",
                     "retrieved_at": "2026-10-17T12:00:00Z", "quote": "Plugin traffic blocked by endpoint rule set 4.2"}])


def round2_answers() -> dict[str, dict]:
    """The drafter's round 2 answers (§5.2): FR-07 rewritten from fb-r1-02; FR-09 re-drafted from the re-run; T4's
    FR-02 and FR-04 amended by the answer to T11-n1, each with a decision step citing fb-r1-01."""
    t4 = draft_answer("T4")
    for r in t4["requirements"]:
        r["fields"]["user_group"] = "employees_and_contractors"
        last = len(r["rationale"])
        r["rationale"].append({"n": last + 1, "type": "decision", "text": "The reviewer decided contractors are covered like employees.",
                               "source": {"feedback_id": "fb-r1-01", "quote": "Block for contractors too. They are covered like employees."}})
    t9 = {"reasoning": {"steps": [{"n": n, "thought": f"Step {n}.", "refs": []} for n in (1, 2, 3)], "conclusion": "As decided."},
          "requirements": spec("5.2 K2 in round 2#2")["requirements"]}
    t9["requirements"][0] |= {"audience": "Northwind product team", "goal": "Keep internal tools usable while recording their uploads."}
    t7 = draft_answer("T7")
    fr09 = t7["requirements"][0]
    fr09["rationale"][2] = {"n": 3, "type": "finding", "text": "DLP-517 is Done.",
                            "source": {"task_id": LIVE3, "source_id": "src-1", "quote": "Plugin traffic blocked by endpoint rule set 4.2"}}
    fr09["acceptance_criteria"] = spec("K5 Critics#2")["fixed"][0]["acceptance_criteria"]
    return {"T4": t4, "T7": t7, "T9": t9}


# --- a finished round 1, as the boxes before the document builder leave it --------------------------------------------
def round1_state():
    from reqagent.consolidation import schemas as s
    from reqagent.consolidation.state import RoundState

    reqs = [r for t in ("T4", "T7", "T9") for r in s.DraftOutput.model_validate(fix_answer(t)).requirements]
    reqs = sorted(reqs, key=lambda r: int(r.req_id[3:]))
    agent = FakePolicyAgent()
    from reqagent.agents.schemas import PolicyAgentInput
    results = agent(PolicyAgentInput(case_id=CASE, round=1, draft_key=ids.draft_requirements_key(CASE, 1), requirements=[
        {"req_id": r.req_id, "text": r.statement} for r in reqs], policy_index=spec("K1 Intake#2")["policy_index"]), deadline=None, attempt=1)
    return RoundState(command=run_command(), requirements=reqs,
                      checks=s.RationaleCheckResult.model_validate(spec("K3 Rationale and value checks#1")),
                      critics=s.CriticReport.model_validate(spec("K5 Critics#1")), fixes=s.CriticFixes.model_validate(spec("K5 Critics#2")),
                      policy=s.PolicyCheckOutput(results=results.results, policy_flags=results.policy_flags),
                      policy_usage={"llm_calls": 2, "tool_calls": {"policy_registry.read": 2}},
                      calls={"draft": 3, "rebuild": 0, "fix": 1, "critic": 1, "hold_fix": 0}, guardrails_calls=1)


def round1_sources():
    from reqagent.consolidation import schemas as s
    from reqagent.consolidation.intake import Sources, file_facts, stored_pages
    from reqagent.context import schemas as cs

    trig = cs.TriggeredBy(item_id="w04-i02", part_id="part_4be1c09d_e1_0158", quote="Do we block or only warn for contractors?")
    q = cs.OpenQuestion(question_id="T11-n1", topic_id="T11", topic_label="Contractors: block or warn", triggered_by=trig, why="x")
    docs = {d["task_id"]: d for d in result_docs().values()}
    return s.Intake.model_validate(spec("K1 Intake#2")), Sources(
        parts={p.part_id: p for p in parts()}, docs=docs, questions=[q], topic_policies={"T4": [sec017()], "T7": [], "T9": []},
        files=file_facts(CASE, stored_case(), parts(), objects()), pages=stored_pages(CASE, docs, objects()))
