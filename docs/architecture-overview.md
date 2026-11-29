# Architecture Overview: Four Layers and the Orchestrator

*Draft, 2026-11-29. This is the master document for the four-layer view. Each layer has its own input and output spec:*

| Layer | Spec | Status |
| --- | --- | --- |
| Ingestion layer | [ingestion-layer-spec.md](ingestion-layer-spec.md) | Written |
| Context layer | [context-layer-spec.md](context-layer-spec.md) | Written (gathering context; the update path comes later) |
| Multi-agent layer | [multi-agent-layer-spec.md](multi-agent-layer-spec.md) | Written: agent anatomy, agent definitions, capabilities (RAG pipeline, tool calling, web research, model step, rule engine), and the Precedent Agent, Live System Verifier, External Research Agent and Policy Agent step by step |
| Consolidation layer | [consolidation-layer-spec.md](consolidation-layer-spec.md) | Written: requirement drafting with rationale, critics, Policy Agent, Guardrails check and hold, BRD and ERD, review pack, revision rounds, closing |
| **Orchestrator** | This document, section 4 | Written |
| Publishing and versions | This document, section 4.11 | Architecture level |
| Org policy | This document, section 5 | Architecture level |
| Reasoning and requirement rationale | This document, section 3.1 | Format and checks |
| Observability | This document, section 6 | Architecture level |

The use case: listen to customer calls and the material around them, extract the requirements, and produce a BRD and an ERD. The running example is case RC-2026-0142 (GenAI DLP; customer Globex, vendor Northwind Cyber).

## 1. The rule

**No layer calls another layer.** Every layer reports to the **orchestrator** when it finishes, and only the orchestrator starts the next piece of work. So there is one place that knows:

- where each case is;
- which tasks are running, waiting, done or failed;
- what to do next.

| | Without an orchestrator | With an orchestrator |
| --- | --- | --- |
| Who starts the context layer | The ingestion layer | The orchestrator, on `package.ingested` |
| Who sends the agent tasks | The context layer | The orchestrator, from the dispatch the context layer returns |
| Who releases a task that waits for another | Nobody owns it | The orchestrator, when the task it waits for reports back |
| Who decides that consolidation can start | Nobody owns it | The orchestrator, when every task of every run of the case is closed (§4.3) |
| Who asks people to review | Nobody owns it | The orchestrator, once, after consolidation, through the channels set for the case (Slack, email or others) |
| Who decides what review feedback triggers | Nobody owns it | The orchestrator, by rule from each feedback point's type, in a **revision plan** shown to the reviewer before it runs (§4.8) |
| Who keeps every version of the documents where people can find them | Nobody owns it | The Publisher, started by the orchestrator, for every draft, approved and closed version (§4.11) |
| Who closes a case | Nobody owns it | The reviewer. The orchestrator then has it consolidated as it stands and archived (§4.9) |
| Who limits loops and calls | Each component, or nobody | The orchestrator for the case, rounds and tasks; each agent inside its task; the tool gateway per call (§4.7) |
| Who writes approved results into the case context and past data | Each layer, whenever it likes | The context layer, started by the orchestrator, **only after a person approves**. Working records (parts, brief, topics, tasks) are written to L1 on every run; requirements, decisions and answers become approved records, and reach past data, only at step 10 |
| Where to look when a case is stuck | Every layer's logs | One run record per case |

The orchestrator is **rule-based**. It never reads content (parts, quotes, verdicts). It reads only IDs, statuses and the `depends_on` links, and acts on them by rule. Deciding what a case needs is the context layer's job; answering it is the agents' job.

Boxes **inside** a layer (for example the context layer's C1 to C6) still hand work to each other directly. The orchestrator sits only **between** layers.

## 2. Architecture

![Component view: Requirement Sources feed the ingestion layer (Gateway, adapters, To-buffer, Guardrails Service, package store), which sends package.ingested to the orchestrator. The orchestrator exchanges messages with the context layer (Brain), the multi-agent layer (Precedent Agent, Live System Verifier, External Research Agent), the consolidation layer (drafter, critics, Policy Agent, Guardrails, BRD and ERD as JSON, Markdown and PDF) and human review, publishes to the document repository and writes the case archive. Stores: L1 case context, past data, L6 procedural, policy registry, document repository, case archive. Shared services: model gateway, tool gateway (MCP), identity service, traces and metrics](img/architecture-components.png)

*Diagram source: [img/architecture-components.mmd](img/architecture-components.mmd). The message-level flow is in section 3.*

| Part | What it does | Talks to |
| --- | --- | --- |
| Ingestion layer | Turns a submission of raw files into a stored, parsed, safety-checked evidence package | Orchestrator |
| **Orchestrator** | Keeps one run record per case. Triggers each layer, sends each agent task, collects every result, decides the next step | Every layer |
| Context layer | Loads the package into case memory, warms up from metadata and past data, finds what information the case is missing, and returns one task per missing piece | Orchestrator |
| Multi-agent layer | Each agent answers the tasks it is given, within the policies attached to each task: Precedent Agent, Live System Verifier, External Research Agent. No person is asked anything during this layer | Orchestrator |
| Consolidation layer | Combines the case and the agents' answers into the BRD and the ERD. Its Critics + Guardrails stage includes the **Policy Agent**, which marks requirements that **do not match a policy**. Its Guardrails check stops the draft only for serious classes such as personal data or insider information (§5.5) | Orchestrator |
| **Policy registry** | The org's policies (commercial, security, compliance, data handling, product, delivery), versioned, owned by the policy teams. Read-only for every layer and agent | Read by the context layer and the Policy Agent |
| Human review | **After consolidation, once everything is done.** The review request reaches the reviewer through a channel (Slack, email or others), where they read the BRD, ERD, open questions and flags, and give feedback. They **approve**, **reject with comments**, or **close** the case | Orchestrator |
| **Case archive** | The final record of every finished case, approved or closed: every round's outputs, reviews, revision plans, task results and records. Written once, then read-only | Written on the orchestrator's command |
| **Publisher** | Publishes every version of the BRD and ERD (each round's draft, the approved version, a closed case's final version) to the document repository, and on approval to the destinations set in L6. The only component with write access to places people read | Orchestrator |
| **Document repository** | Where people read the BRD and ERD. Keeps every version with its status (`draft`, `approved`, `closed_not_approved`, `superseded`); never overwrites one. Access follows the case classification | Written by the Publisher only |

## 3. Flow of one case

![Sequence of one case through the orchestrator: ingestion sends package.ingested; context.run and context.completed; agents run in parallel with limits and access grants, a waiting task is released by depends_on; consolidation.run; an optional Guardrails hold goes to the class owner and back; consolidation.completed with the BRD and ERD as JSON, Markdown and PDF; the draft is published and the review links to it; on rejection a revision plan re-runs tasks or starts a scoped context.revise, in a loop of at most three rounds; on approval the context and past data are updated and the approved version is published; on closing the case is finalised as it stands and published; finally the case is archived](img/architecture-orchestrator.png)

*Diagram source: [img/architecture-orchestrator.mmd](img/architecture-orchestrator.mmd). Re-render with `mmdc -i architecture-orchestrator.mmd -o architecture-orchestrator.png -b white -s 2` from `docs/img`.*

| # | From → To | Message | Kind | What happens next |
| --- | --- | --- | --- | --- |
| 1 | Ingestion → Orchestrator | `package.ingested` | Event | Orchestrator opens a run for the case |
| 2 | Orchestrator → Context layer | `context.run` | Command | Context layer reads the package and gathers context |
| 3 | Context layer → Orchestrator | `context.completed` | Event | Orchestrator records the dispatch and every task |
| 4 | Orchestrator → each agent | `agent.run` | Command | One per task that waits for nothing, all at once |
| 5 | Each agent → Orchestrator | `agent.completed` | Event | Orchestrator records the result and sends any task that was waiting for it |
| 6 | Orchestrator → Consolidation layer | `consolidation.run` | Command | Sent when every task of every run of the case is closed: settled (answered, not found, needs human) or failed with a reason |
| 7 | Consolidation layer → Orchestrator | `consolidation.completed` | Event | Orchestrator records the BRD and ERD |
| 7a–7d | Consolidation ↔ Orchestrator ↔ owner | `consolidation.held` … `consolidation.resume` | Event, commands | Only when the Guardrails check finds a stopping class, such as personal data or insider information. A person decides now (§4.10) |
| 7e–7f | Orchestrator → Publisher → Orchestrator | `publish.request` (draft) … `publish.completed` | Command, event | Every round, before the review: the draft is published as a new version, and the review links to it (§4.11) |
| 8 | Orchestrator → Human review | `review.request` | Command | Sent through the case's channels (Slack, email or others). The reviewer reads everything there and gives feedback |
| 9 | Human review → Orchestrator | `review.decided` | Event | `approved`: step 10. `rejected` with typed feedback: step 12. `closed`: step 14 |
| 10 | Orchestrator → Context layer | `context.update` | Command | Only after `approved`. The context layer marks the approved results in the case context (L1) and writes them to past data (L2) |
| 11 | Context layer → Orchestrator | `context.updated` | Event | Go to step 11a |
| 11a–11b | Orchestrator → Publisher → Orchestrator | `publish.request` (approved) … `publish.completed` | Command, event | The approved version is published and becomes current; earlier drafts are marked superseded. Then step 16 |
| 12 | Orchestrator → Human review | `revision.plan` | Command | Only after `rejected`. The orchestrator builds a plan by rule from each feedback point's type, and posts it to the review channel: what will be re-run, what will be re-read, what is reused |
| 13 | Orchestrator → agents, context layer, consolidation | `agent.run` (re-runs), `context.revise` (scoped, only if needed), then `consolidation.run` | Commands | The plan is carried out as a new **round**, ending in a new review (step 8) |
| 14 | Orchestrator → Consolidation layer | `consolidation.finalize` | Command | Only after `closed`. Consolidates the case as it stands, with every open item marked |
| 15 | Consolidation layer → Orchestrator | `consolidation.completed` | Event | The final outputs of a closed case. Go to step 15a |
| 15a–15b | Orchestrator → Publisher → Orchestrator | `publish.request` (closed) … `publish.completed` | Command, event | The final version is published, marked closed and not approved. Then step 16 |
| 16 | Orchestrator → Case archive | `archive.write` | Command | After the approved (step 11b) or closed (step 15b) version is published |
| 17 | Case archive → Orchestrator | `archive.written` | Event | The case is `done` (approved) or `closed` |

**Nothing an agent or the consolidation layer produces reaches the case context or memory until a person approves it.** Until then, results are kept only as task results under their `result_key`. Review feedback is different: it is written by a person. The orchestrator stores it and routes each point **by its type** (§4.8). Only feedback that needs the case re-read reaches the Brain, and only for the topics it concerns.

**No person is asked anything before consolidation.** Questions only a person can answer (the `confirmation` need) don't become agent tasks: the context layer lists them as **open questions**, consolidation puts them in the draft, and the reviewer answers them in the review.

**Events** say what happened and go to the orchestrator. **Commands** say what to do and come from the orchestrator. Every message uses the envelope from the ingestion spec: `schema`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at`, `body`. The `trace_id` set at ingestion stays the same for the whole case, so one case shows as one trace.

### 3.1 Reasoning: from evidence to requirement

Every requirement must show **why** it exists. There are two levels of reasoning, and both are checked by code.

**1. Reasoning inside model steps (chain of thought).** Each model step has a reasoning mode, set in its prompt template in L6: `structured` (checked, stored, feeds the rationale), `internal` (thinks for accuracy only) or `off`. Steps whose judgment a reviewer will question use `structured`: the Brain's C5, its C4 for items that raise a need, the match judge, the statement check and the policy judge. In `structured` mode the step writes numbered thoughts, each naming the inputs it uses, and each answer item names the thoughts it rests on. Code checks that the references exist, that quoted words are real, and that the reasoning's conclusion agrees with the answer. The reasoning is stored with the step and linked from the result. It is **never evidence**: nothing later treats a thought as a fact ([multi-agent layer spec](multi-agent-layer-spec.md), section 4.3; [context layer spec](context-layer-spec.md), C4 and C5).

**2. Requirement rationale.** For every requirement in the BRD and ERD, the consolidation layer builds a **rationale**: a numbered chain of steps from the sources to the requirement. The reviewer sees it next to the requirement in the review pack. When the case is approved it is stored with the requirement in past data, so a later case's Precedent Agent can return not only what was decided, but why.

| Step type | What it is | Must cite |
| --- | --- | --- |
| `evidence` | Something a person said or wrote in the case | `part_id` and a quote from the part |
| `finding` | An agent's result, such as a ticket's state | `task_id`, the result's `source_id` and its quote |
| `policy` | A policy that applies | `policy_id`, `version` and a quote from the policy |
| `decision` | A reviewer's answer or edit | `feedback_id` and the comment |
| `inference` | Consolidation's reasoning that joins earlier steps | `from`: the earlier steps it uses. No source of its own |

**Checks** (code, before the review pack is written):

| Check | If it fails |
| --- | --- |
| Every step other than `inference` cites a source, and its quote occurs word for word in it | Step removed; the requirement is rebuilt once, then marked unverified |
| Every `inference` names at least one earlier step in `from` | Rebuilt once, then marked unverified |
| An `inference` brings in no new facts: no ticket ID, number, system or product name that isn't in the steps it names | Rebuilt once, then marked unverified |
| The requirement's own values (IDs, numbers, named systems) all appear in its steps | Rebuilt once, then marked unverified |
| The chain rests on at least one `evidence` or `decision` step. A hidden or metadata part can't be the only evidence | Marked unverified |
| A step citing a failed task makes the requirement unverified, with the reason | — |

**Example: FR-04, as approved in round 3.**

```json
{
  "req_id": "FR-04",
  "version": 3,
  "statement": "Block Restricted-class data pasted into unsanctioned GenAI apps, in the browser and the desktop app, for employees and contractors.",
  "rationale": [
    {
      "n": 1,
      "type": "evidence",
      "text": "The customer's CISO requires blocking, not logging.",
      "source": {
        "part_id": "part_4be1c09d_e1_0042",
        "quote": "For us blocking is a must, logging is not enough."
      }
    },
    {
      "n": 2,
      "type": "finding",
      "text": "The existing ticket DLP-482 leaves pasted prompts out.",
      "source": {
        "task_id": "task-RC-2026-0142-live-0001",
        "source_id": "src-2",
        "quote": "Out of scope: text pasted into prompts."
      }
    },
    {
      "n": 3,
      "type": "policy",
      "text": "Policy requires restricted data to be blocked from unapproved AI services.",
      "source": {
        "policy_id": "POL-SEC-017",
        "version": "4",
        "quote": "Restricted data must be blocked from reaching unapproved AI services."
      }
    },
    {
      "n": 4,
      "type": "inference",
      "text": "Both the customer and the policy require blocking, and DLP-482 doesn't cover pasted prompts, so pasted restricted data needs its own blocking requirement.",
      "from": [
        1,
        2,
        3
      ]
    },
    {
      "n": 5,
      "type": "decision",
      "text": "The reviewer decided contractors are covered like employees.",
      "source": {
        "feedback_id": "fb-r1-01",
        "quote": "Block for contractors too. They are covered like employees."
      }
    },
    {
      "n": 6,
      "type": "finding",
      "text": "DLP-482 covers managed browsers only, not the desktop app.",
      "source": {
        "task_id": "task-RC-2026-0142-live-0004",
        "source_id": "src-1",
        "quote": "file uploads to GenAI tools from managed browsers"
      }
    },
    {
      "n": 7,
      "type": "inference",
      "text": "The requirement applies to employees and contractors, and in the desktop app as well as the browser.",
      "from": [
        4,
        5,
        6
      ]
    }
  ],
  "unverified": false,
  "checks": {
    "sources_verbatim": true,
    "inference_cites_earlier_steps": true,
    "no_new_facts_in_inference": true,
    "rests_on_evidence_or_decision": true,
    "statement_values_in_steps": true
  }
}
```

**Feedback can point at a step.** A reviewer's feedback can be attached to one rationale step, as `about: { "req_id": "FR-04", "rationale_step": 4 }`. The orchestrator routes it by type as usual (§4.8); for `missing_or_wrong`, the scope is the topics behind the cited steps.

The [consolidation layer spec](consolidation-layer-spec.md) builds the rationale in its requirement drafter (K2) and checks it in K3, with the format and checks fixed here.

## 4. Orchestrator spec

### 4.1 Input and output

| | Spec |
| --- | --- |
| Input | Events from every layer: `package.ingested`, `context.completed`, `agent.completed`, `consolidation.completed`, `consolidation.held`, `guardrail.review.decided`, `review.decided`, `context.updated`, `archive.written`, `publish.completed`, and `*.failed` |
| Output | Commands to every layer: `context.run`, `agent.run`, `consolidation.run`, `consolidation.resume`, `guardrail.review.request`, `consolidation.finalize`, `review.request`, `revision.plan`, `context.update`, `context.revise`, `publish.request`, `archive.write` |
| Memory | One **run record** per case run (4.3). It holds IDs and statuses only, never content |
| Rule | It acts only on IDs, statuses and `depends_on`. It never reads parts, quotes or verdicts, and never changes a task's content |

### 4.2 Messages, step by step (case RC-2026-0142, first run)

Step 1 shows the full envelope. The other steps show only the `body`. Each is wrapped in the same envelope, with its own `schema`, `message_id` and `produced_by`.

**Step 1. Ingestion → Orchestrator: `package.ingested`**

This is the same event the ingestion spec defines. Only its receiver has changed.

```json
{
  "schema": "reqagent.ingest.package_ingested/1.0",
  "message_id": "msg-c81f0a27",
  "trace_id": "tr-4f1c2a9e",
  "package_id": "pkg-2026-10-15-0007",
  "case_id": "RC-2026-0142",
  "produced_by": "upload_s3@1.0.0",
  "produced_at": "2026-10-15T09:14:02Z",
  "body": {
    "event": "package.ingested",
    "case_id": "RC-2026-0142",
    "package_id": "pkg-2026-10-15-0007",
    "status": "partial",
    "manifest_key": "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/manifest.json",
    "occurred_at": "2026-10-15T09:14:02Z"
  }
}
```

The orchestrator then:
1. Opens a run for the package, `run-RC-2026-0142-01`, and adds it to the case record (§4.3).
2. Starts it at once, even if another run of the same case is active. Runs of one case wait for each other only at the points listed in §4.6.

**Step 2. Orchestrator → Context layer: `context.run`**

The event is passed on unchanged inside the command, so the context layer receives exactly what ingestion produced.

```json
{
  "command": "context.run",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "event": {
    "event": "package.ingested",
    "case_id": "RC-2026-0142",
    "package_id": "pkg-2026-10-15-0007",
    "status": "partial",
    "manifest_key": "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/manifest.json",
    "occurred_at": "2026-10-15T09:14:02Z"
  },
  "deadline": "2026-10-15T10:14:02Z"
}
```

**Step 3. Context layer → Orchestrator: `context.completed`**

It carries the dispatch (one line per task) and every `agent_task`, including the ones that must wait. The formats are those of the context layer spec, sections 3 (C6) and 6.2. Every task's status is `ready` or `waiting`: the context layer decides **what** must be done, and the orchestrator decides **when** to send it.

```json
{
  "event": "context.completed",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "dispatch": {
    "dispatch_id": "dsp-RC-2026-0142-01",
    "first_run": true,
    "tasks": [
      { "task_id": "task-RC-2026-0142-live-0001", "topic_id": "T4", "need_id": "T4-n1", "agent": "live_system_verifier", "depends_on": [], "status": "ready" },
      { "task_id": "task-RC-2026-0142-research-0001", "topic_id": "T7", "need_id": "T7-n1", "agent": "external_research", "depends_on": [], "status": "ready" },
      { "task_id": "task-RC-2026-0142-live-0002", "topic_id": "T7", "need_id": "T7-n2", "agent": "live_system_verifier", "depends_on": ["task-RC-2026-0142-research-0001"], "status": "waiting" },
      { "task_id": "task-RC-2026-0142-past-0001", "topic_id": "T9", "need_id": "T9-n1", "agent": "precedent", "depends_on": [], "status": "ready" }
    ],
    "open_question_ids": ["T11-n1"],
    "summary": { "tasks": 4, "topics": 4, "ready": 3, "waiting": 1, "open_questions": 1 }
  },
  "agent_tasks": ["…four agent_task bodies, as in the context layer spec 6.2…"]
}
```

T11 needs a person's decision, so it is an **open question**, not a task. The orchestrator gets only its ID; the question itself stays in L1 (context layer spec, section 3, C6), and goes to the reviewer at step 8 through the review pack. Only the IDs, agents and `depends_on` of each dispatch line are shown here. The full lines, with `triggered_by`, `inputs` and `why`, are in the context layer spec.

**Step 4. Orchestrator → each agent: `agent.run`**

There is one command per `ready` task, all sent at once. The task body goes inside unchanged. This one is for T4:

```json
{
  "command": "agent.run",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "task_id": "task-RC-2026-0142-live-0001",
  "agent": "live_system_verifier",
  "attempt": 1,
  "deadline": "2026-10-15T09:21:41Z",
  "limits": { "llm_calls": 3, "loops": 1, "tool_calls": { "live_system.read": 3, "case.search": 3 } },
  "access_grant": "grt-7f2c91",
  "agent_task": "…the T4 agent_task body, unchanged…"
}
```

The other two ready tasks go the same way, to `external_research` and `precedent`. Each command carries a `deadline`, `limits` (the most the agent may do for this task, §4.7) and an `access_grant`: before sending, the orchestrator asks the identity service for a grant scoped to the agent, case and task, which expires at the deadline ([multi-agent layer spec](multi-agent-layer-spec.md), sections 2.10–2.11). The task for DLP-517 is held.

**Step 5. Agent → Orchestrator: `agent.completed`**

Each agent reports back on its task. The layout of `result` belongs to the multi-agent layer spec and follows the task's `reply_schema`. The orchestrator reads only `status`. When research reports back on T7-n1:

```json
{
  "event": "agent.completed",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "task_id": "task-RC-2026-0142-research-0001",
  "agent": "external_research",
  "status": "answered",
  "reply_schema": "reqagent.agent.term_meaning/1.0",
  "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-research-0001.json",
  "usage": { "llm_calls": 2, "loops": 0, "tool_calls": { "case.search": 1, "public_sources.search": 2, "public_sources.fetch": 2 } },
  "finished_at": "2026-10-15T09:21:07Z"
}
```

| `status` | Meaning | What the orchestrator does |
| --- | --- | --- |
| `answered` | The agent answered the question | Marks the task **settled**, then releases every task whose `depends_on` is now all settled |
| `not_found` | The agent searched and found nothing; the result records where it looked | Same as `answered`. "Not found" is an answer, not a failure |
| `needs_human` | The agent can't decide alone | Marks the task settled, and adds the task's ID to the case's open questions. The question itself stays in the result document, and reaches the reviewer through the review pack |
| `failed` | Error, timeout or invalid reply | Records the failure with its reason and checkpoint, and retries from the checkpoint up to the limit in L6. If it still fails, the task stays **`failed`**, never settled (§4.5) |

T7-n2 depends only on the research task, and that task is now settled, so the orchestrator sends T7-n2 straight away:

```json
{
  "command": "agent.run",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "task_id": "task-RC-2026-0142-live-0002",
  "agent": "live_system_verifier",
  "attempt": 1,
  "released_by": "task-RC-2026-0142-research-0001",
  "deadline": "2026-10-15T09:26:07Z",
  "limits": { "llm_calls": 3, "loops": 1, "tool_calls": { "live_system.read": 3, "case.search": 3 } },
  "access_grant": "grt-8a1d07",
  "agent_task": "…the T7-n2 agent_task body, unchanged…"
}
```

The orchestrator never adds the research answer to the waiting task. If T7-n2's agent needs it, the agent reads it by `result_key` through its own tools. That keeps the orchestrator out of the content.

**Step 6. Orchestrator → Consolidation layer: `consolidation.run`**

This is sent when every task of every run of the case is **closed**: settled, or failed with its retries used up. It lists results by key, and failures with their reasons; consolidation reads the content itself.

```json
{
  "command": "consolidation.run",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "run_ids": ["run-RC-2026-0142-01"],
  "dispatch_ids": ["dsp-RC-2026-0142-01"],
  "tasks": [
    { "task_id": "task-RC-2026-0142-live-0001", "status": "answered", "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0001.json" },
    { "task_id": "task-RC-2026-0142-research-0001", "status": "answered", "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-research-0001.json" },
    { "task_id": "task-RC-2026-0142-live-0002", "status": "answered", "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0002.json" },
    { "task_id": "task-RC-2026-0142-past-0001", "status": "not_found", "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-past-0001.json" }
  ],
  "failed_tasks": [],
  "open_questions": ["T11-n1"],
  "round": 1,
  "feedback_key": null,
  "outputs": ["brd", "erd"]
}
```

On the first run `precedent` reports `not_found`. That is an answer, so the task is settled and doesn't hold the case back. If a task had failed, it would be listed in `failed_tasks` with its reason, and every requirement that relies on it would be marked **unverified** with that reason (§4.5).

**Step 7. Consolidation layer → Orchestrator: `consolidation.completed`**

```json
{
  "event": "consolidation.completed",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "outputs": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_v1.json",
      "renditions": { "md": "case/RC-2026-0142/outputs/brd_v1.md", "pdf": "case/RC-2026-0142/outputs/brd_v1.pdf" } },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_v1.json",
      "renditions": { "md": "case/RC-2026-0142/outputs/erd_v1.md", "pdf": "case/RC-2026-0142/outputs/erd_v1.pdf" } }
  ],
  "open_items": 1,
  "provenance_key": "case/RC-2026-0142/outputs/provenance_v1.json",
  "review_pack_key": "case/RC-2026-0142/outputs/review_pack_v1.json",
  "usage": { "llm_calls": 7, "consolidation": { "llm_calls": 5 }, "policy_agent": { "llm_calls": 2, "tool_calls": { "policy_registry.read": 2 } }, "guardrails_calls": 1 },
  "finished_at": "2026-10-16T14:02:10Z"
}
```

Each output is a canonical JSON document with Markdown and PDF renditions for people; every requirement in them explains *why*, with cited evidence ([consolidation layer spec](consolidation-layer-spec.md), K9). Every later step that names an output by its `key` covers its renditions too. `provenance_key` points to an index of IDs only: for each requirement, the topics, tasks and parts it rests on. The orchestrator uses it to target feedback (§4.8) without reading any content. `review_pack_key` points to what the reviewer reads: each requirement's rationale (§3.1), the open questions, the policy marks with their reasons, and the unverified requirements, written by consolidation. The orchestrator passes the key on without opening it. `usage` includes the Policy Agent's, which the orchestrator subtracts from the case budget.

**Step 8. Orchestrator → Human review: `review.request`**

Sent once consolidation has finished: after every agent and the Critics + Guardrails stage. It goes through every channel set for the case in L6. The reviewer reads the BRD, the ERD, and the review pack (each requirement's rationale, open questions, policy marks with their reasons, unverified requirements) **in that channel**, and gives feedback there. The command itself carries only IDs and keys. The reviewer must hold the named role. The first decision from any channel counts, and the other channels are then told the request is closed.

```json
{
  "command": "review.request",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "review_id": "rev-RC-2026-0142-r1",
  "round": 1,
  "reviewer_role": "requirement_owner",
  "channels": [
    { "type": "slack", "target": "#proj-genai-dlp" },
    { "type": "email", "target": "role:requirement_owner" }
  ],
  "outputs": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_v1.json" },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_v1.json" }
  ],
  "review_pack_key": "case/RC-2026-0142/outputs/review_pack_v1.json",
  "published": [
    { "kind": "brd", "version": 1, "status": "draft", "url": "docrepo://RC-2026-0142/brd/v1" },
    { "kind": "erd", "version": 1, "status": "draft", "url": "docrepo://RC-2026-0142/erd/v1" }
  ],
  "open_question_ids": ["T11-n1"],
  "policy_flags": [ { "req_id": "FR-07", "policy_id": "POL-SEC-017" } ],
  "failed_tasks": [],
  "changes_since_last_round": null,
  "rounds_left": 2,
  "feedback_types": ["answer", "edit", "remove", "accept_flag", "recheck", "missing_or_wrong", "add"],
  "choices": ["approved", "rejected", "closed"]
}
```

**Step 9. Human review → Orchestrator: `review.decided`**

The reviewer approves, rejects with feedback, or closes the case. Each feedback point has a **type**, chosen by the reviewer from `feedback_types` in the channel, and is attached to a requirement, an open question or a policy flag. The type is what the orchestrator routes on (§4.8); it never reads the comment. In round 1 of the example, the reviewer rejects:

```json
{
  "event": "review.decided",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "review_id": "rev-RC-2026-0142-r1",
  "round": 1,
  "decision": "rejected",
  "decided_by": "u-1042",
  "role": "requirement_owner",
  "channel": "slack",
  "feedback": [
    { "feedback_id": "fb-r1-01", "type": "answer", "about": { "question_id": "T11-n1" },
      "comment": "Block for contractors too. They are covered like employees." },
    { "feedback_id": "fb-r1-02", "type": "edit", "about": { "req_id": "FR-07" },
      "comment": "Internal tools must block restricted data as well. Logging only is not acceptable." },
    { "feedback_id": "fb-r1-03", "type": "recheck", "about": { "req_id": "FR-09" },
      "comment": "Check DLP-517 again. I think it was closed last week." }
  ],
  "feedback_key": "case/RC-2026-0142/reviews/rev-RC-2026-0142-r1.json",
  "decided_at": "2026-10-17T11:30:00Z"
}
```

| `decision` | What the orchestrator does |
| --- | --- |
| `approved` | Sends `context.update` (step 10), publishes the approved version (steps 11a–11b), then archives the case (step 16). Comments, if any, are recorded with the approval |
| `rejected` | Requires at least one typed feedback point. Builds and posts the revision plan (step 12), then carries it out (§4.8). Not offered once `rounds_left` is 0 |
| `closed` | Requires a reason. Sends `consolidation.finalize` (step 14), publishes the final version (steps 15a–15b), then archives the case (step 16). Nothing is written to past data (§4.9) |

**Step 10. Orchestrator → Context layer: `context.update`**

Sent only after `approved`. It names what was approved; the context layer reads the content itself. How the context layer writes it into the case context (L1) and past data (L2) is the update spec, which comes later. In the example, the reviewer approves in round 3:

```json
{
  "command": "context.update",
  "run_id": "run-RC-2026-0142-03",
  "case_id": "RC-2026-0142",
  "review_id": "rev-RC-2026-0142-r3",
  "approved_outputs": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_v3.json" },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_v3.json" }
  ],
  "task_results": [
    "case/RC-2026-0142/results/task-RC-2026-0142-live-0001.json",
    "case/RC-2026-0142/results/task-RC-2026-0142-research-0001.json",
    "case/RC-2026-0142/results/task-RC-2026-0142-live-0002.json",
    "case/RC-2026-0142/results/task-RC-2026-0142-past-0001.json",
    "case/RC-2026-0142/results/task-RC-2026-0142-live-0003.json",
    "case/RC-2026-0142/results/task-RC-2026-0142-live-0004.json"
  ],
  "feedback_keys": [
    "case/RC-2026-0142/reviews/rev-RC-2026-0142-r1.json",
    "case/RC-2026-0142/reviews/rev-RC-2026-0142-r2.json"
  ]
}
```

**Step 11. Context layer → Orchestrator: `context.updated`**

```json
{
  "event": "context.updated",
  "run_id": "run-RC-2026-0142-03",
  "case_id": "RC-2026-0142",
  "review_id": "rev-RC-2026-0142-r3",
  "updated": ["case_context", "past_data"],
  "finished_at": "2026-10-19T10:05:12Z"
}
```

On the next case for Globex, past data is no longer empty. The orchestrator then publishes the approved version (steps 11a–11b, §4.11) and archives the case (step 16).

**Steps 12–13. Revision:** see §4.8. **Steps 14–17. Closing and archiving:** see §4.9.

### 4.3 The run record and the case record

These are the orchestrator's only memory, and its checkpoint. Both are updated on every event, so the state of any case can be read from them, and work can resume from them after a crash.

- **Run record:** one per **run**. A run is one pass of work for a case: one per package, and one per revision round, whether or not that round starts the Brain. It covers the run from `package.ingested` (or `revision.plan`) until all of its tasks are closed.
- **Case record:** one per case. It lists the case's runs and rounds, and covers the steps the case does once per round: consolidation and review, and finally the context update.

The run record after step 5, with the research task answered and T7-n2 released:

```json
{
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "trace_id": "tr-4f1c2a9e",
  "package_id": "pkg-2026-10-15-0007",
  "state": "agents_running",
  "steps": [
    { "step": "context", "status": "done", "started_at": "2026-10-15T09:14:03Z", "finished_at": "2026-10-15T09:16:41Z" },
    { "step": "agents", "status": "running", "started_at": "2026-10-15T09:16:41Z" }
  ],
  "dispatch_id": "dsp-RC-2026-0142-01",
  "tasks": [
    { "task_id": "task-RC-2026-0142-live-0001", "agent": "live_system_verifier", "depends_on": [], "status": "answered", "attempts": 1 },
    { "task_id": "task-RC-2026-0142-research-0001", "agent": "external_research", "depends_on": [], "status": "answered", "attempts": 1 },
    { "task_id": "task-RC-2026-0142-live-0002", "agent": "live_system_verifier", "depends_on": ["task-RC-2026-0142-research-0001"], "status": "sent", "attempts": 1 },
    { "task_id": "task-RC-2026-0142-past-0001", "agent": "precedent", "depends_on": [], "status": "not_found", "attempts": 1 }
  ],
  "failures": [],
  "updated_at": "2026-10-15T09:21:07Z"
}
```

The case record at the same moment:

```json
{
  "case_id": "RC-2026-0142",
  "state": "collecting",
  "runs": [ { "run_id": "run-RC-2026-0142-01", "package_id": "pkg-2026-10-15-0007", "state": "agents_running" } ],
  "organise_lock": null,
  "consolidation": { "version": 0, "status": "not_started" },
  "round": 1,
  "review": null,
  "updated_at": "2026-10-15T09:21:07Z"
}
```

**Run states:**

| State | Entered on | Left on |
| --- | --- | --- |
| `context_running` | `package.ingested` | `context.completed` or `context.failed` |
| `agents_running` | `context.completed` with at least one task | Every task of the run closed |
| `tasks_closed` | Every task closed, or `context.completed` with no tasks | Nothing: the run's part is done, and the case record takes over |
| `failed` | `context.failed` after its retries, with a reason and checkpoint (§4.5) | A person resumes it from the checkpoint |

**Case states:**

| State | Entered on | Left on |
| --- | --- | --- |
| `collecting` | The first run opens | Every run is `tasks_closed`, and none is `failed` |
| `consolidating` | Every run is `tasks_closed`, or every action of a revision plan is done | `consolidation.completed` or `consolidation.failed` |
| `held` | `consolidation.held` | `consolidation.resume`, once every finding is decided |
| `publishing_draft` | `consolidation.completed` | `publish.completed` (then `review.request` is sent) |
| `awaiting_review` | `publish.completed` for the draft; `review.request` sent | `review.decided`, or a new package (back to `collecting`; the request is closed as `superseded`) |
| `revising` | `review.decided` with `rejected`; `revision.plan` posted, `round` + 1 | Every action of the plan is done (re-runs settled, scoped context runs' tasks closed) |
| `closing` | `review.decided` with `closed` | `consolidation.completed` (final) |
| `updating_context` | `review.decided` with `approved` | `context.updated` |
| `publishing_final` | `context.updated`, or the final `consolidation.completed` of a closed case | `publish.completed` |
| `archiving` | `publish.completed` for the approved or closed version | `archive.written` |
| `done` | `archive.written` after approval | A new package for the case (back to `collecting`, as a new version) |
| `closed` | `archive.written` after closing | A person reopens it, as a new version |
| `failed` | `consolidation.failed` or a failed context update, after retries, with a reason and checkpoint | A person resumes it from the checkpoint |

**Task states**, the full list: `ready` or `waiting` (as built by the context layer) → `sent` → `answered`, `not_found` or `needs_human` (all **settled**), or `failed` (with a reason and checkpoint). A task is **closed** when it is settled, or failed with its retries used up. `needs_human` adds the task's ID to the open questions for the reviewer.

### 4.4 Rules

| Rule | Why |
| --- | --- |
| A task is sent only when every task in its `depends_on` is settled. If one of them failed, the task is not sent; it is marked `failed` with reason `dependency_failed` | Keeps the order the context layer asked for, and never runs a task on a missing answer |
| `depends_on` that names a missing task, or forms a loop, is refused at step 3, and the run is `failed` | The context layer already checks this, so the orchestrator checks it again at the boundary |
| Every command carries `attempt` and a `deadline`; no answer by the deadline counts as `failed` and is retried up to the limit in L6. The values are set with the agent specs | No task can hang the case |
| People are asked only **after consolidation**, in the review. No person is asked anything during the context or multi-agent layers. The one exception is a Guardrails hold (§4.10), where the owner of a stopping class decides during consolidation | The reviewer sees everything at once, and the flow isn't held up mid-way; serious findings can't wait for the review |
| `context.update` is sent only after `review.decided` with `approved`, from a person holding the reviewer role | Unapproved AI output never becomes context or memory for later cases |
| `rejected` needs at least one feedback point, each with a type, and the next round must account for every one of them | No comment is lost |
| The orchestrator routes feedback **by its type and the requirement's provenance**, never by reading the comment. The plan is posted to the review channel before it runs | The orchestrator stays rule-based and testable, and the reviewer sees what their feedback will trigger |
| The Brain is started only for `missing_or_wrong` and `add` feedback, and only for the topics concerned | Feeding all feedback to the Brain would re-open the whole case each round |
| Only an approved case writes to past data. Every finished case, approved or closed, is archived | Past data holds only what a person approved; nothing is lost when a case is closed |
| A review decision is accepted from any channel set for the case, once; the first decision counts | The same decision can't be applied twice from two channels |
| Messages are processed once: a repeated `message_id` is ignored | Retries and redelivery can't send a task twice |
| Runs of one case run in parallel. They wait for each other only at the organise step and at consolidation (§4.6) | A new package isn't delayed by work it doesn't depend on |
| A failed task or step is always recorded as `failed`, with a reason code and a checkpoint (§4.5) | Failures are visible and can be resumed, never hidden |
| `not_found` is an answer, not a failure | Searching and finding nothing is a result, and common on the first run |
| A failed task doesn't stop consolidation. Every requirement that relies on it is marked unverified with the reason, and the review request lists the failures | One broken agent doesn't block the BRD and ERD, and the reviewer sees every gap before deciding |
| The orchestrator never reads or changes content | Its decisions can be tested from IDs and statuses alone, and it can't be steered by content in the evidence |

### 4.5 Failures

A failure is never counted as success. Every failed task or step gets a failure record, in the run record (tasks, context) or the case record (consolidation, update). It is also emitted as a span event (§6).

```json
{
  "task_id": "task-RC-2026-0142-live-0001",
  "step": "agents",
  "status": "failed",
  "reason": "tool_unavailable",
  "detail": "the model gateway did not respond",
  "failed_in": "S2 model.run",
  "attempts": 3,
  "checkpoint": {
    "key": "case/RC-2026-0142/checkpoints/task-RC-2026-0142-live-0001/3-S1.json",
    "after_step": "S1",
    "next_step": "S2"
  },
  "first_failed_at": "2026-10-15T09:20:02Z",
  "failed_at": "2026-10-15T09:31:40Z"
}
```

This record is an example. In the walk-through above, T4 is answered.

| Reason code | Meaning |
| --- | --- |
| `deadline_missed` | No answer by the command's deadline |
| `tool_unavailable` | A system the agent needs did not respond |
| `tool_error` | A system answered with an error |
| `invalid_reply` | The reply did not match the task's `reply_schema` |
| `guardrail_blocked` | The reply was stopped by an output check |
| `dependency_failed` | A task in `depends_on` failed, so this one was never sent |
| `limit_reached` | A limit in §4.7 was reached before the work finished |
| `internal_error` | Any other error, with `detail` |

**Checkpoints.** Every layer and agent saves a checkpoint after each step it completes, and reports its key in the failure. A retry or a resume starts from `next`, not from the beginning. For example, the context layer resumes from the last window it finished.

**What happens after a failure:**
1. The orchestrator retries from the checkpoint, up to the limit in L6.
2. If the task still fails, it stays `failed`. Tasks that depend on it are marked `failed` with `dependency_failed`.
3. Consolidation still runs once every task is closed. Every requirement that relies on a failed task is marked **unverified** with the reason.
4. The review request lists `failed_tasks`. The reviewer can approve with the gaps, or reject with comments. In the next round, failed tasks are sent again from their checkpoint.

A failed context step or consolidation can't produce anything useful, so it stops that run or case in `failed` until a person resumes it from the checkpoint.

### 4.6 Several packages for one case

Each package gets its own run, and runs of the same case run in parallel. They wait for each other only where they depend on each other:

| Part | Parallel? | Why |
| --- | --- | --- |
| Ingestion, and the context layer's C1 to C4 | Yes | Each package's parts are separate |
| Context layer's C5 and C6 (organise into topics, build tasks) | One run at a time per case, for a short wait | Both packages may mention DLP-482. The second run must see the first run's topics, or there will be duplicate topics and duplicate tasks. The context layer holds this lock, and the case record shows it as `organise_lock` |
| Agent tasks | Yes | If a need has the same need type and inputs as a task that hasn't been sent yet, the new evidence joins that task. If that task was already sent, a new task carries only the new evidence and is `related_to` the earlier one, so the agent can reuse what it found |
| Consolidation and review | Once per round, after every run's tasks are closed | One case gets one BRD and one ERD per round |

A package that arrives while the case is waiting for review closes that request as `superseded`. When the new run's tasks are closed, the case consolidates again and sends a new request. A package that arrives after `done` starts a new run, and leads to a new version of the BRD and ERD.

### 4.7 Limits: loops, attempts and calls

Limits are set in L6 and layered. **The orchestrator holds the outer limits and passes each agent the most it may do for a task, in `agent.run` as `limits`. The agent enforces them inside the task. The tool gateway enforces the per-call limits for every tool.** An inner limit can never be larger than the one outside it: the orchestrator sends the smaller of the agent's own limit and what is left of the case's budget.

All values below are **proposals**, to be confirmed.

| Layer | Limit | Enforced by | Proposed | When reached |
| --- | --- | --- | --- | --- |
| Case | Review rounds | Orchestrator | 3 | The review offers only `approved` or `closed` (`rounds_left` is 0) |
| Case | Runs in parallel | Orchestrator | 5 | Further packages wait |
| Case | Model calls, all layers | Orchestrator | 400 | No new tasks start. Running ones finish. The case goes to review with the unchecked needs listed |
| Case | Tool calls, all agents | Orchestrator | 600 | As above |
| Round | Tasks per round | Orchestrator | 30 | Tasks over the limit are not sent; their needs go to the review as unchecked, with `limit_reached` |
| Task | Attempts (first try plus retries) | Orchestrator | 3 | The task is `failed` |
| Task | Deadline | Orchestrator | Precedent Agent 5 min, Live System Verifier 5 min, External Research Agent 15 min | The attempt counts as failed with `deadline_missed` |
| Task | Policy Agent deadline (10 min) and limits | **Consolidation layer**, which starts the Policy Agent; its `usage` comes back in `consolidation.completed` | The Critics + Guardrails stage records it as failed with `deadline_missed` |
| Review | Reminder, then escalation | Orchestrator | Reminder after 1 day; escalation to the reviewer's manager role after 3 days | The request stays open; nothing is decided for the reviewer |
| Agent | Internal loops (for example, widening a search) | Agent | Precedent 2, Live System Verifier 1, External Research 1, Policy Agent 1 | The agent stops looping and answers with what it has, or returns `not_found` |
| Agent | Model calls per task | Agent | Precedent 4, Live System Verifier 3, External Research 8, Policy Agent 1 per requirement (with all its text policies) | `failed` with `limit_reached` |
| Agent | Calls per tool per task | Agent | See the multi-agent layer spec, per agent | That tool can't be called again for this task |
| Tool | Timeout per call | Tool gateway | 20 s | The call fails |
| Tool | Retries per call | Tool gateway | 2, with backoff | `tool_unavailable` or `tool_error` |
| Tool | Calls per minute, per system | Tool gateway | Set per system | Calls wait |

Every `agent.completed` reports `usage`: model calls, loops and calls per tool. The orchestrator subtracts it from the case's budget.

### 4.8 Review feedback and the revision plan

**Feedback goes to the orchestrator, never straight to the Brain.** Sending every comment to the Brain would make it re-read the whole case each round, change topics nobody commented on, and lose track of what was asked. Instead:

1. **The reviewer types each feedback point** in the channel, choosing from `feedback_types`, and attaches it to a requirement, an open question or a policy flag.
2. **The orchestrator builds a revision plan by rule**, from each point's type and the requirement's provenance (topics, tasks), never from the comment text.
3. **The plan is posted to the review channel** before it runs, so the reviewer sees what their feedback will trigger.
4. **The plan runs.** Only what the feedback needs is redone; everything else is reused.
5. **Consolidation runs once more** with all the feedback, and must account for every point. Then the next review (step 8).

**Feedback types and what each triggers** (rules in L6):

| Type | Means | Action | Brain started? |
| --- | --- | --- | --- |
| `answer` | Answers an open question | `consolidate_only`: consolidation uses the answer | No |
| `edit` | Change a requirement's wording, details or priority | `consolidate_only` | No |
| `remove` | Drop a requirement | `consolidate_only` | No |
| `accept_flag` | Accept a policy flag, with a reason | `consolidate_only`: the flag stays, marked accepted with the reason | No |
| `recheck` | A fact may be wrong or out of date | `rerun_task`: the tasks behind the requirement run again, with the comment attached. A requirement no agent finding backs (only the case's own words) has no task to re-run: its topic is re-read instead (`revise_context`, scoped to the requirement), so the comment's new needs become new tasks for the agents | No, or yes when nothing backs the requirement |
| `missing_or_wrong` | The draft missed something, or misread a source | `revise_context`: `context.revise`, scoped to the requirement's topics | Yes, for those topics only |
| `add` | Something the draft doesn't have at all | `revise_context`, with a new topic | Yes, for the new topic only |

Whatever the actions, consolidation runs once at the end of the round, and its Critics + Guardrails stage and Policy Agent run again on the new draft.

**Step 12. Orchestrator → Human review: `revision.plan`** for round 2, from the round 1 feedback:

```json
{
  "command": "revision.plan",
  "revision_id": "rvp-RC-2026-0142-r2",
  "case_id": "RC-2026-0142",
  "round": 2,
  "from_review_id": "rev-RC-2026-0142-r1",
  "actions": [
    { "action_id": "a1", "action": "rerun_task", "feedback_ids": ["fb-r1-03"],
      "targets": { "req_ids": ["FR-09"], "task_ids": ["task-RC-2026-0142-live-0002"] },
      "new_task_id": "task-RC-2026-0142-live-0003" },
    { "action_id": "a2", "action": "consolidate_only", "feedback_ids": ["fb-r1-01", "fb-r1-02"],
      "targets": { "question_ids": ["T11-n1"], "req_ids": ["FR-07"] } }
  ],
  "brain_started": false,
  "reused": { "task_ids": ["task-RC-2026-0142-live-0001", "task-RC-2026-0142-research-0001", "task-RC-2026-0142-past-0001"] },
  "then": "consolidation.run, round 2, with all round 1 feedback",
  "posted_to": [ { "type": "slack", "target": "#proj-genai-dlp" } ]
}
```

**Step 13. Carrying out the plan.**
- **`rerun_task`:** an `agent.run` for the new task, with `rerun_of` (the earlier task) and `feedback_ids`. The agent reads the comment itself, by key.
- **`revise_context`:** a `context.revise` with the scope ([context layer spec](context-layer-spec.md), section 7). Its tasks then run as usual.
- **Order:** re-runs and scoped context runs go in parallel. When all are closed, `consolidation.run` for the round:

```json
{
  "command": "consolidation.run",
  "run_id": "run-RC-2026-0142-02",
  "case_id": "RC-2026-0142",
  "round": 2,
  "revision_id": "rvp-RC-2026-0142-r2",
  "feedback_key": "case/RC-2026-0142/reviews/rev-RC-2026-0142-r1.json",
  "feedback_ids": ["fb-r1-01", "fb-r1-02", "fb-r1-03"],
  "previous_outputs": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_v1.json" },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_v1.json" }
  ],
  "tasks": [
    { "task_id": "task-RC-2026-0142-live-0003", "status": "answered", "rerun_of": "task-RC-2026-0142-live-0002", "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0003.json" }
  ],
  "reused_task_ids": ["task-RC-2026-0142-live-0001", "task-RC-2026-0142-research-0001", "task-RC-2026-0142-past-0001"],
  "outputs": ["brd", "erd"]
}
```

Consolidation returns version 2 with `feedback_resolution`: for each feedback point, `addressed` and how, or `not_addressed` and why. Code checks that every point is there. The next `review.request` shows this as `changes_since_last_round`.

**In the example:** round 2 needed no Brain. In the round 2 review, the reviewer sends one `missing_or_wrong` point on FR-04 (*"FR-04 only covers the browser. The customer said the desktop app too. Check whether DLP-482 includes it."*). Round 3's plan therefore has one `revise_context` action scoped to topic T4. The Brain reads only T4 and that feedback, and raises one new check of DLP-482 ([context layer spec](context-layer-spec.md), section 7). The reviewer approves round 3.

### 4.9 Closing a case and the case archive

The reviewer can **close** a case at any review: when the work is good enough as it stands, when it is no longer needed, or when the round limit is reached and they don't approve.

**Step 14. Orchestrator → Consolidation layer: `consolidation.finalize`**. In this example, as if the reviewer had closed the case in round 2 instead of rejecting it:

```json
{
  "command": "consolidation.finalize",
  "case_id": "RC-2026-0142",
  "round": 2,
  "review_id": "rev-RC-2026-0142-r2",
  "reason": "Customer paused the project.",
  "closed_by": { "person_id": "u-1042", "role": "requirement_owner" },
  "basis": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_v2.json" },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_v2.json" }
  ]
}
```

Consolidation produces the final version **as it stands**. Nothing is re-run. Every open question, unaddressed feedback point, policy flag and unverified requirement is listed as open. The outputs are marked `closed, not approved`.

**Step 15.** `consolidation.completed` with the final outputs.

**Step 16. Orchestrator → Case archive: `archive.write`** (after approval or closing)

```json
{
  "command": "archive.write",
  "case_id": "RC-2026-0142",
  "final_status": "closed",
  "final_outputs": [
    { "kind": "brd", "key": "case/RC-2026-0142/outputs/brd_final.json" },
    { "kind": "erd", "key": "case/RC-2026-0142/outputs/erd_final.json" }
  ],
  "include": ["all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots", "run_records", "case_record"],
  "classification": "internal"
}
```

**Step 17.** `archive.written` with the `archive_key`. The case becomes `closed` (or `done` after approval).

| | Approved case | Closed case |
| --- | --- | --- |
| Final outputs | The approved version | The version as it stood, marked `closed, not approved` |
| Past data | **Written** (step 10) | **Not written**. Later cases don't treat it as precedent |
| Case archive | Written | Written |
| Can it be reopened? | A new package starts a new version | A person reopens it, as a new version |

The case archive is written once and then read-only. Retention follows the case's classification.

### 4.10 Guardrails hold during consolidation

When the Guardrails check finds a stopping class (§5.5), consolidation pauses and reports to the orchestrator. The orchestrator asks the person who owns that class, through their channel, as in the original sketch (Guardrails fail → HITL → Approve + comment → Critics). The rest of the draft waits.

| # | From → To | Message | What happens next |
| --- | --- | --- | --- |
| 7a | Consolidation layer → Orchestrator | `consolidation.held` | Lists each finding: class, requirement, the matched text's location |
| 7b | Orchestrator → owner of the class | `guardrail.review.request` | Sent through the owner's channels. The owner role per class is set in L6 |
| 7c | Owner → Orchestrator | `guardrail.review.decided` | Per finding: `fix` with a comment (consolidation removes or rewrites it), or `allow` with a reason (it isn't what the check thought) |
| 7d | Orchestrator → Consolidation layer | `consolidation.resume` | Consolidation applies the decisions, and the Critics + Guardrails stage runs again on the changed parts |

```json
{
  "event": "consolidation.held",
  "case_id": "RC-2026-0142",
  "round": 1,
  "hold_id": "hold-RC-2026-0142-r1-01",
  "findings": [
    { "finding_id": "gr-r1-01", "class": "personal_data", "req_id": "FR-11", "location": { "field": "details", "chars": "112-138" } }
  ]
}
```

The orchestrator still reads only IDs and classes. Each finding is decided once, and the hold counts against the case's limits (§4.7): if the same finding comes back after a `fix` twice, the case goes to review with it marked.

### 4.11 Publishing and versions

Every version of the BRD and ERD is **published** to a document repository, so it is never lost and its history is kept: each round's draft, the approved version, and a closed case's final version. Publishing is for people. It is **not** a context or memory update: a published draft is never readable by the Brain or the agents, and only an approved version's records reach past data (step 10).

| | Publishing | Context and memory update |
| --- | --- | --- |
| What | The documents: JSON, Markdown, PDF | Approved requirements, rationale and decisions, as records |
| For whom | People: reviewers, the customer team, engineering | The system: the Brain and the agents on later cases |
| Where | The document repository (and, on approval, the destinations in L6) | Case context (L1), past data (L2) |
| When | Every version | Only after approval |

**Step 7e. Orchestrator → Publisher: `publish.request`** (draft, round 1)

```json
{
  "command": "publish.request",
  "case_id": "RC-2026-0142",
  "round": 1,
  "mode": "draft",
  "documents": [
    { "kind": "brd", "doc_id": "brd-RC-2026-0142", "version": 1, "key": "case/RC-2026-0142/outputs/brd_v1.json",
      "renditions": { "md": "case/RC-2026-0142/outputs/brd_v1.md", "pdf": "case/RC-2026-0142/outputs/brd_v1.pdf" }, "content_sha256": "3f9a…c41e" },
    { "kind": "erd", "doc_id": "erd-RC-2026-0142", "version": 1, "key": "case/RC-2026-0142/outputs/erd_v1.json",
      "renditions": { "md": "case/RC-2026-0142/outputs/erd_v1.md", "pdf": "case/RC-2026-0142/outputs/erd_v1.pdf" }, "content_sha256": "8b21…07d3" }
  ],
  "destinations": ["document_repository"],
  "classification": "internal"
}
```

The orchestrator passes keys and hashes only; the Publisher reads the files.

**Step 7f. Publisher → Orchestrator: `publish.completed`**

```json
{
  "event": "publish.completed",
  "case_id": "RC-2026-0142",
  "round": 1,
  "mode": "draft",
  "published": [
    { "kind": "brd", "version": 1, "status": "draft", "destination": "document_repository", "url": "docrepo://RC-2026-0142/brd/v1", "content_sha256": "3f9a…c41e" },
    { "kind": "erd", "version": 1, "status": "draft", "destination": "document_repository", "url": "docrepo://RC-2026-0142/erd/v1", "content_sha256": "8b21…07d3" }
  ],
  "failed": [],
  "published_at": "2026-10-16T14:02:40Z"
}
```

The review request (step 8) then carries these links. The reviewer reads the published draft, and earlier drafts stay one click away.

**Steps 11a–11b** publish the approved version with `"mode": "approved"`, and **steps 15a–15b** publish a closed case's final version with `"mode": "closed"`. On approval the destinations can include more than the repository, as set in L6 for the case type (for example a wiki space, a shared drive, or the ticket system).

**The document repository's record** for the BRD, after approval in round 3:

```json
{
  "doc_id": "brd-RC-2026-0142",
  "case_id": "RC-2026-0142",
  "title": "GenAI DLP for Globex",
  "current": 4,
  "versions": [
    { "version": 1, "round": 1, "status": "superseded", "was": "draft", "published_at": "2026-10-16T14:02:40Z", "content_sha256": "3f9a…c41e", "url": "docrepo://RC-2026-0142/brd/v1" },
    { "version": 2, "round": 2, "status": "superseded", "was": "draft", "published_at": "2026-10-17T16:20:05Z", "content_sha256": "a7c0…5e12", "url": "docrepo://RC-2026-0142/brd/v2" },
    { "version": 3, "round": 3, "status": "superseded", "was": "draft", "published_at": "2026-10-18T15:40:22Z", "content_sha256": "c2b9…7f04", "url": "docrepo://RC-2026-0142/brd/v3" },
    { "version": 4, "round": 3, "status": "approved", "approved_by_role": "requirement_owner", "approved_at": "2026-10-19T10:04:00Z", "published_at": "2026-10-19T10:06:11Z", "content_sha256": "d4e8…91ab", "url": "docrepo://RC-2026-0142/brd/v4" }
  ],
  "renditions": ["json", "md", "pdf"]
}
```

**Rules:**

| Rule | Why |
| --- | --- |
| A version is written once and never changed. A new round, an approval or a new package creates a new version. The approved version is written from the approved draft without the draft watermark, so it has a hash of its own | History can't be lost or rewritten |
| Every version keeps its status. Drafts and closed versions carry their status in the document and a watermark in the PDF | Nobody mistakes a draft for the approved version |
| `current` points to the approved version if there is one, otherwise to the latest draft | Readers land on the right version |
| The published content hash equals the hash in the case output store and the archive | Anyone can check a published copy is genuine |
| Publishing is requested from the orchestrator's outbox and is idempotent per document, version and destination | A retry never creates a duplicate version |
| Access to the repository follows the case classification. Links in channels point to it; channels never carry the documents themselves | Forwarding a link doesn't open the document to people without access |
| The Publisher is the only component with write access to the repository and the destinations. It runs as its own identity, `svc:publisher` | Agents and layers stay read-only towards places people read |
| A failed publish is retried; after the limit, the round still goes to review with the case store's copy linked, and the failure is shown | A repository outage doesn't stop the review |

## 5. Org policy

The org has policies every requirement must respect, for example *"we don't give a discount above 20%"*. Policy is **context the agents work within**, and is **checked again** before review.

### 5.1 Where policies live: the policy registry

- **A separate store**, outside the case context, L6 and past data. Policies apply to every case and are owned by people outside this system.
- **Owned by the org's policy teams.** Each policy has an owner, for example Finance for discounts and GRC for security. Policies are versioned and have an effective date.
- **Read-only** for every layer and agent.
- **Authoritative only from the registry.** A policy document that arrives in a package (like `CP-17_v4.pdf`) is only evidence.
- **Every check records the `policy_id` and `version` it used.**

```json
{
  "policy_id": "POL-COM-004",
  "version": "3",
  "kind": "commercial",
  "title": "Maximum discount",
  "statement": "Discounts above 20% are not offered without written VP Sales approval.",
  "scope": { "case_types": ["customer_requirements"], "product_areas": ["*"], "regions": ["*"] },
  "check": { "type": "numeric_limit", "field": "discount_percent", "max": 20 },
  "exception": { "approver_role": "vp_sales" },
  "owner": "finance",
  "effective_from": "2026-01-01"
}
```

### 5.2 Kinds of policy

| Kind | Example | `check.type` |
| --- | --- | --- |
| Commercial | Discount ≤ 20%; minimum contract term | Rule: `numeric_limit`, `allowed_values` |
| Security | Restricted data must be blocked, not only logged | Rule where possible, otherwise `text` |
| Compliance and legal | Customer data must not reach unapproved AI services | `text` |
| Data handling | Consent, external models, personal data | Rule, enforced in ingestion |
| Product and engineering | Supported platforms; required standards | Rule or `text` |
| Delivery | No delivery commitment before engineering sizing | `text` |

### 5.3 Where policy enters the flow

| Stage | What happens |
| --- | --- |
| Ingestion | Data-handling policy: consent, model policy, personal data (already in the ingestion spec) |
| Context layer, C2 Warm-up | Loads the policies in scope for the case (by case type, product area, region, account) into the brief as a **policy index**: ID, version, kind, title |
| Context layer, C4/C5 Brain | Uses the index to notice statements that touch a policy |
| Context layer, C6 Task builder | Attaches the **full text of the policies in scope for each task** to the `agent_task` as `policies[]`, chosen by rule. Never the whole registry |
| Multi-agent layer | Every agent works with its task's policies in view, and checks **rule-type** policies against its answer by code. It doesn't judge text policies; the Policy Agent does that once per requirement |
| Consolidation, Critics + Guardrails | The **Policy Agent** checks every requirement in the draft BRD and ERD against every policy in scope |
| Human review | Mismatches are listed in `policy_flags` as "Does not match policy". The reviewer decides |

### 5.4 Rules

| Rule | Why |
| --- | --- |
| A policy mismatch is **marked "Does not match policy", not blocked**. It doesn't fail the Guardrails check | Agreed decision. The reviewer sees every mark |
| A **rule-type policy** (`numeric_limit`, `allowed_values`, `forbidden_values`) is checked by **code**, and its result is final. No model can overrule it | "30% is above 20%" must never depend on a model |
| A **text policy** is judged by the agent, which quotes the clause and the requirement. A person sees it at review | Text policies need judgment, so a person sees the reasoning |
| Only the policies in scope go into a task | Keeps tasks small and the relevant policies visible |

### 5.5 Guardrails versus policy marks

The consolidation layer's Critics + Guardrails stage looks at the draft BRD and ERD before anyone reviews it. **Not every finding is treated the same.** A finding in a serious class stops the draft and goes to a person straight away. A policy mismatch only marks the requirement, and the draft goes on to review.

| Finding | Class | Example | What happens |
| --- | --- | --- | --- |
| Personal data | Guardrails, **stops** | A real name, email address or phone number in a requirement, instead of its token | Held for a person now (§4.10) |
| Insider information | Guardrails, **stops** | Information the audience must not see: another customer's data, internal margins, unreleased plans, internal-only security details in a customer-facing BRD | Held for a person now |
| Secrets | Guardrails, **stops** (proposed) | Credentials, keys, internal links with tokens | Held for a person now |
| Injected content | Guardrails, **stops** (proposed) | Text in the draft that came from a quarantined or suspicious part | Held for a person now |
| Policy mismatch | **Mark only** | FR-07 accepts logging only; POL-SEC-017 says logging alone is not enough | Marked **"Does not match policy"**, with the policy and the reason. Goes on to review |
| Unverified | **Mark only** | A requirement that relies on a failed task | Marked unverified, with the reason. Goes on to review |

The list of stopping classes is kept in L6, so it can grow without a code change. "Secrets" and "injected content" are proposals, to confirm.

## 6. Observability

Every step can be traced, measured and watched. This section fixes **what** is recorded at each step. How it is collected, stored and shown will be decided later.

### 6.1 How one case is traced

- **One trace per case.** The Gateway sets the `trace_id` for a case's first package, and reuses it for every later package of the same case. It is carried in every message envelope, so every run and round of the case shows on one timeline.
- **One span per step.** Each layer, each box inside a layer, and each agent task opens a span when it starts and closes it when it ends. A span has its own status and duration. Spans nest: layer, then box, then call.
- **The run record is the checkpoint.** The orchestrator updates it on every event (§4.3), so the latest state of a case can always be read from one place, and a run can resume from it.
- **IDs, not content.** Traces, metrics and logs hold IDs, counts, statuses, durations and reason codes. They never hold part text, quotes, verdicts or personal data. To see content, a person follows an ID to the case store, under its access rules.

**IDs that link everything:**

| ID | Set by | Links |
| --- | --- | --- |
| `trace_id` | Ingestion (Gateway), once per case | Every message and span of the case, across all its packages and rounds |
| `case_id` | Requirement Sources | All runs and packages of one case |
| `package_id` | Gateway | One submission and its files |
| `run_id` | Orchestrator | One run: one package, or one revision round (§4.3) |
| `message_id` | Sender of each message | One message; used to drop duplicates |
| `dispatch_id`, `task_id` | Context layer (C6) | The tasks of one dispatch, and each agent's work |
| `review_id`, `round` | Orchestrator | One review request and its decision; the round it belongs to |
| `revision_id`, `action_id` | Orchestrator | One revision plan and each of its actions |
| `archive_key` | Case archive | The archived case |

### 6.2 What is recorded at each step

| # | Step | Span | Metrics | Events and logs |
| --- | --- | --- | --- | --- |
| 1 | Ingestion → `package.ingested` | One per package, with child spans for Gateway, each adapter, To-buffer, Guardrails Service and Upload | Files accepted, rejected, quarantined; parts per file; coverage per file; time per box | Rejection reason codes; guardrail findings by type; files with incomplete coverage |
| 2 | Orchestrator → `context.run` | Orchestrator dispatch span | Time from `package.ingested` to `context.run`; runs in parallel per case | Run opened |
| 3 | Context layer → `context.completed` | One per box C1 to C6; one child per window in C4 | Windows; items found; items dropped by each check; topics; needs by type; tasks per case; model calls and their duration; time waiting for the case's organise lock | Checks that failed, with reason; windows retried; Brain calls retried; checkpoints saved |
| 4 | Orchestrator → `agent.run` | One per task send | Tasks ready vs waiting; time a task waits on `depends_on` | Task sent; task released by `depends_on` |
| 5 | Agent → `agent.completed` | One per task, with child spans for each tool call | Duration per agent; status counts (`answered`, `not_found`, `needs_human`, `failed`); attempts; tool calls per task | Failure records with reason code and checkpoint; deadline misses; retries and resumes; `dependency_failed` tasks |
| 6–7 | Consolidation | One per consolidation run; the time the case waits for all runs is its own span | Duration; requirements produced; open items; requirements marked unverified | Consolidation failures with reason |
| 8–9 | Human review | One per review request, kept open until decided | Time to decision; decisions by type; feedback points per round; rounds per case; channel used | Who decided, in which role and channel (audit) |
| 12–13 | Revision | One per round, from `revision.plan` to the next `review.request` | Feedback points by type; actions by type; whether the Brain was started; tasks re-run; results reused | Feedback points not addressed, with reason |
| 7a–7d | Guardrails hold | One per hold, kept open until every finding is decided | Findings by class; time held; `fix` vs `allow` | Who decided each finding, and why |
| 7e–7f, 11a–11b, 15a–15b | Publish | One per publish request, with one child span per document and destination | Versions published by status; publish time; retries | Failures by destination and reason |
| 14–17 | Close and archive | One per close or archive | Cases closed vs approved; rounds before closing; archive size | Who closed, and why |
| 10–11 | Context update | One per update | Records written to the case context and past data | Update failures with reason |

Every span ends with one of `ok`, `not_found`, `failed` or `cancelled`. A `failed` span carries a reason code and the step it failed in.

### 6.3 Monitoring

| What is watched | Signal | Why |
| --- | --- | --- |
| Where each case is | Run state from the run record | Anyone can answer "where is this case?" without reading logs |
| Stuck runs | A run with no event for longer than its step's deadline | Finds cases that stopped without failing |
| Failures | Failed steps and tasks per layer and agent, by reason code; runs and cases in `failed` waiting for a person | Shows which part breaks, why, and what is waiting to be resumed |
| Unverified requirements | Requirements in a BRD or ERD that rely on a failed task | The reviewer, and the team, see the gaps |
| Deadline misses | Commands with no answer by their deadline | An agent or channel that is slow or down |
| Safety | Quarantined parts and guardrail findings per package | A rise can mean an attack, or a rule that's too strict |
| Brain quality | Share of items dropped by code checks; windows retried | A rise means the Brain output is drifting |
| Human waiting time | Age of open review requests | People, not machines, are often the slowest step |
| Rounds | Rounds per case; cases that hit the round limit; cases closed without approval | A rise means drafts aren't good enough first time |
| Limits | Tasks and cases that hit a limit in §4.7, by limit | Limits too tight, or an agent looping |
| Load | Runs and tasks in flight; queue length | Capacity planning |

Alert thresholds are set later, with the layer specs and the orchestrator limits in L6.

## 7. What each layer spec now says about the hand-off

| Spec | Input comes from | Output goes to |
| --- | --- | --- |
| Ingestion layer | Requirement Sources | Orchestrator: `package.ingested` |
| Context layer | Orchestrator: `context.run`; `context.revise` (scoped, context spec section 7); `context.update` (update spec, to write) | Orchestrator: `context.completed`; `context.updated` |
| Consolidation layer, closing | Orchestrator: `consolidation.finalize` | Orchestrator: `consolidation.completed` |
| Publisher | Orchestrator: `publish.request` (draft, approved, closed) | Orchestrator: `publish.completed`, `publish.failed` |
| Case archive | Orchestrator: `archive.write` | Orchestrator: `archive.written` |
| Human review (to write) | Orchestrator: `review.request`, through Slack, email or other channels | Orchestrator: `review.decided` |
| Multi-agent layer | Orchestrator: `agent.run` | Orchestrator: `agent.completed` |
| Consolidation layer | Orchestrator: `consolidation.run`, `consolidation.resume` | Orchestrator: `consolidation.completed`, `consolidation.held`, `consolidation.failed` |

## 8. Decisions

| Question | Decision |
| --- | --- |
| When do agent results update the case context and memory? | **Only after the reviewer approves.** Then the orchestrator sends `context.update`, and the context layer writes the approved results to the case context (L1) and past data (L2). Before approval, results exist only as task results |
| Is human review required, and how are people reached? | **Yes, always, after consolidation.** The orchestrator sends `review.request` through the channels set for the case: Slack, email or others. The reviewer reads and gives feedback there |
| When are people asked? | **In the review, after consolidation.** Questions only a person can answer become open questions in the draft. There is no person-facing agent in the multi-agent layer. The one exception is a Guardrails hold during consolidation (§4.10) |
| What happens on rejection? | **Reject with typed feedback, then a new round.** The orchestrator routes each point by its type in a revision plan shown to the reviewer. Only `missing_or_wrong` and `add` start the Brain, scoped to the topics concerned. The next draft accounts for every point |
| Where do the documents live? | **Every version is published** to a versioned document repository: each round's draft before review, the approved version, a closed case's final version. Never overwritten. On approval, also to the destinations set in L6. Publishing is not a memory update (§4.11) |
| Can a case be closed without approval? | **Yes.** The reviewer closes it; it is consolidated as it stands and archived. It isn't written to past data |
| How many loops and calls? | **Layered limits** (§4.7): orchestrator for the case, rounds and tasks; agent inside a task; tool gateway per call. Values proposed, to confirm |
| Do agents know the policies before they answer? | **Yes.** C6 attaches the policies in scope to each task, they are in the agent's working context from its first step, and the agent checks its answer against them before replying |
| Retry count and deadlines per agent (L6) | **To be set** with the orchestrator's limits |
| Where org policies live | **A separate policy registry**, versioned, owned by the org's policy teams, read-only for agents |
| What a policy mismatch does | **Marked "Does not match policy", not blocked.** The reviewer sees it in `policy_flags` |
| Which Guardrails findings stop the draft? | **Only the serious classes** (§5.5): personal data, insider information, and the others listed there. They go to a person straight away. A policy mismatch is never one of them |
| Who can reopen a closed case? | **Only a person** |
| Can a model overrule a rule-type policy check? | **No.** The code result is final; the outcome is still a flag |
| Which policies an agent gets | **Only those in scope for its task**, attached by C6 by rule, with full text |
| Where the Policy Agent runs | **In the consolidation layer's Critics + Guardrails stage**, after the draft exists |
| Agent names | Precedent Agent, Live System Verifier, External Research Agent, Policy Agent |
| Do we need reasoning? | **Yes, at two levels** (§3.1). Every requirement carries a checked rationale, shown to the reviewer and stored with the approved requirement. Inside model steps, reasoning is set per step: `structured` where a reviewer will ask why, `internal` or `off` elsewhere, decided by evals |
| Do agents judge text policies? | **No.** They check rule-type policies by code; the Policy Agent judges text policies once per requirement |
