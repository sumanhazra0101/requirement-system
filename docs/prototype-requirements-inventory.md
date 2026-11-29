# Prototype Requirements Inventory

*Extracted 2026-11-29 from the five design specs: architecture-overview.md, ingestion-layer-spec.md, context-layer-spec.md, multi-agent-layer-spec.md, consolidation-layer-spec.md. This is the checklist the prototype implementation plan is traced against. Every row cites the spec line it comes from. Rows of type CONFLICT mark places where two specs disagree. GAP rows (at the end) are not requirements; they list things a working prototype needs that no spec states.*

## Counts

**Total inventory rows: 2688** (plus 27 GAP rows at the end, not counted as requirements).

**Second pass:** a re-read of every table and box spec added **93** rows (marked `2P` at the start of Notes).

### Per type

| Type | Rows |
| --- | --- |
| COMP | 208 |
| MSG | 391 |
| STATE | 126 |
| RULE | 758 |
| CHECK | 151 |
| CONFIG | 182 |
| LIMIT | 121 |
| FAIL | 70 |
| OBS | 102 |
| EVAL | 51 |
| SEC | 202 |
| OUT | 195 |
| UI | 58 |
| OPEN | 32 |
| CONFLICT | 41 |
| **Total** | **2688** |

### Per area (ID prefix)

| Prefix | Area | Rows |
| --- | --- | --- |
| ING | Ingestion layer | 364 |
| ORC | Orchestrator and master flow | 435 |
| CTX | Context layer | 254 |
| AGT | Agent shell, agents, Policy Agent, layer messages | 309 |
| CAP | Capabilities (model step, retrieval, live call, web, registry read, rule engine) | 201 |
| CON | Consolidation layer | 233 |
| PUB | Publisher, repository, versions, archive, output artifacts | 160 |
| SEC | Identity, roles, permissions, secrets | 234 |
| OBS | Observability | 111 |
| EVL | Evaluation | 59 |
| CFG | L6 and policy-registry configuration | 236 |
| UI | Person-facing | 60 |
| OPN | Open decisions | 32 |
| | **Total** | **2688** |

### Per area by type

| Prefix | COMP | MSG | STATE | RULE | CHECK | CONFIG | LIMIT | FAIL | OBS | EVAL | SEC | OUT | UI | OPEN | CONFLICT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ING | 26 | 93 | 19 | 145 | 41 | 6 | 15 | 9 |  |  |  | 7 |  |  | 3 |
| ORC | 28 | 94 | 68 | 181 | 14 | 1 | 29 | 9 |  |  |  | 5 | 1 |  | 5 |
| CTX | 11 | 82 | 9 | 115 | 19 |  | 2 | 2 |  |  |  | 6 |  |  | 8 |
| AGT | 41 | 40 | 18 | 119 | 30 | 1 | 2 | 20 |  |  |  | 27 | 1 |  | 10 |
| CAP | 60 | 35 |  | 46 | 16 | 4 | 19 | 15 |  |  |  | 5 |  |  | 1 |
| CON | 21 | 26 | 5 | 83 | 23 |  | 14 | 7 |  |  |  | 46 |  |  | 8 |
| PUB | 7 | 15 | 7 | 34 | 1 |  |  | 1 |  |  |  | 95 |  |  |  |
| SEC | 6 | 2 |  | 6 | 7 |  |  | 7 |  |  | 202 | 1 |  |  | 3 |
| OBS | 1 |  |  | 5 |  |  |  |  | 102 |  |  |  |  |  | 3 |
| EVL | 2 | 2 |  | 2 |  |  | 1 |  |  | 49 |  | 3 |  |  |  |
| CFG | 4 |  |  | 21 |  | 170 | 39 |  |  | 2 |  |  |  |  |  |
| UI | 1 | 2 |  | 1 |  |  |  |  |  |  |  |  | 56 |  |  |
| OPN |  |  |  |  |  |  |  |  |  |  |  |  |  | 32 |  |

Rows are grouped by the spec they come from (Master, Ingestion, Context, Multi-agent, Consolidation), then by section. IDs are numbered per prefix in reading order across that grouping. A prefix names the area; the Type column names the kind of item.

## Master


### Master — §1 The rule

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-001 | RULE | No layer calls another layer; every layer reports to the orchestrator when it finishes; only the orchestrator starts the next piece of work | architecture-overview.md:21 | Core rule |
| ORC-002 | COMP | Orchestrator is the one place that knows where each case is, which tasks are running/waiting/done/failed, and what to do next | architecture-overview.md:21-25 |  |
| ORC-003 | RULE | The orchestrator (not ingestion) starts the context layer, on `package.ingested` | architecture-overview.md:29 |  |
| ORC-004 | RULE | The orchestrator (not the context layer) sends the agent tasks, from the dispatch the context layer returns | architecture-overview.md:30 |  |
| ORC-005 | RULE | The orchestrator releases a task that waits for another when the task it waits for reports back | architecture-overview.md:31 |  |
| ORC-006 | RULE | The orchestrator decides consolidation can start, when every task of every run of the case is closed | architecture-overview.md:32 | Ref §4.3 |
| UI-001 | RULE | The orchestrator asks people to review once, after consolidation, through the channels set for the case (Slack, email or others) | architecture-overview.md:33 |  |
| ORC-007 | RULE | The orchestrator decides what review feedback triggers, by rule from each feedback point's type, in a revision plan | architecture-overview.md:34 | Ref §4.8 |
| UI-002 | UI | Revision plan is shown to the reviewer before it runs | architecture-overview.md:34 |  |
| PUB-001 | RULE | The Publisher, started by the orchestrator, keeps every version of the documents (draft, approved, closed) where people can find them | architecture-overview.md:35 | Ref §4.11 |
| UI-003 | UI | The reviewer closes a case; the orchestrator then has it consolidated as it stands and archived | architecture-overview.md:36 | Ref §4.9 |
| ORC-008 | RULE | Limits ownership: orchestrator limits the case, rounds and tasks; each agent limits inside its task; tool gateway limits per call | architecture-overview.md:37 | Ref §4.7 |
| ORC-009 | RULE | Only the context layer writes approved results into case context and past data, started by the orchestrator, only after a person approves | architecture-overview.md:38 |  |
| ORC-010 | RULE | Working records (parts, brief, topics, tasks) are written to L1 on every run; requirements, decisions and answers become approved records and reach past data only at step 10 | architecture-overview.md:38 |  |
| OBS-001 | OBS | One run record per case is where to look when a case is stuck | architecture-overview.md:39 | See CONFLICT ORC-150 (per case vs per run) |
| ORC-011 | RULE | Orchestrator is rule-based: never reads content (parts, quotes, verdicts); reads only IDs, statuses and `depends_on` links and acts on them by rule | architecture-overview.md:41 |  |
| ORC-012 | RULE | Deciding what a case needs is the context layer's job; answering it is the agents' job (not the orchestrator's) | architecture-overview.md:41 |  |
| ORC-013 | RULE | Boxes inside a layer (e.g. context C1–C6) hand work to each other directly; the orchestrator sits only between layers | architecture-overview.md:43 |  |
| ORC-014 | OUT | Use case: from customer calls and surrounding material, extract requirements and produce a BRD and an ERD | architecture-overview.md:17 | 2P Running example case RC-2026-0142 |

### Master — §2 Architecture components

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-015 | COMP | Requirement Sources (feed the ingestion layer) | architecture-overview.md:47 | From component diagram |
| ORC-016 | COMP | Ingestion layer: turns a submission of raw files into a stored, parsed, safety-checked evidence package; talks to orchestrator | architecture-overview.md:53 | Sends `package.ingested` |
| ORC-017 | COMP | Ingestion box: Gateway | architecture-overview.md:47 | Detailed in ingestion spec |
| ORC-018 | COMP | Ingestion box: adapters | architecture-overview.md:47 | One per format (ingestion spec) |
| ORC-019 | COMP | Ingestion box: To-buffer | architecture-overview.md:47 |  |
| ORC-020 | COMP | Ingestion box: Guardrails Service | architecture-overview.md:47 |  |
| ORC-021 | COMP | Ingestion box: package store | architecture-overview.md:47 | S3 per manifest_key |
| ORC-022 | COMP | Orchestrator: keeps run records; triggers each layer, sends each agent task, collects every result, decides the next step; talks to every layer | architecture-overview.md:54 |  |
| ORC-023 | COMP | Context layer (Brain): loads package into case memory, warms up from metadata and past data, finds missing information, returns one task per missing piece | architecture-overview.md:55 |  |
| ORC-024 | COMP | Multi-agent layer: Precedent Agent, Live System Verifier, External Research Agent; each answers its tasks within the policies attached to each task | architecture-overview.md:56 |  |
| ORC-025 | COMP | Agent: Precedent Agent (`precedent`) | architecture-overview.md:56 |  |
| ORC-026 | COMP | Agent: Live System Verifier (`live_system_verifier`) | architecture-overview.md:56 |  |
| ORC-027 | COMP | Agent: External Research Agent (`external_research`) | architecture-overview.md:56 |  |
| ORC-028 | RULE | No person is asked anything during the multi-agent layer | architecture-overview.md:56 |  |
| ORC-029 | COMP | Consolidation layer: combines the case and agents' answers into BRD and ERD; boxes drafter, critics, Policy Agent, Guardrails; outputs JSON, Markdown, PDF | architecture-overview.md:47,57 |  |
| ORC-030 | COMP | Policy Agent, inside the Critics + Guardrails stage: marks requirements that do not match a policy | architecture-overview.md:57 |  |
| ORC-031 | RULE | Consolidation Guardrails check stops the draft only for serious classes such as personal data or insider information | architecture-overview.md:57 | Ref §5.5 |
| ORC-032 | COMP | Consolidation box: requirement drafter | architecture-overview.md:47 | 2P K2 per §3.1 :217 |
| ORC-033 | COMP | Consolidation box: critics | architecture-overview.md:47 | 2P Critics + Guardrails stage |
| ORC-034 | COMP | Consolidation box: Guardrails check (stopping classes) | architecture-overview.md:47,57 | 2P Can raise a hold (7a–7d) |
| CFG-001 | COMP | Policy registry: org policies (commercial, security, compliance, data handling, product, delivery), versioned, owned by policy teams; read by context layer and Policy Agent | architecture-overview.md:58 |  |
| SEC-001 | SEC | Policy registry is read-only for every layer and agent | architecture-overview.md:58 |  |
| UI-004 | COMP | Human review: only after consolidation, once everything is done; request reaches the reviewer through a channel (Slack, email or others) | architecture-overview.md:59 | Talks to orchestrator |
| UI-005 | UI | Reviewer reads BRD, ERD, open questions and flags in the channel and gives feedback there | architecture-overview.md:59 |  |
| UI-006 | UI | Reviewer decision options: approve, reject with comments, or close the case | architecture-overview.md:59 |  |
| PUB-002 | COMP | Case archive: final record of every finished case (approved or closed) | architecture-overview.md:60 | Written on orchestrator's command |
| PUB-003 | OUT | Case archive contents: every round's outputs, reviews, revision plans, task results and records | architecture-overview.md:60 |  |
| PUB-004 | RULE | Case archive is written once, then read-only | architecture-overview.md:60 |  |
| PUB-005 | COMP | Publisher: publishes every version of BRD and ERD (each round's draft, approved, closed final) to the document repository | architecture-overview.md:61 | Started by orchestrator |
| CFG-002 | CONFIG | Publish destinations on approval, set in L6 | architecture-overview.md:61 | Publisher publishes approved version there too |
| SEC-002 | SEC | Publisher is the only component with write access to places people read | architecture-overview.md:61 |  |
| PUB-006 | COMP | Document repository: where people read BRD and ERD; keeps every version with its status | architecture-overview.md:62 |  |
| PUB-007 | STATE | Document version statuses: `draft`, `approved`, `closed_not_approved`, `superseded` | architecture-overview.md:62 |  |
| PUB-008 | RULE | Document repository never overwrites a version | architecture-overview.md:62 |  |
| SEC-003 | SEC | Document repository access follows the case classification | architecture-overview.md:62 |  |
| SEC-004 | SEC | Document repository is written by the Publisher only | architecture-overview.md:62 |  |
| ORC-035 | COMP | Store: L1 case context | architecture-overview.md:47 |  |
| ORC-036 | COMP | Store: past data (L2) | architecture-overview.md:47,83 |  |
| CFG-003 | COMP | Store: L6 procedural memory | architecture-overview.md:47 | Holds config, limits, templates |
| ORC-037 | COMP | Shared service: model gateway | architecture-overview.md:47 |  |
| ORC-038 | COMP | Shared service: tool gateway (MCP); enforces per-call limits | architecture-overview.md:37,47 |  |
| SEC-005 | COMP | Shared service: identity service | architecture-overview.md:47 | Issues access grants (step 4) |
| OBS-002 | COMP | Shared service: traces and metrics | architecture-overview.md:47 |  |
| ORC-039 | RULE | Orchestrator publishes to the document repository (via Publisher) and writes the case archive | architecture-overview.md:47 |  |

### Master — §3 Flow of one case (steps 1–17)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-040 | MSG | Step 1 `package.ingested` (Event, Ingestion → Orchestrator): orchestrator opens a run for the case | architecture-overview.md:72 | Fields in §4.2 rows |
| ORC-041 | MSG | Step 2 `context.run` (Command, Orchestrator → Context layer): context layer reads the package and gathers context | architecture-overview.md:73 |  |
| ORC-042 | MSG | Step 3 `context.completed` (Event, Context → Orchestrator): orchestrator records the dispatch and every task | architecture-overview.md:74 |  |
| ORC-043 | MSG | Step 4 `agent.run` (Command, Orchestrator → each agent): one per task that waits for nothing, all at once | architecture-overview.md:75 |  |
| ORC-044 | MSG | Step 5 `agent.completed` (Event, agent → Orchestrator): orchestrator records the result and sends any task that was waiting for it | architecture-overview.md:76 |  |
| ORC-045 | MSG | Step 6 `consolidation.run` (Command): sent when every task of every run of the case is closed: settled (answered, not found, needs human) or failed with a reason | architecture-overview.md:77 |  |
| ORC-046 | MSG | Step 7 `consolidation.completed` (Event): orchestrator records the BRD and ERD | architecture-overview.md:78 |  |
| ORC-047 | MSG | Steps 7a–7d `consolidation.held` … `consolidation.resume` (Event, commands; Consolidation ↔ Orchestrator ↔ owner): only when Guardrails check finds a stopping class | architecture-overview.md:79 | Includes `guardrail.review.request`/`guardrail.review.decided` (§4.1); ref §4.10 |
| UI-007 | UI | Guardrails hold: the owner of the stopping class (e.g. personal data, insider information) decides during consolidation | architecture-overview.md:79 | "A person decides now" |
| PUB-009 | MSG | Steps 7e–7f `publish.request` (draft) … `publish.completed` (Orchestrator → Publisher → Orchestrator): every round, before review, draft published as a new version | architecture-overview.md:80 | Ref §4.11 |
| UI-008 | UI | Review links to the published draft version | architecture-overview.md:80 |  |
| ORC-048 | MSG | Step 8 `review.request` (Command, Orchestrator → Human review): sent through the case's channels; reviewer reads everything there and gives feedback | architecture-overview.md:81 |  |
| ORC-049 | MSG | Step 9 `review.decided` (Event): `approved` → step 10; `rejected` with typed feedback → step 12; `closed` → step 14 | architecture-overview.md:82 |  |
| ORC-050 | MSG | Step 10 `context.update` (Command): only after `approved`; context layer marks approved results in L1 and writes them to past data (L2) | architecture-overview.md:83 |  |
| ORC-051 | MSG | Step 11 `context.updated` (Event): go to step 11a | architecture-overview.md:84 |  |
| PUB-010 | MSG | Steps 11a–11b `publish.request` (approved) … `publish.completed`: approved version published and becomes current; then step 16 | architecture-overview.md:85 |  |
| PUB-011 | STATE | On approved publish, earlier drafts are marked `superseded` | architecture-overview.md:85 |  |
| ORC-052 | MSG | Step 12 `revision.plan` (Command, Orchestrator → Human review): only after `rejected`; plan built by rule from each feedback point's type, posted to review channel | architecture-overview.md:86 |  |
| UI-009 | UI | Revision plan shows what will be re-run, what will be re-read, what is reused | architecture-overview.md:86 |  |
| ORC-053 | MSG | Step 13 commands: `agent.run` (re-runs), `context.revise` (scoped, only if needed), then `consolidation.run`; carried out as a new round ending in a new review (step 8) | architecture-overview.md:87 |  |
| ORC-054 | MSG | Step 14 `consolidation.finalize` (Command): only after `closed`; consolidates the case as it stands, with every open item marked | architecture-overview.md:88 |  |
| ORC-055 | MSG | Step 15 `consolidation.completed` (Event): final outputs of a closed case; go to 15a | architecture-overview.md:89 | consolidation spec adds `final: true` |
| PUB-012 | MSG | Steps 15a–15b `publish.request` (closed) … `publish.completed`: final version published, marked closed and not approved; then step 16 | architecture-overview.md:90 | Status `closed_not_approved` |
| PUB-013 | MSG | Step 16 `archive.write` (Command, Orchestrator → Case archive): after the approved (11b) or closed (15b) version is published | architecture-overview.md:91 |  |
| PUB-014 | MSG | Step 17 `archive.written` (Event, Case archive → Orchestrator) | architecture-overview.md:92 |  |
| ORC-056 | STATE | Case → `done` on `archive.written` after approval | architecture-overview.md:92 |  |
| ORC-057 | STATE | Case → `closed` on `archive.written` after closing | architecture-overview.md:92 |  |
| ORC-058 | LIMIT | Revision loop of at most three rounds | architecture-overview.md:66 | From sequence diagram; §4.7 value 3 |
| ORC-059 | RULE | Agent tasks run in parallel with limits and access grants; a waiting task is released by `depends_on` | architecture-overview.md:66 | From sequence diagram |

### Master — §3 Message conventions and flow rules

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-060 | RULE | Nothing an agent or the consolidation layer produces reaches case context or memory until a person approves it | architecture-overview.md:94 |  |
| ORC-061 | RULE | Until approval, results are kept only as task results under their `result_key` | architecture-overview.md:94 |  |
| ORC-062 | RULE | Review feedback (written by a person) is stored by the orchestrator and each point routed by its type | architecture-overview.md:94 | Ref §4.8 |
| ORC-063 | RULE | Only feedback that needs the case re-read reaches the Brain, and only for the topics it concerns | architecture-overview.md:94 |  |
| ORC-064 | RULE | No person is asked anything before consolidation | architecture-overview.md:96 |  |
| ORC-065 | RULE | `confirmation` need never becomes an agent task: context layer lists it as an open question, consolidation puts it in the draft, reviewer answers it in the review | architecture-overview.md:96 |  |
| UI-010 | UI | Reviewer answers open questions in the review | architecture-overview.md:96 |  |
| ORC-066 | RULE | Events say what happened and go to the orchestrator; commands say what to do and come from the orchestrator | architecture-overview.md:98 |  |
| ORC-067 | MSG | Message envelope fields: `schema`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at`, `body` | architecture-overview.md:98 | From ingestion spec envelope |
| OBS-003 | OBS | `trace_id` set at ingestion stays the same for the whole case, so one case shows as one trace | architecture-overview.md:98 |  |

### Master — §3.1 Reasoning inside model steps

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-068 | RULE | Every requirement must show why it exists; two levels of reasoning, both checked by code | architecture-overview.md:102 |  |
| CFG-004 | CONFIG | Reasoning mode per model step, set in its prompt template in L6: `structured`, `internal` or `off` | architecture-overview.md:104 |  |
| ORC-069 | RULE | Mode `structured`: reasoning checked, stored, feeds the rationale | architecture-overview.md:104 |  |
| ORC-070 | RULE | Mode `internal`: model thinks for accuracy only (not kept) | architecture-overview.md:104 |  |
| ORC-071 | RULE | Mode `off`: no reasoning | architecture-overview.md:104 |  |
| CFG-005 | CONFIG | Brain C5 uses `structured` reasoning | architecture-overview.md:104 |  |
| CFG-006 | CONFIG | Brain C4 uses `structured` reasoning only for items that raise a need | architecture-overview.md:104 |  |
| CFG-007 | CONFIG | Precedent match judge uses `structured` reasoning | architecture-overview.md:104 |  |
| CFG-008 | CONFIG | Live System Verifier statement check uses `structured` reasoning | architecture-overview.md:104 |  |
| CFG-009 | CONFIG | Policy judge uses `structured` reasoning | architecture-overview.md:104 |  |
| ORC-072 | RULE | In `structured` mode the step writes numbered thoughts, each naming the inputs it uses; each answer item names the thoughts it rests on | architecture-overview.md:104 |  |
| ORC-073 | CHECK | Structured reasoning: references in thoughts exist | architecture-overview.md:104 | Code check (M4 in multi-agent spec) |
| ORC-074 | CHECK | Structured reasoning: quoted words are real (occur in inputs) | architecture-overview.md:104 | Code check |
| ORC-075 | CHECK | Structured reasoning: the reasoning's conclusion agrees with the answer | architecture-overview.md:104 | Code check |
| ORC-076 | RULE | Reasoning is stored with the step and linked from the result | architecture-overview.md:104 |  |
| ORC-077 | RULE | Reasoning is never evidence: nothing later treats a thought as a fact | architecture-overview.md:104 | Refs multi-agent §4.3, context C4/C5 |

### Master — §3.1 Requirement rationale

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-078 | OUT | Requirement rationale: for every BRD/ERD requirement, consolidation builds a numbered chain of steps from sources to the requirement | architecture-overview.md:106 |  |
| UI-011 | UI | Reviewer sees each requirement's rationale next to it in the review pack | architecture-overview.md:106 |  |
| ORC-079 | RULE | On approval the rationale is stored with the requirement in past data, so a later Precedent Agent can return what was decided and why | architecture-overview.md:106 |  |
| ORC-080 | RULE | Rationale step type `evidence` (something a person said/wrote in the case) must cite `part_id` and a quote from the part | architecture-overview.md:110 |  |
| ORC-081 | RULE | Rationale step type `finding` (an agent's result) must cite `task_id`, the result's `source_id` and its quote | architecture-overview.md:111 |  |
| ORC-082 | RULE | Rationale step type `policy` must cite `policy_id`, `version` and a quote from the policy | architecture-overview.md:112 |  |
| ORC-083 | RULE | Rationale step type `decision` (reviewer's answer or edit) must cite `feedback_id` and the comment | architecture-overview.md:113 | Example uses key `quote` for the comment (:179) |
| ORC-084 | RULE | Rationale step type `inference` (consolidation's reasoning joining earlier steps) cites `from` (earlier steps); no source of its own | architecture-overview.md:114 |  |
| ORC-085 | RULE | Rationale checks run in code before the review pack is written | architecture-overview.md:116 | K3 |
| ORC-086 | CHECK | Every non-`inference` step cites a source and its quote occurs word for word in it | architecture-overview.md:120 | Fail: step removed; requirement rebuilt once, then marked unverified. Check name `sources_verbatim` |
| ORC-087 | CHECK | Every `inference` names at least one earlier step in `from` | architecture-overview.md:121 | Fail: rebuilt once, then unverified. `inference_cites_earlier_steps` |
| ORC-088 | CHECK | An `inference` brings in no new facts (no ticket ID, number, system or product name not in the steps it names) | architecture-overview.md:122 | Fail: rebuilt once, then unverified. `no_new_facts_in_inference` |
| ORC-089 | CHECK | The requirement's own values (IDs, numbers, named systems) all appear in its steps | architecture-overview.md:123 | Fail: rebuilt once, then unverified. `statement_values_in_steps` |
| ORC-090 | CHECK | Chain rests on at least one `evidence` or `decision` step; a hidden or metadata part can't be the only evidence | architecture-overview.md:124 | Fail: marked unverified (no rebuild). `rests_on_evidence_or_decision`; see CONFLICT ORC-152 |
| ORC-091 | CHECK | A step citing a failed task makes the requirement unverified, with the reason | architecture-overview.md:125 |  |
| ORC-092 | OUT | Requirement JSON fields: `req_id`, `version`, `statement`, `rationale[]`, `unverified`, `checks` | architecture-overview.md:129-212 | FR-04 example |
| ORC-093 | OUT | Rationale step JSON fields: `n`, `type`, `text`, and either `source` {`part_id`/`task_id`+`source_id`/`policy_id`+`version`/`feedback_id`, `quote`} or `from` [step numbers] | architecture-overview.md:134-202 |  |
| ORC-094 | OUT | Requirement `checks` object: `sources_verbatim`, `inference_cites_earlier_steps`, `no_new_facts_in_inference`, `rests_on_evidence_or_decision`, `statement_values_in_steps` (booleans) | architecture-overview.md:205-211 | consolidation K3 adds `no_made_up_values`, `failed_task_marks_unverified` |
| ORC-095 | RULE | Requirement carries `unverified` boolean flag | architecture-overview.md:204 |  |
| ORC-096 | RULE | Feedback can point at one rationale step: `about: { req_id, rationale_step }` | architecture-overview.md:215 |  |
| ORC-097 | RULE | For `missing_or_wrong` feedback on a rationale step, the scope is the topics behind the cited steps | architecture-overview.md:215 |  |
| ORC-098 | RULE | Consolidation builds the rationale in K2 (drafter) and checks it in K3, with format and checks fixed in this master doc | architecture-overview.md:217 |  |

### Master — §4.1 Orchestrator input and output

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-099 | MSG | Orchestrator input events: `package.ingested`, `context.completed`, `agent.completed`, `consolidation.completed`, `consolidation.held`, `guardrail.review.decided`, `review.decided`, `context.updated`, `archive.written`, `publish.completed`, `*.failed` | architecture-overview.md:225 |  |
| ORC-100 | MSG | Event `consolidation.held` (Guardrails stopping class found) | architecture-overview.md:225 | Ref §4.10 |
| ORC-101 | MSG | Event `guardrail.review.decided` (class owner's decision on a hold) | architecture-overview.md:225 |  |
| ORC-102 | MSG | Events `*.failed` (e.g. `context.failed`, `consolidation.failed`) | architecture-overview.md:225 |  |
| ORC-103 | MSG | Orchestrator output commands: `context.run`, `agent.run`, `consolidation.run`, `consolidation.resume`, `guardrail.review.request`, `consolidation.finalize`, `review.request`, `revision.plan`, `context.update`, `context.revise`, `publish.request`, `archive.write` | architecture-overview.md:226 |  |
| ORC-104 | MSG | Command `guardrail.review.request` (to the stopping-class owner) | architecture-overview.md:226 |  |
| ORC-105 | MSG | Command `consolidation.resume` (after hold decisions) | architecture-overview.md:226 |  |
| ORC-106 | MSG | Command `context.revise` (scoped context re-read) | architecture-overview.md:226 |  |
| ORC-107 | COMP | Orchestrator memory: one run record per case run; holds IDs and statuses only, never content | architecture-overview.md:227 | Ref §4.3 |
| ORC-108 | RULE | Orchestrator acts only on IDs, statuses and `depends_on`; never reads parts, quotes or verdicts; never changes a task's content | architecture-overview.md:228 |  |

### Master — §4.2 Messages step by step (steps 1–11)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-109 | RULE | Every message is wrapped in the same envelope, with its own `schema`, `message_id` and `produced_by` | architecture-overview.md:232 |  |
| ORC-110 | MSG | `package.ingested` envelope: `schema` `reqagent.ingest.package_ingested/1.0`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by` (e.g. `upload_s3@1.0.0`), `produced_at`, `body` | architecture-overview.md:238-255 |  |
| ORC-111 | MSG | `package.ingested` body: `event`, `case_id`, `package_id`, `status` (e.g. `partial`), `manifest_key` (S3 path of manifest.json), `occurred_at` | architecture-overview.md:247-254 |  |
| ORC-112 | RULE | `package.ingested` is the same event the ingestion spec defines; only its receiver changed | architecture-overview.md:236 |  |
| ORC-113 | STATE | On `package.ingested`, orchestrator opens a run for the package (`run-<case>-NN`) and adds it to the case record | architecture-overview.md:259 | Ref §4.3 |
| ORC-114 | RULE | A new run starts at once even if another run of the same case is active; runs wait for each other only at §4.6 points | architecture-overview.md:260 |  |
| ORC-115 | MSG | `context.run` body: `command`, `run_id`, `case_id`, `event` (the `package.ingested` body), `deadline` | architecture-overview.md:266-281 |  |
| ORC-116 | RULE | `package.ingested` is passed unchanged inside `context.run`, so the context layer receives exactly what ingestion produced | architecture-overview.md:264 |  |
| ORC-117 | LIMIT | `context.run` deadline | architecture-overview.md:279 | Value not stated; example = occurred_at + 60 min |
| ORC-118 | MSG | `context.completed` body: `event`, `run_id`, `case_id`, `dispatch`, `agent_tasks[]` | architecture-overview.md:287-306 |  |
| ORC-119 | MSG | `dispatch` fields: `dispatch_id`, `first_run`, `tasks[]`, `open_question_ids[]`, `summary` {`tasks`, `topics`, `ready`, `waiting`, `open_questions`} | architecture-overview.md:292-303 | See CONFLICT ORC-151 |
| ORC-120 | MSG | Dispatch task line fields: `task_id`, `topic_id`, `need_id`, `agent`, `depends_on[]`, `status` (full line also has `triggered_by`, `inputs`, `why`) | architecture-overview.md:296-299,308 |  |
| ORC-121 | RULE | `context.completed` carries every `agent_task`, including the ones that must wait | architecture-overview.md:285 |  |
| ORC-122 | STATE | Task initial status from context layer: `ready` or `waiting` | architecture-overview.md:285 |  |
| ORC-123 | RULE | Context layer decides what must be done; orchestrator decides when to send it | architecture-overview.md:285 |  |
| ORC-124 | RULE | Dispatch and `agent_task` formats are those of the context layer spec §3 (C6) and §6.2 | architecture-overview.md:285 |  |
| ORC-125 | RULE | An open question (needs a person's decision) is not a task; orchestrator gets only its ID; question stays in L1 and reaches the reviewer at step 8 via the review pack | architecture-overview.md:308 |  |
| ORC-126 | MSG | `agent.run` body: `command`, `run_id`, `case_id`, `task_id`, `agent`, `attempt`, `deadline`, `limits` {`llm_calls`, `loops`, `tool_calls` {tool: n}}, `access_grant`, `agent_task` | architecture-overview.md:316-326 | multi-agent spec adds `resume_from`, `rerun_of`, `feedback_ids`, `feedback_key` |
| ORC-127 | RULE | One `agent.run` per `ready` task, all sent at once; task body goes inside unchanged | architecture-overview.md:312 |  |
| ORC-128 | LIMIT | Live System Verifier task limits: `llm_calls` 3, `loops` 1, `live_system.read` 3, `case.search` 3 | architecture-overview.md:323 | Matches §4.7 / agent definition |
| ORC-129 | LIMIT | Per-task `deadline` on each `agent.run` (example LSV 5 min after send) | architecture-overview.md:322,329 | §4.7: 5/5/15 min |
| ORC-130 | RULE | `limits` in `agent.run` = the most the agent may do for this task | architecture-overview.md:329 | Ref §4.7 |
| SEC-006 | SEC | Before sending `agent.run`, orchestrator asks identity service for an `access_grant` scoped to agent, case and task, expiring at the deadline | architecture-overview.md:329 | Multi-agent §2.10–2.11 |
| ORC-131 | RULE | A `waiting` task is held until its dependency settles | architecture-overview.md:329 | DLP-517 task held |
| ORC-132 | RULE | Every command carries an `attempt` counter (1 on first send) | architecture-overview.md:321,366 | 2P §4.4 also requires attempt + deadline |
| ORC-133 | MSG | `agent.completed` body: `event`, `run_id`, `case_id`, `task_id`, `agent`, `status`, `reply_schema`, `result_key`, `usage` {`llm_calls`, `loops`, `tool_calls`}, `finished_at` | architecture-overview.md:337-347 | multi-agent spec adds `failure` |
| ORC-134 | RULE | Layout of `result` belongs to multi-agent spec and follows the task's `reply_schema`; orchestrator reads only `status` | architecture-overview.md:333 |  |
| ORC-135 | MSG | `reply_schema` names the result schema per task type (e.g. `reqagent.agent.term_meaning/1.0` for External Research) | architecture-overview.md:343 | 2P |
| PUB-015 | OUT | Task result document stored at `result_key` = `case/<case>/results/<task_id>.json` | architecture-overview.md:344 | 2P |
| CFG-010 | CONFIG | External Research tools: `case.search`, `public_sources.search`, `public_sources.fetch` (reported per tool in `usage`) | architecture-overview.md:345 | 2P |
| ORC-136 | STATE | `answered` → task settled; release every task whose `depends_on` is now all settled | architecture-overview.md:352 |  |
| ORC-137 | STATE | `not_found` → settled, same as answered; "not found" is an answer, not a failure (result records where it looked) | architecture-overview.md:353 |  |
| ORC-138 | STATE | `needs_human` → settled; task ID added to case's open questions; question stays in result document and reaches reviewer via review pack | architecture-overview.md:354 |  |
| ORC-139 | STATE | `failed` (error, timeout, invalid reply) → record failure with reason and checkpoint; retry from checkpoint up to L6 limit; if still failing, task stays `failed`, never settled | architecture-overview.md:355 | Ref §4.5 |
| CFG-011 | CONFIG | Task retry limit (attempts) set in L6 | architecture-overview.md:355 | §4.7 proposes 3 |
| ORC-140 | MSG | Released `agent.run` carries `released_by` (the task whose settlement released it) and its own new `access_grant` and `deadline` | architecture-overview.md:357-372 |  |
| ORC-141 | RULE | Orchestrator never adds a dependency's answer to the waiting task; agent reads it by `result_key` through its own tools | architecture-overview.md:375 | Keeps orchestrator out of content |
| ORC-142 | MSG | `consolidation.run` body: `command`, `run_id`, `case_id`, `run_ids[]`, `dispatch_ids[]`, `tasks[]` {`task_id`, `status`, `result_key`}, `failed_tasks[]`, `open_questions[]`, `round`, `feedback_key`, `outputs` [`brd`, `erd`] | architecture-overview.md:383-399 |  |
| ORC-143 | RULE | `consolidation.run` sent only when every task of every run is closed: settled, or failed with retries used up | architecture-overview.md:379 |  |
| ORC-144 | RULE | `consolidation.run` lists results by key and failures with reasons; consolidation reads content itself | architecture-overview.md:379 |  |
| ORC-145 | RULE | A failed task is listed in `failed_tasks` with its reason, and every requirement relying on it is marked unverified with that reason | architecture-overview.md:402 | Ref §4.5 |
| ORC-146 | MSG | `consolidation.completed` body: `event`, `run_id`, `case_id`, `outputs[]` {`kind`, `key`, `renditions` {`md`, `pdf`}}, `open_items`, `provenance_key`, `review_pack_key`, `usage` {`llm_calls`, `consolidation`, `policy_agent` {`llm_calls`, `tool_calls`}, `guardrails_calls`}, `finished_at` | architecture-overview.md:408-422 | consolidation spec adds `round`, usage `detail` |
| PUB-016 | OUT | BRD and ERD: each a canonical JSON document with Markdown and PDF renditions for people | architecture-overview.md:412-415,425 |  |
| PUB-017 | OUT | Output keys versioned per round: `case/<case>/outputs/{brd,erd,provenance,review_pack}_vN.{json,md,pdf}` | architecture-overview.md:412-419 | 2P |
| ORC-147 | RULE | Every requirement in the outputs explains why, with cited evidence | architecture-overview.md:425 | Consolidation K9 |
| ORC-148 | RULE | Any later step that names an output by its `key` covers its renditions too | architecture-overview.md:425 |  |
| PUB-018 | OUT | Provenance index (`provenance_key`): IDs only; per requirement the topics, tasks and parts it rests on | architecture-overview.md:418,425 |  |
| ORC-149 | RULE | Orchestrator uses the provenance index to target feedback without reading content | architecture-overview.md:425 | Ref §4.8 |
| PUB-019 | OUT | Review pack (`review_pack_key`): each requirement's rationale, open questions, policy marks with reasons, unverified requirements; written by consolidation | architecture-overview.md:419,425 |  |
| ORC-150 | RULE | Orchestrator passes `review_pack_key` on without opening it | architecture-overview.md:425 |  |
| ORC-151 | RULE | `usage` includes the Policy Agent's; orchestrator subtracts it from the case budget | architecture-overview.md:425 |  |
| ORC-152 | MSG | `review.request` body: `command`, `run_id`, `case_id`, `review_id`, `round`, `reviewer_role`, `channels[]` {`type`, `target`}, `outputs[]` {`kind`, `key`}, `review_pack_key`, `published[]` {`kind`, `version`, `status`, `url`}, `open_question_ids`, `policy_flags[]` {`req_id`, `policy_id`}, `failed_tasks`, `changes_since_last_round`, `rounds_left`, `feedback_types`, `choices` | architecture-overview.md:433-459 |  |
| ORC-153 | RULE | `review.request` sent only after consolidation has finished (every agent and the Critics + Guardrails stage) | architecture-overview.md:429 |  |
| CFG-012 | CONFIG | Review channels per case set in L6 (e.g. slack channel, email to `role:<role>`) | architecture-overview.md:429,439-442 |  |
| UI-012 | UI | Reviewer reads BRD, ERD and review pack (rationale, open questions, policy marks with reasons, unverified requirements) in the channel and gives feedback there | architecture-overview.md:429 |  |
| ORC-154 | RULE | `review.request` command carries only IDs and keys | architecture-overview.md:429 |  |
| SEC-007 | SEC | The reviewer must hold the named role (`reviewer_role`, e.g. `requirement_owner`) | architecture-overview.md:429,438 |  |
| ORC-155 | RULE | First decision from any channel counts; the other channels are then told the request is closed | architecture-overview.md:429 |  |
| UI-013 | UI | Other channels show that the review request is closed after first decision | architecture-overview.md:429 |  |
| UI-014 | UI | Review shows links to published draft versions (`docrepo://<case>/<kind>/vN`) | architecture-overview.md:448-451 |  |
| UI-015 | UI | Review shows policy flags ("does not match policy"), failed tasks, changes since last round and `rounds_left` | architecture-overview.md:453-456 |  |
| CFG-013 | CONFIG | Feedback types: `answer`, `edit`, `remove`, `accept_flag`, `recheck`, `missing_or_wrong`, `add` | architecture-overview.md:457 |  |
| UI-016 | UI | Review choices offered: `approved`, `rejected`, `closed` | architecture-overview.md:458 |  |
| ORC-156 | MSG | `review.decided` body: `event`, `run_id`, `case_id`, `review_id`, `round`, `decision`, `decided_by`, `role`, `channel`, `feedback[]` {`feedback_id`, `type`, `about` {`question_id` or `req_id`}, `comment`}, `feedback_key`, `decided_at` | architecture-overview.md:468-487 |  |
| SEC-008 | SEC | Review decision records `decided_by` (person ID), `role` and `channel` | architecture-overview.md:474-476 | 2P Role must be the named reviewer role (:429) |
| UI-017 | UI | Each feedback point has a type chosen by the reviewer from `feedback_types` and is attached to a requirement, an open question or a policy flag | architecture-overview.md:464 |  |
| ORC-157 | RULE | Orchestrator routes feedback on its type; never reads the comment | architecture-overview.md:464 | Ref §4.8 |
| PUB-020 | OUT | Review feedback stored at `feedback_key` (`case/<case>/reviews/<review_id>.json`) | architecture-overview.md:485 |  |
| ORC-158 | STATE | `approved` → send `context.update` (10), publish approved version (11a–11b), archive (16) | architecture-overview.md:492 |  |
| ORC-159 | RULE | Comments given with an approval are recorded with the approval | architecture-overview.md:492 |  |
| ORC-160 | STATE | `rejected` → build and post revision plan (12), then carry it out | architecture-overview.md:493 | Ref §4.8 |
| ORC-161 | CHECK | `rejected` requires at least one typed feedback point | architecture-overview.md:493 |  |
| ORC-162 | RULE | `rejected` is not offered once `rounds_left` is 0 | architecture-overview.md:493 |  |
| ORC-163 | STATE | `closed` → send `consolidation.finalize` (14), publish final version (15a–15b), archive (16) | architecture-overview.md:494 |  |
| ORC-164 | CHECK | `closed` requires a reason | architecture-overview.md:494 | No reason field shown in `review.decided` example |
| ORC-165 | RULE | A closed case writes nothing to past data | architecture-overview.md:494 | Ref §4.9 |
| ORC-166 | MSG | `context.update` body: `command`, `run_id`, `case_id`, `review_id`, `approved_outputs[]` {`kind`, `key`}, `task_results[]` (result keys), `feedback_keys[]` | architecture-overview.md:502-522 |  |
| ORC-167 | RULE | `context.update` sent only after `approved`; it names what was approved; the context layer reads the content itself | architecture-overview.md:498 |  |
| OPN-001 | OPEN | How the context layer writes approved results into L1 and L2 (the update spec) comes later | architecture-overview.md:498 |  |
| ORC-168 | MSG | `context.updated` body: `event`, `run_id`, `case_id`, `review_id`, `updated` [`case_context`, `past_data`], `finished_at` | architecture-overview.md:527-535 |  |
| ORC-169 | RULE | After `context.updated`, orchestrator publishes the approved version (11a–11b) and archives the case (16) | architecture-overview.md:538 |  |
| ORC-170 | RULE | Revision rounds get their own `run_id` (e.g. `run-<case>-03` for round 3) | architecture-overview.md:503 |  |
| ORC-171 | RULE | Approved results in past data are available to the next case for the same customer | architecture-overview.md:538 | 2P |
| ORC-172 | MSG | ID formats: `run-<case>-NN`, `dsp-<case>-NN`, `task-<case>-<agentkind>-NNNN`, `rev-<case>-rN`, `fb-rN-NN`, `grt-<hex>`, `msg-<hex>`, `tr-<hex>` | architecture-overview.md:242-485 | 2P From examples |

### Master — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-173 | CONFLICT | Run record cardinality: "one run record per case" vs "one run record per case run" plus a separate case record | architecture-overview.md:39,54 vs architecture-overview.md:227,546-547 | Intra-file; §4.3 is the detailed version |
| ORC-174 | CONFLICT | Open questions in dispatch: master says orchestrator gets IDs only (`open_question_ids`), question stays in L1; context spec dispatch returned in `context.completed` carries full `open_questions` objects (`question_id`, `topic_id`, `topic_label`, `triggered_by` with quote, `why`) | architecture-overview.md:301,308 vs context-layer-spec.md:912-916 | Also `consolidation.run` uses `open_questions` (IDs) at architecture-overview.md:395 |
| ORC-175 | CONFLICT | Rationale check failure handling: master says `rests_on_evidence_or_decision` failure is marked unverified without rebuild, and a non-verbatim step is removed before rebuild; K3 says every failing requirement goes back to K2 once, then keeps only passing steps and is marked unverified | architecture-overview.md:120,124 vs consolidation-layer-spec.md:745 |  |

### Master — 4.3 Run record and case record

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-176 | COMP | Run record: orchestrator memory and checkpoint, one per run | architecture-overview.md:544-546 | A run = one pass of work for a case; covers from `package.ingested` (or `revision.plan`) until all its tasks closed |
| ORC-177 | RULE | Run record and case record are the orchestrator's only memory; updated on every event; state of any case readable from them; work resumes from them after a crash | architecture-overview.md:544 | Crash recovery from records |
| ORC-178 | RULE | One run per package and one run per revision round, whether or not the round starts the Brain | architecture-overview.md:546 | Revision runs get own `run_id` (e.g. `run-<case>-02`, line 779) |
| ORC-179 | COMP | Case record: one per case; lists the case's runs and rounds | architecture-overview.md:547 | Covers once-per-round steps: consolidation, review, finally context update |
| ORC-180 | MSG | Run record field `run_id` | architecture-overview.md:553 | Format `run-<case_id>-<nn>` |
| ORC-181 | MSG | Run record field `case_id` | architecture-overview.md:554 |  |
| ORC-182 | MSG | Run record field `trace_id` | architecture-overview.md:555 | Case trace id |
| ORC-183 | MSG | Run record field `package_id` | architecture-overview.md:556 | Package that opened the run |
| ORC-184 | MSG | Run record field `state` | architecture-overview.md:557 | One of the run states (context_running, agents_running, tasks_closed, failed) |
| ORC-185 | MSG | Run record field `steps[]`: `step`, `status`, `started_at`, `finished_at` | architecture-overview.md:558-561 | Step names seen: `context`, `agents`; step status values seen: `done`, `running` |
| ORC-186 | MSG | Run record field `dispatch_id` | architecture-overview.md:562 | From context layer C6 dispatch |
| ORC-187 | MSG | Run record field `tasks[]`: `task_id`, `agent`, `depends_on`, `status`, `attempts` | architecture-overview.md:563-568 | Per-task tracking; status uses task states |
| ORC-188 | MSG | Run record field `failures[]` | architecture-overview.md:569 | Failure records for tasks and context step (§4.5) |
| ORC-189 | MSG | Run record field `updated_at` | architecture-overview.md:570 | Timestamp of last event applied |
| ORC-190 | MSG | Case record field `case_id` | architecture-overview.md:578 |  |
| ORC-191 | MSG | Case record field `state` | architecture-overview.md:579 | One of the case states |
| ORC-192 | MSG | Case record field `runs[]`: `run_id`, `package_id`, `state` | architecture-overview.md:580 | Lists every run of the case |
| ORC-193 | MSG | Case record field `organise_lock` | architecture-overview.md:581 | null when free; shows context layer C5/C6 lock (§4.6) |
| ORC-194 | MSG | Case record field `consolidation`: `version`, `status` | architecture-overview.md:582 | Initial `version` 0, `status` `not_started` |
| ORC-195 | MSG | Case record field `round` | architecture-overview.md:583 | Starts at 1; +1 on rejection |
| ORC-196 | MSG | Case record field `review` | architecture-overview.md:584 | null until a review request exists |
| ORC-197 | MSG | Case record field `updated_at` | architecture-overview.md:585 |  |
| ORC-198 | STATE | Run state `context_running` | architecture-overview.md:593 | Entered on `package.ingested`; left on `context.completed` or `context.failed` |
| ORC-199 | STATE | Run transition: (none) → `context_running` on `package.ingested` | architecture-overview.md:593 |  |
| ORC-200 | STATE | Run transition: `context_running` → `agents_running` on `context.completed` with at least one task | architecture-overview.md:594 |  |
| ORC-201 | STATE | Run transition: `context_running` → `tasks_closed` on `context.completed` with no tasks | architecture-overview.md:595 |  |
| ORC-202 | STATE | Run transition: `context_running` → `failed` on `context.failed` after its retries, with reason and checkpoint | architecture-overview.md:596 | §4.5 |
| ORC-203 | STATE | Run state `agents_running` | architecture-overview.md:594 | Left when every task of the run is closed |
| ORC-204 | STATE | Run transition: `agents_running` → `tasks_closed` when every task of the run is closed | architecture-overview.md:594-595 |  |
| ORC-205 | STATE | Run state `tasks_closed` (terminal for the run) | architecture-overview.md:595 | Left on nothing; the case record takes over |
| ORC-206 | STATE | Run state `failed` | architecture-overview.md:596 | Entered on `context.failed` after retries, with reason and checkpoint |
| ORC-207 | STATE | Run transition: `failed` → resumed from checkpoint by a person | architecture-overview.md:596 | Person-initiated resume |
| ORC-208 | STATE | Case state `collecting` | architecture-overview.md:602 | Entered when first run opens; left when every run `tasks_closed` and none `failed` |
| ORC-209 | STATE | Case transition: (none) → `collecting` when the first run opens | architecture-overview.md:602 |  |
| ORC-210 | STATE | Case transition: `collecting` → `consolidating` when every run is `tasks_closed` and none is `failed` | architecture-overview.md:602-603 |  |
| ORC-211 | STATE | Case state `consolidating` | architecture-overview.md:603 | Entered when every run `tasks_closed`, or every action of a revision plan done; left on `consolidation.completed` or `consolidation.failed` |
| ORC-212 | STATE | Case transition: `revising` → `consolidating` when every action of the revision plan is done | architecture-overview.md:603-607 | Re-runs settled, scoped context runs' tasks closed |
| ORC-213 | STATE | Case transition: `consolidating` → `held` on `consolidation.held` | architecture-overview.md:604 | Guardrails hold (§4.10) |
| ORC-214 | STATE | Case state `held` | architecture-overview.md:604 | Left on `consolidation.resume`, once every finding is decided |
| ORC-215 | STATE | Case transition: `held` → `consolidating` on `consolidation.resume` once every finding decided | architecture-overview.md:604 | Target state implied (consolidation continues) |
| ORC-216 | STATE | Case transition: `consolidating` → `publishing_draft` on `consolidation.completed` | architecture-overview.md:603-605 |  |
| ORC-217 | STATE | Case transition: `consolidating` → `failed` on `consolidation.failed` after retries, with reason and checkpoint | architecture-overview.md:603-614 |  |
| ORC-218 | STATE | Case state `publishing_draft` | architecture-overview.md:605 | Left on `publish.completed`, then `review.request` is sent |
| ORC-219 | STATE | Case transition: `publishing_draft` → `awaiting_review` on `publish.completed` for the draft; `review.request` sent | architecture-overview.md:605-606 |  |
| ORC-220 | STATE | Case state `awaiting_review` | architecture-overview.md:606 | Left on `review.decided` or a new package |
| ORC-221 | STATE | Case transition: `awaiting_review` → `collecting` on a new package; open review request closed as `superseded` | architecture-overview.md:606 | §4.6 line 696 |
| ORC-222 | STATE | Case transition: `awaiting_review` → `revising` on `review.decided` with `rejected`; `revision.plan` posted; `round` + 1 | architecture-overview.md:607 |  |
| ORC-223 | STATE | Case state `revising` | architecture-overview.md:607 | Left when every plan action done |
| ORC-224 | STATE | Case transition: `awaiting_review` → `closing` on `review.decided` with `closed` | architecture-overview.md:608 |  |
| ORC-225 | STATE | Case state `closing` | architecture-overview.md:608 | Left on final `consolidation.completed` |
| ORC-226 | STATE | Case transition: `closing` → `publishing_final` on the final `consolidation.completed` of a closed case | architecture-overview.md:608-610 |  |
| ORC-227 | STATE | Case transition: `awaiting_review` → `updating_context` on `review.decided` with `approved` | architecture-overview.md:609 |  |
| ORC-228 | STATE | Case state `updating_context` | architecture-overview.md:609 | Left on `context.updated` |
| ORC-229 | STATE | Case transition: `updating_context` → `publishing_final` on `context.updated` | architecture-overview.md:609-610 |  |
| ORC-230 | STATE | Case transition: `updating_context` → `failed` on a failed context update after retries, with reason and checkpoint | architecture-overview.md:614 |  |
| ORC-231 | STATE | Case state `publishing_final` | architecture-overview.md:610 | Left on `publish.completed` |
| ORC-232 | STATE | Case transition: `publishing_final` → `archiving` on `publish.completed` for the approved or closed version | architecture-overview.md:610-611 |  |
| ORC-233 | STATE | Case state `archiving` | architecture-overview.md:611 | Left on `archive.written` |
| ORC-234 | STATE | Case transition: `archiving` → `done` on `archive.written` after approval | architecture-overview.md:612 |  |
| ORC-235 | STATE | Case transition: `archiving` → `closed` on `archive.written` after closing | architecture-overview.md:613 |  |
| ORC-236 | STATE | Case state `done` | architecture-overview.md:612 | Left on a new package for the case |
| ORC-237 | STATE | Case transition: `done` → `collecting` on a new package, as a new version | architecture-overview.md:612 | New BRD/ERD version (line 696) |
| ORC-238 | STATE | Case state `closed` | architecture-overview.md:613 | Left when a person reopens it |
| ORC-239 | STATE | Case transition: `closed` → reopened by a person, as a new version | architecture-overview.md:613 | Target state not stated (presumably `collecting`) |
| ORC-240 | STATE | Case state `failed` | architecture-overview.md:614 | Entered on `consolidation.failed` or failed context update after retries, with reason and checkpoint |
| ORC-241 | STATE | Case transition: `failed` → resumed from checkpoint by a person | architecture-overview.md:614 |  |
| ORC-242 | STATE | Task state `ready` (built by context layer) | architecture-overview.md:616 | Can be sent now |
| ORC-243 | STATE | Task state `waiting` (built by context layer) | architecture-overview.md:616 | Held until `depends_on` settled |
| ORC-244 | STATE | Task state `sent` | architecture-overview.md:616 |  |
| ORC-245 | STATE | Task state `answered` (settled) | architecture-overview.md:616 |  |
| ORC-246 | STATE | Task state `not_found` (settled) | architecture-overview.md:616 | An answer, not a failure (line 635) |
| ORC-247 | STATE | Task state `needs_human` (settled) | architecture-overview.md:616 | Adds task ID to open questions for the reviewer |
| ORC-248 | STATE | Task state `failed` (with reason and checkpoint) | architecture-overview.md:616 |  |
| ORC-249 | STATE | Task transition: `ready` → `sent` | architecture-overview.md:616 |  |
| ORC-250 | STATE | Task transition: `waiting` → `sent` when every `depends_on` task is settled | architecture-overview.md:616-622 |  |
| ORC-251 | STATE | Task transition: `sent` → `answered` / `not_found` / `needs_human` | architecture-overview.md:616 | All settled |
| ORC-252 | STATE | Task transition: `sent` → `failed` with reason and checkpoint | architecture-overview.md:616 | Incl. deadline missed (line 624) |
| ORC-253 | RULE | Task is **settled** when `answered`, `not_found` or `needs_human` | architecture-overview.md:616 | Used for `depends_on` release |
| ORC-254 | RULE | Task is **closed** when settled, or `failed` with retries used up | architecture-overview.md:616 | Used for run → `tasks_closed` |
| ORC-255 | UI | `needs_human` task ID is added to the open questions shown to the reviewer | architecture-overview.md:616 |  |
| ORC-256 | STATE | Run record step status values `running` → `done` (per step `context`, `agents`) | architecture-overview.md:559-560 | 2P step-level status in `steps[]` |

### Master — 4.4 Rules

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-257 | RULE | A task is sent only when every task in its `depends_on` is settled | architecture-overview.md:622 | Keeps order context layer asked for |
| ORC-258 | FAIL | `dependency_failed`: if a `depends_on` task failed, the task is not sent and is marked `failed` | architecture-overview.md:622 | Raised by orchestrator |
| ORC-259 | CHECK | `depends_on` naming a missing task, or forming a loop, is refused at step 3, and the run is `failed` | architecture-overview.md:623 | Orchestrator re-checks at the boundary (context layer also checks) |
| ORC-260 | RULE | Every command carries `attempt` and a `deadline` | architecture-overview.md:624 |  |
| ORC-261 | RULE | No answer by the deadline counts as `failed` and is retried up to the limit in L6 | architecture-overview.md:624 | No task can hang the case |
| ORC-262 | CONFIG | Retry/deadline values set with the agent specs, in L6 | architecture-overview.md:624 |  |
| ORC-263 | RULE | People are asked only after consolidation, in the review; nobody is asked during the context or multi-agent layers | architecture-overview.md:625 |  |
| ORC-264 | RULE | Exception: Guardrails hold (§4.10) where the owner of a stopping class decides during consolidation | architecture-overview.md:625 |  |
| ORC-265 | RULE | `context.update` is sent only after `review.decided` with `approved` | architecture-overview.md:626 | Unapproved AI output never becomes context/memory |
| SEC-009 | SEC | The `approved` decision must come from a person holding the reviewer role | architecture-overview.md:626 | Role named `requirement_owner` elsewhere (line 942) |
| ORC-266 | CHECK | `rejected` needs at least one feedback point, each with a type | architecture-overview.md:627 |  |
| ORC-267 | RULE | The next round must account for every feedback point | architecture-overview.md:627 | No comment is lost |
| ORC-268 | RULE | Orchestrator routes feedback by its type and the requirement's provenance, never by reading the comment | architecture-overview.md:628 | Rule-based and testable |
| UI-018 | UI | Revision plan is posted to the review channel before it runs | architecture-overview.md:628 | Reviewer sees what feedback triggers |
| ORC-269 | RULE | Brain is started only for `missing_or_wrong` and `add` feedback, only for the topics concerned | architecture-overview.md:629 |  |
| ORC-270 | RULE | Only an approved case writes to past data | architecture-overview.md:630 |  |
| ORC-271 | RULE | Every finished case, approved or closed, is archived | architecture-overview.md:630 |  |
| ORC-272 | RULE | A review decision is accepted from any channel set for the case, once; the first decision counts | architecture-overview.md:631 | Prevents double application |
| ORC-273 | RULE | Messages processed once: a repeated `message_id` is ignored | architecture-overview.md:632 | Idempotent handling |
| ORC-274 | RULE | Runs of one case run in parallel; they wait for each other only at the organise step and at consolidation | architecture-overview.md:633 | §4.6 |
| ORC-275 | RULE | A failed task or step is always recorded as `failed`, with a reason code and a checkpoint | architecture-overview.md:634 | Never hidden |
| ORC-276 | RULE | `not_found` is an answer, not a failure | architecture-overview.md:635 |  |
| ORC-277 | RULE | A failed task doesn't stop consolidation | architecture-overview.md:636 |  |
| ORC-278 | RULE | Every requirement relying on a failed task is marked unverified with the reason | architecture-overview.md:636 |  |
| UI-019 | UI | The review request lists the failures | architecture-overview.md:636 | Reviewer sees every gap |
| ORC-279 | RULE | The orchestrator never reads or changes content | architecture-overview.md:637 | Decisions from IDs and statuses alone |
| ORC-280 | MSG | `review.decided` decision values: `approved`, `rejected`, `closed` | architecture-overview.md:606-609 | 2P drives case transitions |
| ORC-281 | STATE | Review request closed as `superseded` when a new package arrives during `awaiting_review` | architecture-overview.md:606 | 2P review-request status |

### Master — 4.5 Failures

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-282 | RULE | A failure is never counted as success | architecture-overview.md:641 |  |
| ORC-283 | RULE | Every failed task or step gets a failure record: in the run record (tasks, context) or the case record (consolidation, update) | architecture-overview.md:641 |  |
| OBS-004 | OBS | Every failure is also emitted as a span event | architecture-overview.md:641 | §6 |
| ORC-284 | MSG | Failure record field `task_id` | architecture-overview.md:645 |  |
| ORC-285 | MSG | Failure record field `step` | architecture-overview.md:646 | e.g. `agents` |
| ORC-286 | MSG | Failure record field `status` = `failed` | architecture-overview.md:647 |  |
| ORC-287 | MSG | Failure record field `reason` (reason code) | architecture-overview.md:648 |  |
| ORC-288 | MSG | Failure record field `detail` | architecture-overview.md:649 | Free-text detail |
| ORC-289 | MSG | Failure record field `failed_in` | architecture-overview.md:650 | Component/step, e.g. `S2 model.run` |
| ORC-290 | MSG | Failure record field `attempts` | architecture-overview.md:651 |  |
| ORC-291 | MSG | Failure record field `checkpoint`: `key`, `after_step`, `next_step` | architecture-overview.md:652-656 | Key format `case/<case_id>/checkpoints/<task_id>/<attempt>-<step>.json` |
| ORC-292 | MSG | Failure record fields `first_failed_at`, `failed_at` | architecture-overview.md:657-658 |  |
| ORC-293 | FAIL | `deadline_missed`: no answer by the command's deadline | architecture-overview.md:666 | Raised by orchestrator |
| ORC-294 | FAIL | `tool_unavailable`: a system the agent needs did not respond | architecture-overview.md:667 | Raised by tool/model gateway after retries |
| ORC-295 | FAIL | `tool_error`: a system answered with an error | architecture-overview.md:668 | Raised by tool gateway |
| ORC-296 | FAIL | `invalid_reply`: reply did not match the task's `reply_schema` | architecture-overview.md:669 | Raised by agent reply checks |
| ORC-297 | FAIL | `guardrail_blocked`: reply stopped by an output check | architecture-overview.md:670 | Raised by agent output checks |
| ORC-298 | FAIL | `dependency_failed`: a task in `depends_on` failed, so this one was never sent | architecture-overview.md:671 | Raised by orchestrator |
| ORC-299 | FAIL | `limit_reached`: a §4.7 limit was reached before the work finished | architecture-overview.md:672 | Raised by orchestrator/agent |
| ORC-300 | FAIL | `internal_error`: any other error, with `detail` | architecture-overview.md:673 |  |
| ORC-301 | RULE | Every layer and agent saves a checkpoint after each step it completes, and reports its key in the failure | architecture-overview.md:675 |  |
| ORC-302 | RULE | A retry or resume starts from `next` checkpoint step, not from the beginning | architecture-overview.md:675 | e.g. context layer resumes from last finished window |
| ORC-303 | RULE | After failure step 1: orchestrator retries from the checkpoint, up to the L6 limit | architecture-overview.md:678 |  |
| ORC-304 | RULE | After failure step 2: if still failing, task stays `failed`; dependents marked `failed` with `dependency_failed` | architecture-overview.md:679 |  |
| ORC-305 | RULE | After failure step 3: consolidation still runs once every task is closed; requirements relying on a failed task marked unverified with reason | architecture-overview.md:680 |  |
| ORC-306 | MSG | Review request carries `failed_tasks` | architecture-overview.md:681 |  |
| UI-020 | UI | Reviewer can approve with the gaps, or reject with comments | architecture-overview.md:681 |  |
| ORC-307 | RULE | In the next round, failed tasks are sent again from their checkpoint | architecture-overview.md:681 |  |
| ORC-308 | RULE | A failed context step or consolidation stops that run or case in `failed` until a person resumes it from the checkpoint | architecture-overview.md:683 |  |
| UI-021 | UI | A person can resume a failed run or case from its checkpoint | architecture-overview.md:683 | Needs a resume action |

### Master — 4.6 Several packages for one case

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-309 | RULE | Each package gets its own run; runs of the same case run in parallel | architecture-overview.md:687 |  |
| ORC-310 | RULE | Ingestion and context layer C1–C4 run in parallel across packages | architecture-overview.md:691 |  |
| ORC-311 | RULE | Context layer C5 and C6 run one run at a time per case (organise lock) | architecture-overview.md:692 | Second run must see first run's topics; avoids duplicate topics/tasks |
| ORC-312 | COMP | Organise lock: held by the context layer, shown in the case record as `organise_lock` | architecture-overview.md:692 |  |
| ORC-313 | RULE | Agent tasks run in parallel | architecture-overview.md:693 |  |
| ORC-314 | RULE | A need with same need type and inputs as an unsent task: the new evidence joins that task | architecture-overview.md:693 |  |
| ORC-315 | RULE | If that task was already sent: a new task carries only the new evidence and is `related_to` the earlier one | architecture-overview.md:693 | Agent can reuse what it found |
| ORC-316 | RULE | Consolidation and review run once per round, after every run's tasks are closed; one BRD and one ERD per round | architecture-overview.md:694 |  |
| ORC-317 | RULE | A package arriving while waiting for review closes that request as `superseded` | architecture-overview.md:696 |  |
| ORC-318 | RULE | When the new run's tasks are closed, the case consolidates again and sends a new review request | architecture-overview.md:696 |  |
| ORC-319 | RULE | A package arriving after `done` starts a new run, and leads to a new version of the BRD and ERD | architecture-overview.md:696 |  |

### Master — 4.7 Limits

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CFG-014 | CONFIG | Limits are set in L6 and layered | architecture-overview.md:700 |  |
| ORC-320 | RULE | Orchestrator holds outer limits and passes each agent the most it may do for a task, in `agent.run` as `limits` | architecture-overview.md:700 |  |
| ORC-321 | RULE | The agent enforces its limits inside the task | architecture-overview.md:700 |  |
| ORC-322 | RULE | The tool gateway enforces per-call limits for every tool | architecture-overview.md:700 |  |
| ORC-323 | RULE | An inner limit is never larger than the outer one: orchestrator sends min(agent's own limit, what's left of case budget) | architecture-overview.md:700 |  |
| OPN-002 | OPEN | All limit values are proposals, to be confirmed | architecture-overview.md:702 |  |
| ORC-324 | LIMIT | Case review rounds: 3 (Orchestrator) | architecture-overview.md:706 | When reached: review offers only `approved` or `closed`; `rounds_left` is 0 |
| UI-022 | UI | Review shows `rounds_left`; at 0 only `approved` or `closed` are offered | architecture-overview.md:706 |  |
| ORC-325 | LIMIT | Case runs in parallel: 5 (Orchestrator) | architecture-overview.md:707 | Further packages wait |
| ORC-326 | LIMIT | Case model calls, all layers: 400 (Orchestrator) | architecture-overview.md:708 | No new tasks start; running ones finish; case goes to review with unchecked needs listed |
| ORC-327 | LIMIT | Case tool calls, all agents: 600 (Orchestrator) | architecture-overview.md:709 | As model-call limit |
| ORC-328 | LIMIT | Round tasks per round: 30 (Orchestrator) | architecture-overview.md:710 | Over-limit tasks not sent; needs go to review as unchecked with `limit_reached` |
| ORC-329 | LIMIT | Task attempts (first try plus retries): 3 (Orchestrator) | architecture-overview.md:711 | Then task `failed` |
| ORC-330 | LIMIT | Task deadline, Precedent Agent: 5 min (Orchestrator) | architecture-overview.md:712 | Attempt counts as failed with `deadline_missed` |
| ORC-331 | LIMIT | Task deadline, Live System Verifier: 5 min (Orchestrator) | architecture-overview.md:712 | `deadline_missed` |
| ORC-332 | LIMIT | Task deadline, External Research Agent: 15 min (Orchestrator) | architecture-overview.md:712 | `deadline_missed` |
| ORC-333 | LIMIT | Policy Agent deadline 10 min and limits, enforced by the consolidation layer | architecture-overview.md:713 | Its `usage` comes back in `consolidation.completed`; Critics + Guardrails records failure with `deadline_missed` |
| ORC-334 | LIMIT | Review reminder after 1 day (Orchestrator) | architecture-overview.md:714 | Request stays open; nothing decided for the reviewer |
| ORC-335 | LIMIT | Review escalation to the reviewer's manager role after 3 days (Orchestrator) | architecture-overview.md:714 | Request stays open |
| ORC-336 | LIMIT | Agent internal loops, Precedent: 2 | architecture-overview.md:715 | Agent stops looping, answers with what it has, or `not_found` |
| ORC-337 | LIMIT | Agent internal loops, Live System Verifier: 1 | architecture-overview.md:715 |  |
| ORC-338 | LIMIT | Agent internal loops, External Research: 1 | architecture-overview.md:715 |  |
| ORC-339 | LIMIT | Agent internal loops, Policy Agent: 1 | architecture-overview.md:715 |  |
| ORC-340 | LIMIT | Agent model calls per task, Precedent: 4 | architecture-overview.md:716 | `failed` with `limit_reached` |
| ORC-341 | LIMIT | Agent model calls per task, Live System Verifier: 3 | architecture-overview.md:716 |  |
| ORC-342 | LIMIT | Agent model calls per task, External Research: 8 | architecture-overview.md:716 |  |
| ORC-343 | LIMIT | Agent model calls, Policy Agent: 1 per requirement (with all its text policies) | architecture-overview.md:716 |  |
| ORC-344 | LIMIT | Agent calls per tool per task: per agent, see multi-agent spec | architecture-overview.md:717 | That tool can't be called again for this task |
| ORC-345 | LIMIT | Tool timeout per call: 20 s (Tool gateway) | architecture-overview.md:718 | The call fails |
| ORC-346 | LIMIT | Tool retries per call: 2, with backoff (Tool gateway) | architecture-overview.md:719 | Then `tool_unavailable` or `tool_error` |
| ORC-347 | LIMIT | Tool calls per minute per system: set per system (Tool gateway) | architecture-overview.md:720 | Calls wait |
| ORC-348 | MSG | Every `agent.completed` reports `usage`: model calls, loops, calls per tool | architecture-overview.md:722 |  |
| ORC-349 | RULE | Orchestrator subtracts each `usage` from the case's budget | architecture-overview.md:722 |  |
| ORC-350 | MSG | `agent.run` carries `limits` (per-task max: model calls, loops, calls per tool) | architecture-overview.md:700 | 2P |
| ORC-351 | MSG | `consolidation.completed` carries the Policy Agent's `usage` | architecture-overview.md:713 | 2P orchestrator subtracts from budget |
| UI-023 | UI | Review reminder sent after 1 day; escalation to the reviewer's manager role after 3 days | architecture-overview.md:714 | 2P manager role must be resolvable per reviewer |

### Master — 4.8 Review feedback and revision plan

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-352 | RULE | Feedback goes to the orchestrator, never straight to the Brain | architecture-overview.md:726 |  |
| UI-024 | UI | Reviewer types each feedback point in the channel, choosing a type from `feedback_types` | architecture-overview.md:728 |  |
| UI-025 | UI | Each feedback point is attached to a requirement, an open question or a policy flag | architecture-overview.md:728 |  |
| ORC-353 | RULE | Orchestrator builds revision plan by rule from each point's type and the requirement's provenance (topics, tasks), never from comment text | architecture-overview.md:729 |  |
| UI-026 | UI | Plan is posted to the review channel before it runs | architecture-overview.md:730 |  |
| ORC-354 | RULE | Plan runs: only what the feedback needs is redone; everything else is reused | architecture-overview.md:731 |  |
| ORC-355 | RULE | Consolidation runs once more with all the feedback and must account for every point; then the next review | architecture-overview.md:732 |  |
| CFG-015 | CONFIG | Feedback-type rules (type → action) live in L6 | architecture-overview.md:734 |  |
| ORC-356 | RULE | Feedback type `answer` (answers an open question) → `consolidate_only`; consolidation uses the answer; no Brain | architecture-overview.md:738 |  |
| ORC-357 | RULE | Feedback type `edit` (change wording, details or priority) → `consolidate_only`; no Brain | architecture-overview.md:739 |  |
| ORC-358 | RULE | Feedback type `remove` (drop a requirement) → `consolidate_only`; no Brain | architecture-overview.md:740 |  |
| ORC-359 | RULE | Feedback type `accept_flag` (accept policy flag with reason) → `consolidate_only`; flag stays, marked accepted with reason; no Brain | architecture-overview.md:741 |  |
| ORC-360 | RULE | Feedback type `recheck` (fact may be wrong/out of date) → `rerun_task`: tasks behind the requirement run again with comment attached; no Brain | architecture-overview.md:742 |  |
| ORC-361 | RULE | Feedback type `missing_or_wrong` (draft missed or misread) → `revise_context`: `context.revise` scoped to requirement's topics; Brain for those topics only | architecture-overview.md:743 |  |
| ORC-362 | RULE | Feedback type `add` (something not in draft) → `revise_context` with a new topic; Brain for the new topic only | architecture-overview.md:744 |  |
| ORC-363 | RULE | Whatever the actions, consolidation runs once at the end of the round; Critics + Guardrails and Policy Agent run again on the new draft | architecture-overview.md:746 |  |
| ORC-364 | MSG | `revision.plan` (step 12, Orchestrator → Human review): `command`, `revision_id`, `case_id`, `round`, `from_review_id`, `actions[]`, `brain_started`, `reused`, `then`, `posted_to[]` | architecture-overview.md:748-768 |  |
| ORC-365 | MSG | `revision.plan.actions[]` element: `action_id`, `action`, `feedback_ids`, `targets` (`req_ids`, `task_ids`, `question_ids`), `new_task_id` | architecture-overview.md:757-763 | Action values `rerun_task`, `consolidate_only`, `revise_context` |
| ORC-366 | MSG | `revision.plan.reused.task_ids` and `posted_to[]` (`type`, `target`) | architecture-overview.md:765-767 | e.g. slack channel |
| ORC-367 | MSG | `rerun_task` → `agent.run` for the new task, with `rerun_of` (earlier task) and `feedback_ids` | architecture-overview.md:772 |  |
| ORC-368 | RULE | On rerun, the agent reads the feedback comment itself, by key | architecture-overview.md:772 | Orchestrator doesn't carry content |
| ORC-369 | MSG | `revise_context` → `context.revise` with the scope | architecture-overview.md:773 | Context layer spec section 7; its tasks then run as usual |
| ORC-370 | RULE | Re-runs and scoped context runs go in parallel; when all closed, `consolidation.run` for the round | architecture-overview.md:774 |  |
| ORC-371 | MSG | `consolidation.run` (round 2+): `command`, `run_id`, `case_id`, `round`, `revision_id`, `feedback_key`, `feedback_ids`, `previous_outputs[]` (`kind`, `key`), `tasks[]`, `reused_task_ids`, `outputs` | architecture-overview.md:776-794 | `outputs` e.g. `brd`, `erd` |
| ORC-372 | MSG | `consolidation.run.tasks[]` element: `task_id`, `status`, `rerun_of`, `result_key` | architecture-overview.md:789-791 |  |
| PUB-021 | OUT | Case store key layout: `case/<case>/reviews/<review_id>.json`, `case/<case>/outputs/brd_v<n>.json` / `erd_v<n>.json`, `case/<case>/results/<task_id>.json` | architecture-overview.md:783-790 |  |
| ORC-373 | MSG | Consolidation returns version n+1 with `feedback_resolution`: per point `addressed` + how, or `not_addressed` + why | architecture-overview.md:797 |  |
| ORC-374 | CHECK | Code checks that every feedback point is in `feedback_resolution` | architecture-overview.md:797 |  |
| UI-027 | UI | Next `review.request` shows `feedback_resolution` as `changes_since_last_round` | architecture-overview.md:797 |  |
| ORC-375 | RULE | In a scoped `revise_context`, the Brain reads only the scoped topic and that feedback | architecture-overview.md:799 | Example: T4, one new check of DLP-482 |

### Master — 4.9 Closing a case and the case archive

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| UI-028 | UI | Reviewer can close a case at any review | architecture-overview.md:803 | Reasons: good enough, no longer needed, round limit reached without approval |
| ORC-376 | MSG | `consolidation.finalize` (step 14, Orchestrator → Consolidation): `command`, `case_id`, `round`, `review_id`, `reason`, `closed_by` (`person_id`, `role`), `basis[]` (`kind`, `key`) | architecture-overview.md:805-819 |  |
| ORC-377 | RULE | On close, consolidation produces the final version as it stands; nothing is re-run | architecture-overview.md:822 |  |
| ORC-378 | RULE | On close, every open question, unaddressed feedback point, policy flag and unverified requirement is listed as open | architecture-overview.md:822 |  |
| PUB-022 | OUT | Closed outputs marked `closed, not approved` | architecture-overview.md:822 |  |
| ORC-379 | MSG | Step 15: `consolidation.completed` with the final outputs | architecture-overview.md:824 |  |
| PUB-023 | COMP | Case archive | architecture-overview.md:826 | Written after approval or closing |
| PUB-024 | MSG | `archive.write` (step 16, Orchestrator → Case archive): `command`, `case_id`, `final_status`, `final_outputs[]` (`kind`, `key`), `include[]`, `classification` | architecture-overview.md:826-839 | `final_status` e.g. `closed`; final keys `brd_final.json`, `erd_final.json` |
| PUB-025 | OUT | Archive content: final outputs (BRD, ERD) | architecture-overview.md:833-836 |  |
| PUB-026 | OUT | Archive content: `all_rounds_outputs` | architecture-overview.md:837 |  |
| PUB-027 | OUT | Archive content: `reviews` | architecture-overview.md:837 |  |
| PUB-028 | OUT | Archive content: `revision_plans` | architecture-overview.md:837 |  |
| PUB-029 | OUT | Archive content: `dispatches` | architecture-overview.md:837 |  |
| PUB-030 | OUT | Archive content: `task_results` | architecture-overview.md:837 |  |
| PUB-031 | OUT | Archive content: `snapshots` | architecture-overview.md:837 |  |
| PUB-032 | OUT | Archive content: `run_records` | architecture-overview.md:837 |  |
| PUB-033 | OUT | Archive content: `case_record` | architecture-overview.md:837 |  |
| PUB-034 | MSG | `archive.written` (step 17) with `archive_key`; case becomes `closed` (or `done` after approval) | architecture-overview.md:842 |  |
| ORC-380 | RULE | Approved case final output = the approved version | architecture-overview.md:846 |  |
| ORC-381 | RULE | Closed case final output = version as it stood, marked `closed, not approved` | architecture-overview.md:846 |  |
| ORC-382 | RULE | Approved case: past data written (step 10) | architecture-overview.md:847 |  |
| ORC-383 | RULE | Closed case: past data not written; later cases don't treat it as precedent | architecture-overview.md:847 |  |
| ORC-384 | RULE | Case archive written for both approved and closed cases | architecture-overview.md:848 |  |
| ORC-385 | RULE | Approved case reopens via a new package, as a new version | architecture-overview.md:849 |  |
| UI-029 | UI | Closed case: a person reopens it, as a new version | architecture-overview.md:849 |  |
| PUB-035 | RULE | Case archive is written once and then read-only | architecture-overview.md:851 |  |
| SEC-010 | SEC | Archive retention follows the case's classification | architecture-overview.md:851 | Retention values not given |

### Master — 4.10 Guardrails hold during consolidation

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-386 | RULE | When Guardrails finds a stopping class (§5.5), consolidation pauses and reports to the orchestrator | architecture-overview.md:855 |  |
| ORC-387 | RULE | Orchestrator asks the person who owns that class, through their channel | architecture-overview.md:855 | Guardrails fail → HITL → Approve + comment → Critics |
| ORC-388 | RULE | The rest of the draft waits during a hold | architecture-overview.md:855 |  |
| ORC-389 | MSG | 7a `consolidation.held` (Consolidation → Orchestrator): `event`, `case_id`, `round`, `hold_id`, `findings[]` | architecture-overview.md:859-874 |  |
| ORC-390 | MSG | `consolidation.held.findings[]` element: `finding_id`, `class`, `req_id`, `location` (`field`, `chars`) | architecture-overview.md:871 | Matched text's location, not text |
| ORC-391 | MSG | 7b `guardrail.review.request` (Orchestrator → owner of the class), sent through the owner's channels | architecture-overview.md:860 |  |
| CFG-016 | CONFIG | Owner role per stopping class is set in L6 | architecture-overview.md:860 |  |
| ORC-392 | MSG | 7c `guardrail.review.decided` (Owner → Orchestrator): per finding `fix` with comment, or `allow` with reason | architecture-overview.md:861 |  |
| UI-030 | UI | Class owner decides each finding: `fix` + comment (consolidation removes/rewrites) or `allow` + reason | architecture-overview.md:861 |  |
| ORC-393 | MSG | 7d `consolidation.resume` (Orchestrator → Consolidation) | architecture-overview.md:862 | Consolidation applies decisions; Critics + Guardrails runs again on the changed parts |
| ORC-394 | RULE | During a hold the orchestrator still reads only IDs and classes | architecture-overview.md:876 |  |
| ORC-395 | RULE | Each finding is decided once | architecture-overview.md:876 |  |
| ORC-396 | RULE | The hold counts against the case's limits (§4.7) | architecture-overview.md:876 |  |
| ORC-397 | LIMIT | Same finding returning after a `fix` twice → case goes to review with it marked | architecture-overview.md:876 |  |

### Master — 4.11 Publishing and versions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-036 | COMP | Document repository (versioned) | architecture-overview.md:880 | Holds every BRD/ERD version and history |
| PUB-037 | RULE | Every version is published: each round's draft, the approved version, a closed case's final version | architecture-overview.md:880 |  |
| PUB-038 | RULE | Publishing is for people; it is not a context or memory update | architecture-overview.md:880 |  |
| SEC-011 | SEC | A published draft is never readable by the Brain or the agents | architecture-overview.md:880 |  |
| PUB-039 | RULE | Only an approved version's records reach past data (step 10) | architecture-overview.md:880 |  |
| PUB-040 | OUT | Published documents in JSON, Markdown, PDF | architecture-overview.md:884 | Renditions |
| PUB-041 | RULE | Publishing audience: reviewers, customer team, engineering | architecture-overview.md:885 | Context update audience: Brain and agents on later cases |
| PUB-042 | RULE | Published to the document repository; on approval also the L6 destinations | architecture-overview.md:886 | Context update goes to case context (L1), past data (L2) |
| PUB-043 | RULE | Publishing happens for every version; context update only after approval | architecture-overview.md:887 |  |
| ORC-398 | RULE | Context update writes approved requirements, rationale and decisions as records | architecture-overview.md:884 |  |
| PUB-044 | COMP | Publisher | architecture-overview.md:889 | Reads files by key; only writer to repository |
| PUB-045 | MSG | 7e `publish.request` (Orchestrator → Publisher): `command`, `case_id`, `round`, `mode`, `documents[]`, `destinations`, `classification` | architecture-overview.md:889-906 | `mode` values `draft`, `approved`, `closed` |
| PUB-046 | MSG | `publish.request.documents[]` element: `kind`, `doc_id`, `version`, `key`, `renditions` (`md`, `pdf`), `content_sha256` | architecture-overview.md:898-901 | `doc_id` format `<kind>-<case_id>` |
| PUB-047 | RULE | Orchestrator passes keys and hashes only; the Publisher reads the files | architecture-overview.md:908 |  |
| PUB-048 | MSG | 7f `publish.completed` (Publisher → Orchestrator): `event`, `case_id`, `round`, `mode`, `published[]`, `failed[]`, `published_at` | architecture-overview.md:910-925 |  |
| PUB-049 | MSG | `publish.completed.published[]` element: `kind`, `version`, `status`, `destination`, `url`, `content_sha256` | architecture-overview.md:919-920 | URL format `docrepo://<case>/<kind>/v<n>` |
| UI-031 | UI | Review request (step 8) carries the published links; reviewer reads the published draft; earlier drafts one click away | architecture-overview.md:927 |  |
| PUB-050 | MSG | Steps 11a–11b publish approved version with `mode: approved` | architecture-overview.md:929 |  |
| PUB-051 | MSG | Steps 15a–15b publish a closed case's final version with `mode: closed` | architecture-overview.md:929 |  |
| CFG-017 | CONFIG | Publish destinations on approval per case type in L6 (e.g. wiki space, shared drive, ticket system) | architecture-overview.md:929 |  |
| PUB-052 | OUT | Document repository record: `doc_id`, `case_id`, `title`, `current`, `versions[]`, `renditions` | architecture-overview.md:931-945 | `renditions` [`json`,`md`,`pdf`] |
| PUB-053 | OUT | Repository `versions[]` element: `version`, `round`, `status`, `was`, `published_at`, `content_sha256`, `url`; approved adds `approved_by_role`, `approved_at` | architecture-overview.md:940-942 |  |
| PUB-054 | STATE | Document version status `draft` | architecture-overview.md:919-953 |  |
| PUB-055 | STATE | Document version status `superseded` (with `was` = prior status) | architecture-overview.md:940-941 |  |
| PUB-056 | STATE | Document version status `approved` | architecture-overview.md:942 |  |
| PUB-057 | STATE | Document version status `closed` (closed case final version) | architecture-overview.md:953 |  |
| PUB-058 | STATE | Version transition: `draft` → `superseded` when a later version is published | architecture-overview.md:940-941 | Inferred from example; `was` keeps `draft` |
| PUB-059 | RULE | A version is written once and never changed; a new round, approval or new package creates a new version | architecture-overview.md:952 |  |
| PUB-060 | RULE | Every version keeps its status | architecture-overview.md:953 |  |
| PUB-061 | OUT | Drafts and closed versions carry their status in the document and a watermark in the PDF | architecture-overview.md:953 |  |
| PUB-062 | RULE | `current` points to the approved version if any, otherwise the latest draft | architecture-overview.md:954 |  |
| PUB-063 | CHECK | Published content hash equals the hash in the case output store and the archive | architecture-overview.md:955 |  |
| PUB-064 | RULE | Publishing is requested from the orchestrator's outbox | architecture-overview.md:956 | Outbox pattern |
| PUB-065 | RULE | Publishing is idempotent per document, version and destination | architecture-overview.md:956 | Retry never duplicates a version |
| SEC-012 | SEC | Repository access follows the case classification | architecture-overview.md:957 |  |
| SEC-013 | SEC | Channels carry links to the repository, never the documents themselves | architecture-overview.md:957 |  |
| SEC-014 | SEC | The Publisher is the only component with write access to the repository and the destinations | architecture-overview.md:958 |  |
| SEC-015 | SEC | The Publisher runs as its own identity `svc:publisher` | architecture-overview.md:958 |  |
| PUB-066 | FAIL | A failed publish is retried; after the limit the round still goes to review with the case store's copy linked | architecture-overview.md:959 |  |
| UI-032 | UI | A publish failure is shown in the review | architecture-overview.md:959 |  |
| UI-033 | MSG | `review.request` carries the published document links (`url` per kind/version) | architecture-overview.md:927 | 2P with `failed_tasks`, `rounds_left`, `changes_since_last_round`, `policy_flags` (rows above) |

### Master — 5 Org policy

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-399 | RULE | Org policy is context the agents work within, and is checked again before review | architecture-overview.md:963 |  |
| CFG-018 | COMP | Policy registry: a separate store outside case context, L6 and past data | architecture-overview.md:967 |  |
| CFG-019 | RULE | Policies apply to every case and are owned by people outside this system | architecture-overview.md:967 |  |
| CFG-020 | RULE | Each policy has an owner from the org's policy teams (e.g. Finance for discounts, GRC for security) | architecture-overview.md:968 |  |
| CFG-021 | RULE | Policies are versioned and have an effective date | architecture-overview.md:968 |  |
| SEC-016 | SEC | Policy registry is read-only for every layer and agent | architecture-overview.md:969 |  |
| CFG-022 | RULE | Policies are authoritative only from the registry; a policy document in a package is only evidence | architecture-overview.md:970 | e.g. `CP-17_v4.pdf` |
| CFG-023 | RULE | Every policy check records the `policy_id` and `version` it used | architecture-overview.md:971 |  |
| CFG-024 | CONFIG | Policy record field `policy_id` | architecture-overview.md:975 | e.g. `POL-COM-004` |
| CFG-025 | CONFIG | Policy record field `version` | architecture-overview.md:976 |  |
| CFG-026 | CONFIG | Policy record field `kind` | architecture-overview.md:977 | §5.2 kinds |
| CFG-027 | CONFIG | Policy record fields `title`, `statement` | architecture-overview.md:978-979 |  |
| CFG-028 | CONFIG | Policy record field `scope`: `case_types`, `product_areas`, `regions` | architecture-overview.md:980 | `*` wildcard |
| CFG-029 | CONFIG | Policy record field `check`: `type`, `field`, `max` | architecture-overview.md:981 | e.g. `numeric_limit` on `discount_percent` max 20 |
| CFG-030 | CONFIG | Policy record field `exception.approver_role` | architecture-overview.md:982 | e.g. `vp_sales` |
| CFG-031 | CONFIG | Policy record fields `owner`, `effective_from` | architecture-overview.md:983-984 |  |
| CFG-032 | CONFIG | Policy kind Commercial: discount ≤ 20%, minimum contract term; check rule `numeric_limit`, `allowed_values` | architecture-overview.md:992 |  |
| CFG-033 | CONFIG | Policy kind Security: restricted data must be blocked, not only logged; rule where possible, else `text` | architecture-overview.md:993 |  |
| CFG-034 | CONFIG | Policy kind Compliance and legal: customer data must not reach unapproved AI services; `text` | architecture-overview.md:994 |  |
| CFG-035 | CONFIG | Policy kind Data handling: consent, external models, personal data; rule, enforced in ingestion | architecture-overview.md:995 |  |
| CFG-036 | CONFIG | Policy kind Product and engineering: supported platforms, required standards; rule or `text` | architecture-overview.md:996 |  |
| CFG-037 | CONFIG | Policy kind Delivery: no delivery commitment before engineering sizing; `text` | architecture-overview.md:997 |  |
| ORC-400 | RULE | Policy in Ingestion: data-handling policy (consent, model policy, personal data) | architecture-overview.md:1003 | Already in ingestion spec |
| ORC-401 | RULE | Policy in C2 Warm-up: loads policies in scope (case type, product area, region, account) into the brief as a policy index: ID, version, kind, title | architecture-overview.md:1004 |  |
| ORC-402 | RULE | Policy in C4/C5 Brain: uses the index to notice statements touching a policy | architecture-overview.md:1005 |  |
| ORC-403 | RULE | Policy in C6 Task builder: attaches full text of in-scope policies to each `agent_task` as `policies[]`, chosen by rule; never the whole registry | architecture-overview.md:1006 |  |
| ORC-404 | RULE | Policy in multi-agent layer: agents work with task's policies in view and check rule-type policies by code; they don't judge text policies | architecture-overview.md:1007 |  |
| ORC-405 | RULE | Policy in Consolidation Critics + Guardrails: Policy Agent checks every requirement of the draft BRD/ERD against every policy in scope | architecture-overview.md:1008 |  |
| UI-034 | UI | Policy mismatches listed in `policy_flags` as "Does not match policy"; the reviewer decides | architecture-overview.md:1009 |  |
| ORC-406 | RULE | A policy mismatch is marked "Does not match policy", not blocked | architecture-overview.md:1015 | Agreed decision |
| ORC-407 | RULE | A policy mismatch doesn't fail the Guardrails check | architecture-overview.md:1015 |  |
| ORC-408 | RULE | Rule-type policies (`numeric_limit`, `allowed_values`, `forbidden_values`) are checked by code; result is final; no model can overrule it | architecture-overview.md:1016 |  |
| CFG-038 | CONFIG | Policy `check.type` values: `numeric_limit`, `allowed_values`, `forbidden_values`, `text` | architecture-overview.md:992-1016 |  |
| ORC-409 | RULE | A text policy is judged by the agent, which quotes the clause and the requirement; a person sees it at review | architecture-overview.md:1017 |  |
| ORC-410 | RULE | Only the policies in scope go into a task | architecture-overview.md:1018 |  |
| ORC-411 | RULE | Critics + Guardrails looks at draft BRD/ERD before review; a serious-class finding stops the draft and goes to a person; a policy mismatch only marks | architecture-overview.md:1022 |  |
| CFG-039 | CONFIG | Stopping class Personal data: real name, email, phone instead of token → held for a person now | architecture-overview.md:1026 |  |
| CFG-040 | CONFIG | Stopping class Insider information: audience must not see (other customer's data, internal margins, unreleased plans, internal security details in customer-facing BRD) → held | architecture-overview.md:1027 |  |
| CFG-041 | CONFIG | Stopping class Secrets (proposed): credentials, keys, internal links with tokens → held | architecture-overview.md:1028 |  |
| CFG-042 | CONFIG | Stopping class Injected content (proposed): text from a quarantined or suspicious part → held | architecture-overview.md:1029 |  |
| ORC-412 | RULE | Finding Policy mismatch: mark only, "Does not match policy" with policy and reason; goes on to review | architecture-overview.md:1030 |  |
| ORC-413 | RULE | Finding Unverified: mark only, requirement relying on a failed task marked unverified with reason; goes on to review | architecture-overview.md:1031 |  |
| CFG-043 | CONFIG | List of stopping classes kept in L6, so it can grow without a code change | architecture-overview.md:1033 |  |
| OPN-003 | OPEN | "Secrets" and "injected content" stopping classes are proposals, to confirm | architecture-overview.md:1033 |  |

### Master — 6 Observability

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OBS-005 | RULE | Every step can be traced, measured and watched | architecture-overview.md:1037 |  |
| OPN-004 | OPEN | How observability data is collected, stored and shown is decided later | architecture-overview.md:1037 |  |
| OBS-006 | OBS | One trace per case: Gateway sets `trace_id` for the first package and reuses it for later packages; carried in every message envelope | architecture-overview.md:1041 | Every run and round on one timeline |
| OBS-007 | OBS | One span per step: each layer, each box, each agent task; own status and duration; nest layer → box → call | architecture-overview.md:1042 |  |
| OBS-008 | RULE | Run record is the checkpoint; latest state of a case always readable from one place | architecture-overview.md:1043 |  |
| SEC-017 | SEC | Traces, metrics and logs hold IDs, counts, statuses, durations, reason codes only; never part text, quotes, verdicts or personal data | architecture-overview.md:1044 |  |
| SEC-018 | SEC | To see content, a person follows an ID to the case store, under its access rules | architecture-overview.md:1044 |  |
| OBS-009 | OBS | ID `trace_id`: set by Ingestion (Gateway), once per case; links every message and span of the case | architecture-overview.md:1050 |  |
| OBS-010 | OBS | ID `case_id`: set by Requirement Sources; links all runs and packages of a case | architecture-overview.md:1051 |  |
| OBS-011 | OBS | ID `package_id`: set by Gateway; one submission and its files | architecture-overview.md:1052 |  |
| OBS-012 | OBS | ID `run_id`: set by Orchestrator; one run (package or revision round) | architecture-overview.md:1053 |  |
| OBS-013 | OBS | ID `message_id`: set by the sender of each message; used to drop duplicates | architecture-overview.md:1054 |  |
| OBS-014 | OBS | IDs `dispatch_id`, `task_id`: set by context layer C6 | architecture-overview.md:1055 |  |
| OBS-015 | OBS | IDs `review_id`, `round`: set by Orchestrator | architecture-overview.md:1056 |  |
| OBS-016 | OBS | IDs `revision_id`, `action_id`: set by Orchestrator | architecture-overview.md:1057 |  |
| OBS-017 | OBS | ID `archive_key`: set by Case archive | architecture-overview.md:1058 |  |
| OBS-018 | OBS | Step 1 Ingestion span: one per package, child spans for Gateway, each adapter, To-buffer, Guardrails Service, Upload | architecture-overview.md:1064 |  |
| OBS-019 | OBS | Step 1 metrics: files accepted/rejected/quarantined; parts per file; coverage per file; time per box | architecture-overview.md:1064 |  |
| OBS-020 | OBS | Step 1 events: rejection reason codes; guardrail findings by type; files with incomplete coverage | architecture-overview.md:1064 |  |
| OBS-021 | OBS | Step 2 `context.run` span: orchestrator dispatch span | architecture-overview.md:1065 |  |
| OBS-022 | OBS | Step 2 metrics: time from `package.ingested` to `context.run`; runs in parallel per case | architecture-overview.md:1065 |  |
| OBS-023 | OBS | Step 2 event: run opened | architecture-overview.md:1065 |  |
| OBS-024 | OBS | Step 3 context span: one per box C1–C6; one child per window in C4 | architecture-overview.md:1066 |  |
| OBS-025 | OBS | Step 3 metrics: windows; items found; items dropped per check; topics; needs by type; tasks per case; model calls and duration; time waiting for organise lock | architecture-overview.md:1066 |  |
| OBS-026 | OBS | Step 3 events: failed checks with reason; windows retried; Brain calls retried; checkpoints saved | architecture-overview.md:1066 |  |
| OBS-027 | OBS | Step 4 `agent.run` span: one per task send | architecture-overview.md:1067 |  |
| OBS-028 | OBS | Step 4 metrics: tasks ready vs waiting; time a task waits on `depends_on` | architecture-overview.md:1067 |  |
| OBS-029 | OBS | Step 4 events: task sent; task released by `depends_on` | architecture-overview.md:1067 |  |
| OBS-030 | OBS | Step 5 `agent.completed` span: one per task, child spans per tool call | architecture-overview.md:1068 |  |
| OBS-031 | OBS | Step 5 metrics: duration per agent; status counts (`answered`, `not_found`, `needs_human`, `failed`); attempts; tool calls per task | architecture-overview.md:1068 |  |
| OBS-032 | OBS | Step 5 events: failure records with reason and checkpoint; deadline misses; retries and resumes; `dependency_failed` tasks | architecture-overview.md:1068 |  |
| OBS-033 | OBS | Steps 6–7 consolidation span: one per run; waiting for all runs is its own span | architecture-overview.md:1069 |  |
| OBS-034 | OBS | Steps 6–7 metrics: duration; requirements produced; open items; requirements marked unverified | architecture-overview.md:1069 |  |
| OBS-035 | OBS | Steps 6–7 events: consolidation failures with reason | architecture-overview.md:1069 |  |
| OBS-036 | OBS | Steps 8–9 review span: one per review request, open until decided | architecture-overview.md:1070 |  |
| OBS-037 | OBS | Steps 8–9 metrics: time to decision; decisions by type; feedback points per round; rounds per case; channel used | architecture-overview.md:1070 |  |
| OBS-038 | OBS | Steps 8–9 audit event: who decided, in which role and channel | architecture-overview.md:1070 |  |
| OBS-039 | OBS | Steps 12–13 revision span: one per round, `revision.plan` to next `review.request` | architecture-overview.md:1071 |  |
| OBS-040 | OBS | Steps 12–13 metrics: feedback points by type; actions by type; Brain started or not; tasks re-run; results reused | architecture-overview.md:1071 |  |
| OBS-041 | OBS | Steps 12–13 events: feedback points not addressed, with reason | architecture-overview.md:1071 |  |
| OBS-042 | OBS | Steps 7a–7d hold span: one per hold, open until every finding decided | architecture-overview.md:1072 |  |
| OBS-043 | OBS | Steps 7a–7d metrics: findings by class; time held; `fix` vs `allow` | architecture-overview.md:1072 |  |
| OBS-044 | OBS | Steps 7a–7d events: who decided each finding, and why | architecture-overview.md:1072 |  |
| OBS-045 | OBS | Publish span (7e–7f, 11a–11b, 15a–15b): one per publish request, child per document and destination | architecture-overview.md:1073 |  |
| OBS-046 | OBS | Publish metrics: versions published by status; publish time; retries | architecture-overview.md:1073 |  |
| OBS-047 | OBS | Publish events: failures by destination and reason | architecture-overview.md:1073 |  |
| OBS-048 | OBS | Steps 14–17 close/archive span: one per close or archive | architecture-overview.md:1074 |  |
| OBS-049 | OBS | Steps 14–17 metrics: cases closed vs approved; rounds before closing; archive size | architecture-overview.md:1074 |  |
| OBS-050 | OBS | Steps 14–17 events: who closed, and why | architecture-overview.md:1074 |  |
| OBS-051 | OBS | Steps 10–11 context update span: one per update | architecture-overview.md:1075 |  |
| OBS-052 | OBS | Steps 10–11 metrics: records written to case context and past data | architecture-overview.md:1075 |  |
| OBS-053 | OBS | Steps 10–11 events: update failures with reason | architecture-overview.md:1075 |  |
| OBS-054 | OBS | Every span ends with `ok`, `not_found`, `failed` or `cancelled` | architecture-overview.md:1077 |  |
| OBS-055 | OBS | A `failed` span carries a reason code and the step it failed in | architecture-overview.md:1077 |  |
| OBS-056 | OBS | Monitor: where each case is (run state from the run record) | architecture-overview.md:1083 |  |
| OBS-057 | OBS | Monitor: stuck runs (no event for longer than the step's deadline) | architecture-overview.md:1084 |  |
| OBS-058 | OBS | Monitor: failures per layer and agent by reason code; runs and cases in `failed` waiting for a person | architecture-overview.md:1085 |  |
| OBS-059 | OBS | Monitor: unverified requirements (relying on a failed task) | architecture-overview.md:1086 |  |
| OBS-060 | OBS | Monitor: deadline misses (commands with no answer by deadline) | architecture-overview.md:1087 |  |
| OBS-061 | OBS | Monitor: safety (quarantined parts and guardrail findings per package) | architecture-overview.md:1088 |  |
| OBS-062 | OBS | Monitor: Brain quality (share of items dropped by code checks; windows retried) | architecture-overview.md:1089 |  |
| OBS-063 | OBS | Monitor: human waiting time (age of open review requests) | architecture-overview.md:1090 |  |
| OBS-064 | OBS | Monitor: rounds (rounds per case; cases hitting round limit; cases closed without approval) | architecture-overview.md:1091 |  |
| OBS-065 | OBS | Monitor: limits (tasks and cases that hit a §4.7 limit, by limit) | architecture-overview.md:1092 |  |
| OBS-066 | OBS | Monitor: load (runs and tasks in flight; queue length) | architecture-overview.md:1093 |  |
| OPN-005 | OPEN | Alert thresholds set later, with layer specs and orchestrator limits in L6 | architecture-overview.md:1095 |  |

### Master — 7 Hand-offs

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-414 | MSG | Ingestion layer: input from Requirement Sources; output `package.ingested` to Orchestrator | architecture-overview.md:1101 |  |
| ORC-415 | MSG | Context layer: input `context.run`, `context.revise` (scoped), `context.update`; output `context.completed`, `context.updated` | architecture-overview.md:1102 |  |
| OPN-006 | OPEN | Update spec for `context.update` still to be written | architecture-overview.md:1102 |  |
| ORC-416 | MSG | Consolidation layer, closing: input `consolidation.finalize`; output `consolidation.completed` | architecture-overview.md:1103 |  |
| PUB-067 | MSG | Publisher: input `publish.request` (draft, approved, closed); output `publish.completed`, `publish.failed` | architecture-overview.md:1104 | `publish.failed` fields not given |
| PUB-068 | MSG | Case archive: input `archive.write`; output `archive.written` | architecture-overview.md:1105 |  |
| UI-035 | MSG | Human review: input `review.request` through Slack, email or other channels; output `review.decided` | architecture-overview.md:1106 |  |
| OPN-007 | OPEN | Human review spec still to be written | architecture-overview.md:1106 |  |
| ORC-417 | MSG | Multi-agent layer: input `agent.run`; output `agent.completed` | architecture-overview.md:1107 |  |
| ORC-418 | MSG | Consolidation layer: input `consolidation.run`, `consolidation.resume`; output `consolidation.completed`, `consolidation.held`, `consolidation.failed` | architecture-overview.md:1108 |  |

### Master — 8 Decisions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-419 | RULE | Agent results update case context and memory only after reviewer approves, via `context.update` writing to L1 and L2; before approval results exist only as task results | architecture-overview.md:1114 |  |
| ORC-420 | RULE | Human review is always required, after consolidation; `review.request` sent through the case's channels (Slack, email, others); reviewer gives feedback there | architecture-overview.md:1115 |  |
| ORC-421 | RULE | People are asked in the review after consolidation; person-only questions become open questions in the draft; no person-facing agent; only exception is Guardrails hold | architecture-overview.md:1116 |  |
| ORC-422 | RULE | Rejection: typed feedback then a new round; plan by type shown to reviewer; only `missing_or_wrong` and `add` start the Brain, scoped; next draft accounts for every point | architecture-overview.md:1117 |  |
| PUB-069 | RULE | Every version published to a versioned document repository, never overwritten; on approval also to L6 destinations; not a memory update | architecture-overview.md:1118 |  |
| ORC-423 | RULE | A case can be closed without approval: consolidated as it stands, archived, not written to past data | architecture-overview.md:1119 |  |
| ORC-424 | RULE | Layered limits: orchestrator for case, rounds and tasks; agent inside a task; tool gateway per call | architecture-overview.md:1120 | Values proposed |
| ORC-425 | RULE | Agents know policies before answering: C6 attaches in-scope policies, in working context from first step; agent checks answer against them before replying | architecture-overview.md:1121 |  |
| OPN-008 | OPEN | Retry count and deadlines per agent (L6): to be set with the orchestrator's limits | architecture-overview.md:1122 |  |
| CFG-044 | RULE | Org policies live in a separate policy registry, versioned, owned by policy teams, read-only for agents | architecture-overview.md:1123 |  |
| ORC-426 | RULE | A policy mismatch is marked "Does not match policy", not blocked; reviewer sees it in `policy_flags` | architecture-overview.md:1124 |  |
| ORC-427 | RULE | Only serious Guardrails classes stop the draft and go to a person straight away; a policy mismatch is never one | architecture-overview.md:1125 |  |
| SEC-019 | SEC | Only a person can reopen a closed case | architecture-overview.md:1126 |  |
| ORC-428 | RULE | A model cannot overrule a rule-type policy check; code result is final; outcome is still a flag | architecture-overview.md:1127 |  |
| ORC-429 | RULE | An agent gets only policies in scope for its task, attached by C6 by rule, with full text | architecture-overview.md:1128 |  |
| ORC-430 | RULE | Policy Agent runs in the consolidation layer's Critics + Guardrails stage, after the draft exists | architecture-overview.md:1129 |  |
| ORC-431 | COMP | Agent names: Precedent Agent, Live System Verifier, External Research Agent, Policy Agent | architecture-overview.md:1130 |  |
| ORC-432 | RULE | Reasoning at two levels: every requirement carries a checked rationale, shown to reviewer and stored with the approved requirement | architecture-overview.md:1131 |  |
| CFG-045 | CONFIG | Reasoning mode per model step: `structured` where a reviewer will ask why, `internal` or `off` elsewhere | architecture-overview.md:1131 |  |
| EVL-001 | EVAL | Per-step reasoning mode is decided by evals | architecture-overview.md:1131 |  |
| ORC-433 | RULE | Agents don't judge text policies; they check rule-type by code; Policy Agent judges text policies once per requirement | architecture-overview.md:1132 |  |

### Master — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ORC-434 | CONFLICT | Closed-version status: master writes `closed, not approved`; consolidation uses `status: "closed_not_approved"` | architecture-overview.md:822 | Also architecture-overview.md:846 vs consolidation-layer-spec.md:2302 and consolidation-layer-spec.md:2310; pick one enum value |
| OBS-067 | CONFLICT | Span end statuses: master says every span ends `ok`/`not_found`/`failed`/`cancelled`; multi-agent step spans use `ok`/`skipped`/`repeated`/`failed` | architecture-overview.md:1077 | vs multi-agent-layer-spec.md:3935 and multi-agent-layer-spec.md:2469 |
| OBS-068 | CONFLICT | Who sets `package_id`: master says Gateway; ingestion says set by the client (resend = retry) | architecture-overview.md:1052 | vs ingestion-layer-spec.md:48 |
| OBS-069 | CONFLICT | Who sets `case_id`: master says Requirement Sources; ingestion says optional, empty means a new case is created (by the system) | architecture-overview.md:1051 | vs ingestion-layer-spec.md:49; possible, partial |
| ORC-435 | CONFLICT | C5 frequency: master runs C5/C6 per run under a per-case organise lock (each package); context spec says C5 Brain runs "once per case" and never mentions the lock | architecture-overview.md:692 | vs context-layer-spec.md:29 and context-layer-spec.md:292; possible, wording |

## Ingestion


### Ingestion — Purpose, scope and guarantees

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-001 | COMP | Ingestion layer: takes one submission of raw files and returns a stored, parsed, safety-checked evidence package | ingestion-layer-spec.md:7 | Boxes: Requirement Sources, Gateway, adapters, To-buffer, Guardrails Service, Upload to S3, Reject package |
| ING-002 | RULE | Ingestion reports the package to the orchestrator, which starts the context layer; the context layer loads the package into L1 | ingestion-layer-spec.md:7 | Ingestion never starts the context layer itself |
| ING-003 | RULE | Files are parsed, not flattened into text: each file becomes a list of typed parts (text, table, image, audio clip, video clip) in LLM-native form | ingestion-layer-spec.md:9 |  |
| ING-004 | RULE | A part keeps a text version whenever one exists | ingestion-layer-spec.md:9 | Citations, search and the Verifier need text |
| ING-005 | RULE | Guarantee "nothing is missed": every piece of the original ends in a part, a gap with a stated reason, or an `unparsed` part keeping original bytes | ingestion-layer-spec.md:13 | Detailed in section 5 |
| ING-006 | RULE | Guarantee "nothing reaches an LLM unchecked": no part reaches an LLM in a later layer without passing the Guardrails Service | ingestion-layer-spec.md:14 | Guardrails Service = first line of defence |
| ING-007 | RULE | Later layers check again (e.g. Critics + Guardrails + PII step in consolidation) | ingestion-layer-spec.md:14 | Defence in depth |
| ING-008 | RULE | Every hand-off between layers goes through the orchestrator | ingestion-layer-spec.md:3 | 2P Four-layer view |
| ING-009 | RULE | Ingestion never classifies, interprets or summarises content | ingestion-layer-spec.md:16 | That is the Small LLM (Brain) in the context layer |

### Ingestion — Flow and check points

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-010 | COMP | Requirement Sources (connectors producing package submissions) | ingestion-layer-spec.md:20 | Box spec 8.1 |
| ING-011 | COMP | Gateway (single entry point, rule-based checks) | ingestion-layer-spec.md:20 | Box spec 8.2 |
| ING-012 | COMP | Adapters, one per format, held in an adapter registry | ingestion-layer-spec.md:20-22 | Box spec 8.3; adapters shown are examples |
| ING-013 | COMP | To-buffer (builds LLM-ready buffer, coverage check, renders `llm_content`) | ingestion-layer-spec.md:20 | Box spec 8.4; replaces drawing's To-text |
| ING-014 | COMP | Guardrails Service (buffer check) | ingestion-layer-spec.md:20 | Box spec 8.5 |
| ING-015 | COMP | Upload to S3 (package store) | ingestion-layer-spec.md:20 | Box spec 8.6 |
| ING-016 | COMP | Reject package | ingestion-layer-spec.md:20 | Box spec 8.7 |
| ING-017 | COMP | Model gateway (shared service; adapters and Guardrails Service call models only through it) | ingestion-layer-spec.md:20 | Same model gateway the agents use later (line 305) |
| ING-018 | RULE | Every file takes the same path; only the adapter differs; the Gateway picks the adapter from the file's detected type | ingestion-layer-spec.md:22 | No separate router box (line 1001) |
| ING-019 | RULE | Adding a format means adding an adapter, with no change to the rest of the pipeline | ingestion-layer-spec.md:22 |  |
| ING-020 | RULE | The Gateway, an adapter or the Guardrails Service can send a file to Reject package | ingestion-layer-spec.md:20 | Red reject path |
| ING-021 | CHECK | Check point 1 Gateway: shared file checks for every file (identity, consent, type from bytes, size, malware scan); sets the file's model policy | ingestion-layer-spec.md:28 | Every file gets them whichever adapter |
| ING-022 | CHECK | Check point 2 Adapter: format-specific checks (e.g. macros in Office, JavaScript in PDFs) | ingestion-layer-spec.md:29 | Only that adapter understands the format |
| ING-023 | CHECK | Check point 3 Guardrails Service buffer check: every part in its own form; text checks on all text, vision check on images | ingestion-layer-spec.md:30 | Before any LLM sees content |
| ING-024 | OUT | Diagram sources `img/ingestion-flow.mmd`, `img/ingestion-dataflow.mmd`; re-render with `mmdc -i <file>.mmd -o <file>.png -b white -s 2` | ingestion-layer-spec.md:38 | Documentation artifact |

### Ingestion — Input: package header, metadata, per-file entry

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-025 | MSG | `package_submission`: one package = one submission for one case; multipart with one JSON part named `package` and one binary part per file named by its `file_name` | ingestion-layer-spec.md:42 | Header + one or more files |
| ING-026 | MSG | Header `package_id` (required), set by the client | ingestion-layer-spec.md:48 |  |
| ING-027 | RULE | Resending the same `package_id` is a retry, not a new package | ingestion-layer-spec.md:48 | Gateway returns earlier result (line 917) |
| ING-028 | MSG | Header `case_id` (optional); empty means a new case is created | ingestion-layer-spec.md:49 | Creator of new case_id not stated |
| ING-029 | MSG | Header `source` (required): `email`, `crm`, `drive` or `upload` | ingestion-layer-spec.md:50 | Enum |
| ING-030 | MSG | Header `submitted_by` (required): directory user or service ID, checked by the Gateway | ingestion-layer-spec.md:51 |  |
| ING-031 | MSG | Header `submitted_at` (required): UTC timestamp | ingestion-layer-spec.md:52 |  |
| ING-032 | MSG | Header `consent` (required): `recording_consent` (recordings made with consent), `external_model_allowed` (content may go to an external model such as Gemini) | ingestion-layer-spec.md:53 | Booleans |
| ING-033 | MSG | Header `classification` (required): `public`, `internal` or `restricted` | ingestion-layer-spec.md:54 | Who may see the content |
| ING-034 | MSG | Header `metadata` (recommended): account, case type, product area, participants | ingestion-layer-spec.md:55 |  |
| ING-035 | MSG | Header `files[]` (required): one entry per file | ingestion-layer-spec.md:56 |  |
| ING-036 | RULE | Requirement Sources fill `metadata` from the CRM (account), the calendar invite (meeting, participants) or the upload form | ingestion-layer-spec.md:60 |  |
| ING-037 | RULE | Context layer uses `metadata` to warm up (C2) before any agent runs | ingestion-layer-spec.md:60 | Cross-layer dependency |
| ING-038 | MSG | `metadata.account`: `account_id` (from CRM), `company`, `industry`, `region` | ingestion-layer-spec.md:64 |  |
| ING-039 | MSG | `metadata.case_type`: which playbook applies, e.g. `customer_requirements` | ingestion-layer-spec.md:65 | Links to L6 playbook |
| ING-040 | MSG | `metadata.product_area`: e.g. `GenAI DLP` | ingestion-layer-spec.md:66 |  |
| ING-041 | MSG | `metadata.participants[]`: `name`, `email`, `org`, `side` (`customer`/`internal`/`partner`), `role`, `source` (`crm`/`calendar`/`form`) | ingestion-layer-spec.md:67 |  |
| SEC-020 | SEC | Gateway gives each participant a stable `participant_id` derived from the person's token, so the same person gets the same ID in every case | ingestion-layer-spec.md:69 | Format `pt_<hex>` in example (line 409) |
| SEC-021 | SEC | Gateway replaces names and emails in metadata with tokens, the same tokens the Guardrails Service uses in text | ingestion-layer-spec.md:69 | Real values to vault (line 918) |
| ING-042 | RULE | Company, side and role stay untokenised (describe an organisation and job, not a person) | ingestion-layer-spec.md:69 |  |
| ING-043 | RULE | Gateway collects each recording's `meeting` into `metadata.meetings`, with participants as IDs | ingestion-layer-spec.md:69 |  |
| ING-044 | MSG | Per-file `file_name` (required) | ingestion-layer-spec.md:75 |  |
| ING-045 | MSG | Per-file `declared_type` (required): MIME type claimed by client; Gateway checks it against actual bytes | ingestion-layer-spec.md:76 |  |
| ING-046 | MSG | Per-file `size_bytes` (required) | ingestion-layer-spec.md:77 |  |
| ING-047 | MSG | Per-file `source_uri` (optional): original link such as email message ID, Drive path, Slack channel | ingestion-layer-spec.md:78 |  |
| ING-048 | MSG | Per-file `author` (optional): if missing, inferred later and marked as inferred | ingestion-layer-spec.md:79 |  |
| ING-049 | MSG | Per-file `created_at` (optional): if missing, inferred later and marked as inferred | ingestion-layer-spec.md:80 |  |
| ING-050 | MSG | Per-file `meeting` (recordings only): `meeting_id`, `series_id`, `sequence`, `title`, `scheduled_at`, `platform`, `participants` (emails matching `metadata.participants`) | ingestion-layer-spec.md:81 | Used to propose who each speaker is |

### Ingestion — Adapters and limits

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-051 | FAIL | `unsupported`: detected type has no registered adapter | ingestion-layer-spec.md:85 | Raised by Gateway (line 240) |
| CFG-046 | CONFIG | Adapter registry: per adapter its file types, format checks, part kinds produced, limits, coverage unit | ingestion-layer-spec.md:87 | Also line 932, 938 |
| ING-052 | COMP | Text adapter: MD, TXT; produces `text`, `table` | ingestion-layer-spec.md:89 | Adapter id `text` |
| ING-053 | CHECK | Text adapter: valid encoding | ingestion-layer-spec.md:89 |  |
| ING-054 | LIMIT | Text adapter max size 10 MB | ingestion-layer-spec.md:89 | Over limit = `too_large` |
| ING-055 | COMP | PDF adapter: PDF; produces `text`, `table`, `image` (figures and scanned pages) | ingestion-layer-spec.md:90 | Adapter id `pdf` |
| ING-056 | CHECK | PDF adapter: embedded JavaScript | ingestion-layer-spec.md:90 | Fail = `unsafe_content` |
| ING-057 | CHECK | PDF adapter: launch actions | ingestion-layer-spec.md:90 | Fail = `unsafe_content` |
| ING-058 | RULE | PDF adapter: attached files go back to the Gateway | ingestion-layer-spec.md:90 |  |
| ING-059 | LIMIT | PDF adapter: 50 MB and 300 pages | ingestion-layer-spec.md:90 |  |
| ING-060 | COMP | Office adapter: DOCX, PPTX, XLSX; produces `text`, `table`, `image` | ingestion-layer-spec.md:91 | Adapter id `office` |
| ING-061 | RULE | Macro-enabled Office variants (e.g. XLSM) are routed to the Office adapter and rejected | ingestion-layer-spec.md:91 | Example: `pricing_calc.xlsm` |
| ING-062 | CHECK | Office adapter: macros | ingestion-layer-spec.md:91 | Fail = `unsafe_content` |
| ING-063 | CHECK | Office adapter: external links | ingestion-layer-spec.md:91 |  |
| ING-064 | RULE | Office adapter: embedded files go back to the Gateway | ingestion-layer-spec.md:91 |  |
| ING-065 | LIMIT | Office adapter max size 50 MB | ingestion-layer-spec.md:91 |  |
| ING-066 | COMP | Email adapter: EML, MSG; produces `text`, `image` (inline images) | ingestion-layer-spec.md:92 |  |
| ING-067 | RULE | Email adapter: attachments go back to the Gateway as their own files | ingestion-layer-spec.md:92 |  |
| ING-068 | LIMIT | Email adapter max size 25 MB | ingestion-layer-spec.md:92 |  |
| ING-069 | COMP | Chat export adapter: Slack or Teams JSON; produces `text` | ingestion-layer-spec.md:93 | Adapter id `chat_export` |
| ING-070 | CHECK | Chat export adapter: file matches the export schema | ingestion-layer-spec.md:93 |  |
| ING-071 | RULE | Chat export adapter: shared files go back to the Gateway | ingestion-layer-spec.md:93 |  |
| ING-072 | LIMIT | Chat export adapter max size 20 MB | ingestion-layer-spec.md:93 |  |
| ING-073 | COMP | Audio adapter: MP3, WAV, M4A; produces `audio_clip` | ingestion-layer-spec.md:94 | Adapter id `audio` |
| ING-074 | CHECK | Audio adapter: valid codec and container | ingestion-layer-spec.md:94 |  |
| ING-075 | LIMIT | Audio adapter max duration 2 h | ingestion-layer-spec.md:94 | Gateway checks duration (line 917) |
| ING-076 | COMP | Video adapter: MP4, MOV; produces `video_clip`, `image` (key frames) | ingestion-layer-spec.md:95 |  |
| ING-077 | CHECK | Video adapter: valid codec and container | ingestion-layer-spec.md:95 |  |
| ING-078 | LIMIT | Video adapter: 2 h and 2 GB | ingestion-layer-spec.md:95 |  |
| ING-079 | COMP | Image adapter: PNG, JPG; produces `image` | ingestion-layer-spec.md:96 | Adapter id `image` |
| ING-080 | CHECK | Image adapter: valid decoder | ingestion-layer-spec.md:96 |  |
| ING-081 | CHECK | Image adapter: pixel-count limit (image bomb) | ingestion-layer-spec.md:96 | Pixel-count value not stated |
| ING-082 | LIMIT | Image adapter max size 20 MB | ingestion-layer-spec.md:96 |  |
| ING-083 | COMP | Zip adapter: ZIP; produces no parts; unpacks and sends each file back to the Gateway | ingestion-layer-spec.md:97 |  |
| ING-084 | CHECK | Zip adapter: compression ratio (zip bomb) | ingestion-layer-spec.md:97 | Ratio value not stated |
| ING-085 | CHECK | Zip adapter: nesting depth | ingestion-layer-spec.md:97 |  |
| ING-086 | CHECK | Zip adapter: unsafe paths | ingestion-layer-spec.md:97 | e.g. path traversal |
| ING-087 | LIMIT | Zip adapter nesting: one level | ingestion-layer-spec.md:97 |  |
| ING-088 | LIMIT | Zip adapter: max 200 files | ingestion-layer-spec.md:97 |  |
| ING-089 | LIMIT | Zip adapter: max 2 GB unpacked | ingestion-layer-spec.md:97 |  |

### Ingestion — Output: outcomes, S3 layout, manifest

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-090 | STATE | Package outcome states: `accepted`, `partial` (some files rejected), `rejected` | ingestion-layer-spec.md:101 |  |
| ING-091 | STATE | Package transition: all files accepted -> `accepted` | ingestion-layer-spec.md:101 |  |
| ING-092 | STATE | Package transition: some files rejected, at least one accepted -> `partial` | ingestion-layer-spec.md:101 | Example case is `partial` (line 315) |
| ING-093 | STATE | Package transition: every file rejected (or whole-package Gateway reject) -> `rejected` | ingestion-layer-spec.md:101 | Rejection report only, no package (line 232) |
| ING-094 | RULE | If any file is accepted, output is an evidence package in S3 plus one event to the orchestrator | ingestion-layer-spec.md:101 |  |
| ING-095 | COMP | Package store S3 bucket `s3://reqagent-packages/<case_id>/<package_id>/` | ingestion-layer-spec.md:106 |  |
| ING-096 | OUT | `manifest.json`, written last: the commit point | ingestion-layer-spec.md:107 |  |
| ING-097 | OUT | `originals/<artifact_id>.<ext>`: raw bytes, encrypted | ingestion-layer-spec.md:108 | Example name `sha256-<hex>.<ext>` (line 792) |
| SEC-022 | SEC | Originals in package store are encrypted | ingestion-layer-spec.md:108 |  |
| ING-098 | OUT | `derived/<part_id>.<ext>`: media made during ingestion, e.g. image with personal data blurred | ingestion-layer-spec.md:109 |  |
| ING-099 | OUT | `parts/<artifact_id>.json`: guarded per-file record with its parts | ingestion-layer-spec.md:110 |  |
| ING-100 | MSG | Manifest `package_id`, `case_id` | ingestion-layer-spec.md:117 |  |
| ING-101 | MSG | Manifest `status`: `accepted`, `partial` or `rejected` | ingestion-layer-spec.md:118 |  |
| ING-102 | MSG | Manifest `header`: input header checked and normalised, plus Gateway's `model_policy`; `metadata` has participant IDs, tokens instead of names/emails, and `meetings` | ingestion-layer-spec.md:119 |  |
| ING-103 | MSG | Manifest `counts`: files accepted, quarantined, rejected, accepted with incomplete coverage | ingestion-layer-spec.md:120 | Keys `accepted`, `quarantined`, `rejected`, `incomplete_coverage` (line 833) |
| ING-104 | MSG | Manifest `files[]`: `artifact_id`, `file_name`, `status`, `coverage_complete`, `record_key`, or `reason` if rejected | ingestion-layer-spec.md:121 |  |
| ING-105 | MSG | Manifest `storage`: S3 folder holding the package | ingestion-layer-spec.md:122 |  |
| ING-106 | MSG | Manifest `ingested_at`, `pipeline_version` (needed for replay and audit) | ingestion-layer-spec.md:123 | Example `ingest-1.0.0` |

### Ingestion — Per-file record, parts, part kinds, locators

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-107 | MSG | `file_record.artifact_id`: SHA-256 of the bytes | ingestion-layer-spec.md:129 | Format `sha256:<hex>` |
| ING-108 | RULE | Same file always gets the same `artifact_id`, so duplicates are skipped | ingestion-layer-spec.md:129 | Gateway `duplicate_of` (line 426) |
| ING-109 | MSG | `file_record.file_name`, `detected_type` (what the file actually is; may differ from `declared_type`) | ingestion-layer-spec.md:130 |  |
| ING-110 | STATE | File status: `accepted`, `quarantined` or `rejected`, with a reason code | ingestion-layer-spec.md:131 |  |
| ING-111 | STATE | File transition: Gateway check fails (per-file) -> `rejected` (`type_mismatch`, `too_large`, `unsupported`) | ingestion-layer-spec.md:920 | 2P |
| ING-112 | STATE | File transition: adapter safety check or parse fails -> `rejected` (`unsafe_content`, `unreadable`) | ingestion-layer-spec.md:939 | 2P |
| ING-113 | STATE | File transition: Guardrails buffer check fails -> `rejected` (`invalid_content`) | ingestion-layer-spec.md:971 | 2P |
| ING-114 | STATE | File transition: guarded record stored by Upload -> `accepted` (even with quarantined parts or incomplete coverage) | ingestion-layer-spec.md:282, 854 | 2P |
| ING-115 | STATE | Record lifecycle: `guardrails: null` -> verdict set by Guardrails Service | ingestion-layer-spec.md:136 | 2P |
| ING-116 | STATE | Record lifecycle: `original_key`/`record_key` `null` -> filled by Upload to S3 | ingestion-layer-spec.md:134, 788 | 2P |
| ING-117 | MSG | `file_record.extraction`: method (parser, OCR or transcription), adapter and version, model if used, extraction version, quality (confidence, pages, duration), cross-checks run | ingestion-layer-spec.md:132 | Keys `method`, `adapter`, `model`, `extraction_version`, `quality`, `cross_checks` (line 584) |
| ING-118 | MSG | `file_record.coverage`: how much of the original became parts, and why any gap exists | ingestion-layer-spec.md:133 |  |
| ING-119 | MSG | `file_record.original_key`, `record_key`: S3 locations of raw file and record; `null` until Upload to S3 | ingestion-layer-spec.md:134 |  |
| ING-120 | MSG | `file_record.render_version`: LLM format template version for each part's `llm_content`, e.g. `r1` | ingestion-layer-spec.md:135 |  |
| ING-121 | MSG | `file_record.guardrails`: `null` until Guardrails Service runs; then verdict, version, time, findings | ingestion-layer-spec.md:136 |  |
| ING-122 | MSG | `file_record.parts[]`: the parsed content | ingestion-layer-spec.md:137 |  |
| ING-123 | MSG | Part `part_id`: stable, `part_<first 8 hex of artifact_id>_<extraction version>_<position>` | ingestion-layer-spec.md:143 | Example `part_4be1c09d_e1_0042` |
| ING-124 | MSG | Part `kind`: `text`, `table`, `image`, `audio_clip`, `video_clip` or `unparsed` | ingestion-layer-spec.md:144 |  |
| ING-125 | MSG | Part `text`: text itself, table as Markdown, OCR text of image, or transcript of clip; `null` when none | ingestion-layer-spec.md:145 |  |
| SEC-023 | SEC | After Guardrails Service, personal data in part `text` is replaced by consistent tokens such as `<EMAIL:e_19bd04>` | ingestion-layer-spec.md:145 |  |
| ING-126 | MSG | Part `media`: `ref` (`artifact:<artifact_id>` for original or `derived:<part_id>.<ext>` for redacted copy) and `mime`; `null` for text and tables | ingestion-layer-spec.md:146 |  |
| ING-127 | MSG | Part `locator`: where the part sits in the original; fields depend on format | ingestion-layer-spec.md:147 |  |
| ING-128 | MSG | Part `speaker` (audio/video only): proposed `participant_id` with `org`, `side`, `role`; always `status: "proposed"`, never a fact | ingestion-layer-spec.md:148 | Keys `label`, `proposed_participant`, `org`, `side`, `role`, `confidence`, `status` (line 603) |
| ING-129 | MSG | Part `visibility`: `visible`, `hidden` (white/tiny text, hidden sheet) or `metadata` (comments, speaker notes, tracked changes, alt text) | ingestion-layer-spec.md:149 |  |
| ING-130 | MSG | Part `derived`: `true` when text describes rather than quotes content (e.g. AI image description) | ingestion-layer-spec.md:150 |  |
| ING-131 | MSG | Part `flags`: `injection_suspected`, `malicious_payload`, `pii_tokenised`, `pii_blurred`, `low_confidence`, `not_parsed` | ingestion-layer-spec.md:151 |  |
| ING-132 | RULE | `injection_suspected` or `malicious_payload` quarantines the part: stored and shown to reviewers, sent to agents only as a stub | ingestion-layer-spec.md:151 |  |
| ING-133 | RULE | `flags` are empty until the Guardrails Service has run, except `not_parsed` | ingestion-layer-spec.md:151 |  |
| ING-134 | MSG | Part `llm_content`: the exact form an LLM will receive, a list of content items | ingestion-layer-spec.md:152 |  |
| ING-135 | RULE | Kind `text`: no native content kept; text version = the text; LLM receives text | ingestion-layer-spec.md:158 |  |
| ING-136 | RULE | Kind `table`: text version = Markdown table; LLM receives Markdown table | ingestion-layer-spec.md:159 |  |
| ING-137 | RULE | Kind `image`: native image kept (figure, screenshot, mock-up, scanned page, key frame); text = OCR text; AI description only if enabled, marked `derived` | ingestion-layer-spec.md:160 |  |
| ING-138 | RULE | Kind `image`: LLM receives the image only if the vision check passed, plus its OCR text; otherwise OCR text alone | ingestion-layer-spec.md:160 |  |
| ING-139 | RULE | Kind `audio_clip`: time range in original recording; text = transcript; LLM receives transcript; clip available by reference for people | ingestion-layer-spec.md:161 |  |
| ING-140 | RULE | Kind `video_clip`: time range in original video; text = transcript; LLM receives transcript; key frames are separate `image` parts | ingestion-layer-spec.md:162 |  |
| ING-141 | RULE | Kind `unparsed`: embedded object's bytes kept; no text; LLM receives stub naming the object, type and size | ingestion-layer-spec.md:163 |  |
| ING-142 | MSG | Locator Text: `heading_path`, `line_start`, `line_end` | ingestion-layer-spec.md:169 |  |
| ING-143 | MSG | Locator PDF/Office: `page` (or `sheet`, `slide`), `section`, `line_start`, `line_end`, and `region` for images | ingestion-layer-spec.md:170 |  |
| ING-144 | MSG | Locator Email: `message_id`, `part` (`body` or attachment name) | ingestion-layer-spec.md:171 |  |
| ING-145 | MSG | Locator Chat export: `channel`, `message_id`, `thread_id`, `author`, `sent_at` | ingestion-layer-spec.md:172 |  |
| ING-146 | MSG | Locator Audio/Video: `start`, `end` (hh:mm:ss.sss); key frames use `frame_at` | ingestion-layer-spec.md:173 |  |
| ING-147 | MSG | Locator Image: `region` as `[x, y, width, height]` pixels, or `"whole"` | ingestion-layer-spec.md:174 |  |

### Ingestion — LLM format of a part (`llm_content`)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-148 | RULE | To-buffer renders every part into the exact content an LLM will receive; Guardrails Service checks and finalises it, so what is checked is exactly what is sent | ingestion-layer-spec.md:178 |  |
| ING-149 | RULE | Context layer passes `llm_content` to an LLM unchanged; it decides only which parts to include and in what order | ingestion-layer-spec.md:178 | Cross-layer rule |
| ING-150 | RULE | `llm_content` maps directly onto multimodal message formats of Gemini and OpenAI-compatible APIs | ingestion-layer-spec.md:180 |  |
| ING-151 | MSG | Text item `{"type": "text", "text": "..."}`: every part has exactly one, wrapped in a `<part>` tag | ingestion-layer-spec.md:184 |  |
| ING-152 | MSG | Image item `{"type": "image", "ref": "...", "mime": "..."}`: only for `image` parts that passed the vision check | ingestion-layer-spec.md:185 |  |
| ING-153 | RULE | Model gateway resolves an image item's `ref` to bytes when it builds the API call | ingestion-layer-spec.md:185 |  |
| ING-154 | OUT | Part tag shape `<part id kind source at [speaker="LABEL (proposed: PARTICIPANT_ID, ORG, SIDE, ROLE)"] [visibility="hidden or metadata"] [derived="true"] [low_confidence="true"]>TEXT</part>` | ingestion-layer-spec.md:189-192 |  |
| ING-155 | RULE | Attributes `id`, `kind`, `source`, `at` always present; the others only when they apply | ingestion-layer-spec.md:197 |  |
| ING-156 | CONFIG | `at` format Text: `Goals > Scope, lines 12-14` | ingestion-layer-spec.md:198 | Part of render template |
| ING-157 | CONFIG | `at` format PDF and Office: `p.4 §2.1, lines 3-5` | ingestion-layer-spec.md:198 |  |
| ING-158 | CONFIG | `at` format Email: `MESSAGE_ID body` | ingestion-layer-spec.md:198 |  |
| ING-159 | CONFIG | `at` format Chat export: `CHANNEL/MESSAGE_ID` | ingestion-layer-spec.md:198 |  |
| ING-160 | CONFIG | `at` format Audio and video: `00:24:03.000-00:24:07.400` | ingestion-layer-spec.md:198 |  |
| ING-161 | CONFIG | `at` format Image: `whole image` or `region 120,40,600,380` | ingestion-layer-spec.md:198 |  |
| SEC-024 | SEC | Escaping: inside TEXT any `<part` or `</part` becomes `&lt;part` or `&lt;/part`, so content can never close its own tag or fake another part | ingestion-layer-spec.md:199 | Injection defence |
| ING-162 | RULE | Escaping: double quotes inside attribute values become `&quot;` | ingestion-layer-spec.md:199 |  |
| ING-163 | RULE | Quarantined part: TEXT becomes `[quarantined: content withheld from agents]`, no media item; original stays in `text` and `media` for reviewers | ingestion-layer-spec.md:200 |  |
| ING-164 | RULE | Unparsed part: TEXT becomes `[embedded object not parsed: TYPE, SIZE]` | ingestion-layer-spec.md:201 |  |
| ING-165 | RULE | Personal-data tokens such as `<EMAIL:e_19bd04>` stay as they are (not tags; LLM sees placeholders); images use the blurred copy | ingestion-layer-spec.md:202 |  |
| CFG-047 | CONFIG | LLM format (render) template, versioned; version stored as `render_version` | ingestion-layer-spec.md:203 | e.g. `r1` |
| ING-166 | RULE | Changing the render template means re-rendering stored records, not re-ingesting files | ingestion-layer-spec.md:203 | Needs a re-render job |

### Ingestion — Message envelope, event to orchestrator, rejection report

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-167 | RULE | Every message between steps uses the same envelope, so any message can be traced, retried and replayed; `body` changes per step | ingestion-layer-spec.md:207 |  |
| ING-168 | MSG | Envelope `schema`: message type and version, e.g. `reqagent.ingest.work_item/1.0` | ingestion-layer-spec.md:211 |  |
| ING-169 | MSG | Envelope `message_id`: unique per message | ingestion-layer-spec.md:212 |  |
| ING-170 | MSG | Envelope `trace_id`: same for every message of one case | ingestion-layer-spec.md:213 |  |
| OBS-070 | OBS | Gateway sets `trace_id` for a case's first package and reuses it for every later package, so the whole case shows as one trace | ingestion-layer-spec.md:213 |  |
| ING-171 | MSG | Envelope `package_id`, `case_id` | ingestion-layer-spec.md:214 |  |
| ING-172 | MSG | Envelope `produced_by`: step name and version, e.g. `gateway@1.0.0` | ingestion-layer-spec.md:215 |  |
| ING-173 | MSG | Envelope `produced_at`: UTC timestamp | ingestion-layer-spec.md:216 |  |
| ING-174 | MSG | Envelope `body`: the step's output | ingestion-layer-spec.md:217 |  |
| ING-175 | RULE | Ingestion never calls the context layer; orchestrator receives the event and passes it unchanged inside `context.run` | ingestion-layer-spec.md:221 |  |
| ING-176 | MSG | `package.ingested` event: `event` (always `package.ingested`), `case_id`, `package_id`, `status`, `manifest_key`, `occurred_at` | ingestion-layer-spec.md:225-228 | Sent by Upload to S3 |
| ING-177 | RULE | `manifest_key` points to `manifest.json`; content is never copied into the event | ingestion-layer-spec.md:227 |  |
| ING-178 | MSG | `rejection_report`: `package_id` and, per rejected file, a reason code and a message the submitter can act on | ingestion-layer-spec.md:232 |  |
| ING-179 | RULE | Rejection report is sent instead of the package when everything is rejected, alongside it when only some files are | ingestion-layer-spec.md:232 |  |
| ING-180 | FAIL | `malware`: malware scan flagged the file | ingestion-layer-spec.md:236 | Raised by Gateway |
| ING-181 | FAIL | `type_mismatch`: bytes don't match `declared_type` | ingestion-layer-spec.md:237 | Raised by Gateway |
| ING-182 | FAIL | `too_large`: file over its adapter's limit | ingestion-layer-spec.md:238 | Raised by Gateway |
| ING-183 | FAIL | `no_consent`: consent missing for a recording | ingestion-layer-spec.md:239 | Raised by Gateway |
| ING-184 | FAIL | `unsupported`: no adapter registered for the file's type | ingestion-layer-spec.md:240 | Raised by Gateway |
| ING-185 | FAIL | `unsafe_content`: adapter's format check failed (macros, JavaScript in PDF) | ingestion-layer-spec.md:241 | Raised by Adapter |
| ING-186 | FAIL | `unreadable`: file corrupt or encrypted, nothing could be parsed | ingestion-layer-spec.md:242 | Raised by Adapter |
| ING-187 | FAIL | `invalid_content`: buffer check failed (bad text encoding, empty content, far more content than file size explains) | ingestion-layer-spec.md:243 | Raised by Guardrails Service |

### Ingestion — Completeness rules and coverage

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-188 | RULE | Nothing is dropped silently: every piece ends in a part, a gap with a stated reason (e.g. silence), or an `unparsed` part keeping original bytes | ingestion-layer-spec.md:247-251 |  |
| ING-189 | RULE | Each adapter counts expected (what the file contains) and covered (what became parts); To-buffer checks both before anything moves on | ingestion-layer-spec.md:255 |  |
| ING-190 | RULE | Coverage Text: unit lines; expected = file line count; allowed gaps blank lines; always extract front matter and HTML comments (as `metadata`) | ingestion-layer-spec.md:259 |  |
| ING-191 | RULE | Coverage PDF: unit pages; expected = page count; no allowed gaps; always extract annotations and form fields (`metadata`), figures (`image`), white or tiny text (`hidden`) | ingestion-layer-spec.md:260 | Attached files back to Gateway |
| ING-192 | RULE | Coverage Office: unit sheets/slides/sections; expected = document structure; no allowed gaps; always extract hidden sheets/rows/columns (`hidden`), speaker notes, comments, tracked changes, alt text (`metadata`), embedded images (`image`) | ingestion-layer-spec.md:261 |  |
| ING-193 | RULE | Office: embedded files go back to the Gateway; anything else embedded becomes `unparsed` | ingestion-layer-spec.md:261 |  |
| ING-194 | RULE | Coverage Email: unit MIME parts; expected = MIME tree; no allowed gaps; always extract headers, HTML-only bodies, inline images (`image`), quoted replies | ingestion-layer-spec.md:262 | Attachments back to Gateway |
| ING-195 | RULE | Coverage Chat export: unit messages; expected = messages in export; no allowed gaps; always extract thread replies, edited and deleted-message markers | ingestion-layer-spec.md:263 | Shared files back to Gateway |
| ING-196 | RULE | Chat export: reactions are counted but not turned into parts | ingestion-layer-spec.md:263 |  |
| ING-197 | RULE | Coverage Audio: unit seconds; expected = duration; allowed gaps detected silence or music; overlapping speech and low-confidence ranges flagged `low_confidence` | ingestion-layer-spec.md:264 |  |
| ING-198 | RULE | Coverage Video: unit seconds plus frames; expected = duration; allowed gap detected silence; text on screen captured through key frames | ingestion-layer-spec.md:265 |  |
| ING-199 | LIMIT | Video key frames at least every 10 s and on every scene change | ingestion-layer-spec.md:265 |  |
| ING-200 | RULE | Coverage Image: unit text regions; expected = OCR region count; no allowed gaps; small or low-contrast text extracted as `hidden` | ingestion-layer-spec.md:266 | Example unit key `text_regions` |
| SEC-025 | SEC | Image: location and camera metadata are removed and recorded | ingestion-layer-spec.md:266 |  |
| ING-201 | RULE | Coverage Zip: unit entries; expected = archive listing; no allowed gaps; every entry goes back to the Gateway | ingestion-layer-spec.md:267 |  |
| ING-202 | RULE | Zip: an entry nested too deep is rejected and reported, not skipped | ingestion-layer-spec.md:267 |  |
| CFG-048 | CONFIG | Allowed coverage-gap reasons per adapter (blank lines; silence or music; silence) | ingestion-layer-spec.md:257-267 | Used by To-buffer coverage check |
| ING-203 | RULE | Where two ways of reading the same content exist, the adapter runs both and compares; a difference is itself evidence | ingestion-layer-spec.md:271 | Recorded in `extraction.cross_checks` |
| ING-204 | CHECK | PDF cross-check: text layer vs OCR of rendered page; layer text not visible on page becomes a `hidden` part | ingestion-layer-spec.md:273 | Common prompt-injection hiding method |
| ING-205 | CHECK | PDF cross-check: visible text missing from the text layer is added from OCR | ingestion-layer-spec.md:273 |  |
| ING-206 | CHECK | Image cross-check: if AI descriptions enabled, each description line compared with OCR text; lines with no match get `low_confidence` | ingestion-layer-spec.md:274 |  |
| ING-207 | CHECK | Office cross-check: cell values vs what is displayed, to catch hidden formatting such as white text | ingestion-layer-spec.md:275 |  |
| ING-208 | RULE | Covered equals expected, or every gap has an allowed reason -> `coverage.complete: true` | ingestion-layer-spec.md:281 |  |
| ING-209 | RULE | Unexplained gap -> file still accepted with `coverage.complete: false` and the gap listed; manifest counts it | ingestion-layer-spec.md:282 | Counts `incomplete_coverage` |
| UI-036 | UI | Reviewers see a warning that the evidence from a file with incomplete coverage may be partial | ingestion-layer-spec.md:282 |  |
| ING-210 | RULE | Adapter can't say what the file contains (expected unknown) -> treated as incomplete | ingestion-layer-spec.md:283 |  |
| EVL-002 | EVAL | Each adapter has fixture files with known content; coverage tests run per fixture | ingestion-layer-spec.md:285 | Catches parsing gaps before release |
| EVL-003 | EVAL | Threshold: adapter tests fail if coverage on any fixture is below 100% | ingestion-layer-spec.md:285 | Release gate |

### Ingestion — Model calls and enforcement

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-211 | RULE | Models are called only by some adapters and the Guardrails Service; Gateway, To-buffer and Upload to S3 never call a model | ingestion-layer-spec.md:289 |  |
| CFG-049 | CONFIG | Audio and Video adapters speech-to-text: default local faster-whisper; Gemini opt-in for better transcripts | ingestion-layer-spec.md:293 | Example model `faster-whisper-small (local)` |
| CFG-050 | CONFIG | Image, PDF, Office adapters OCR: local OCR engine, no LLM; Gemini not used | ingestion-layer-spec.md:294 |  |
| CFG-051 | CONFIG | Image adapter AI description: default off; Gemini opt-in | ingestion-layer-spec.md:295 |  |
| CFG-052 | CONFIG | Guardrails injection and jailbreak classifier on text: rules plus a small local classifier; Gemini not used | ingestion-layer-spec.md:296 |  |
| CFG-053 | CONFIG | Guardrails vision check on images: small local vision model; Gemini opt-in | ingestion-layer-spec.md:297 | Example `qwen3-vl-2b (local)` |
| SEC-026 | SEC | Gateway decides model policy per file and sets `model_policy` on each work item from the header | ingestion-layer-spec.md:301 | Enforcement point 1 of 2 |
| SEC-027 | SEC | `model_policy: external_allowed` when `external_model_allowed` is true and `classification` is not `restricted`; Gemini may be used where enabled | ingestion-layer-spec.md:302 |  |
| SEC-028 | SEC | `model_policy: local_only` when external use isn't allowed; only local models run | ingestion-layer-spec.md:303 |  |
| SEC-029 | SEC | `model_policy: none`: no model at all, only parsers and OCR | ingestion-layer-spec.md:304 | Trigger condition not stated |
| SEC-030 | SEC | Every model call goes through one model gateway; adapters and Guardrails Service never call a model directly and pass the work item's `model_policy` | ingestion-layer-spec.md:305 | Enforcement point 2 of 2 |
| ING-212 | CHECK | Model gateway refuses an external call the `model_policy` doesn't allow | ingestion-layer-spec.md:305 |  |
| ING-213 | RULE | Model gateway routes the call to Gemini or a local model | ingestion-layer-spec.md:305 |  |
| OBS-071 | OBS | Model gateway records the model, cost and trace of every call | ingestion-layer-spec.md:305 |  |
| ING-214 | RULE | The model gateway in ingestion is the same one the agents use in later layers | ingestion-layer-spec.md:305 |  |
| SEC-031 | SEC | Raw audio and images can't have personal data removed before transcription/description; sending a recording to Gemini is acceptable only when consent says so | ingestion-layer-spec.md:307 | Rationale for consent gating |
| ING-215 | RULE | An `image` part goes to an LLM as an image only if the vision check ran and passed; if it didn't run (policy `none` or model unavailable) the LLM gets only OCR text | ingestion-layer-spec.md:309 | Skipping vision never lets unchecked image through |
| ING-216 | RULE | Gemini remains the default after ingestion for agents in context and multi-agent layers (content tokenised and guarded by then) | ingestion-layer-spec.md:311 |  |

### Ingestion — Worked example hops and message formats (RC-2026-0142)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-217 | RULE | Hop sequence: 0 upload form; 1 `package_submission`; 2 `work_item` (+ `registered_package`); 3a `adapter_result`; 3b `file_rejection`; 4 unguarded `file_record`; 5 guarded `file_record` + vault write; 6 stored objects + manifest; 7 `package.ingested`; 8 `rejection_report` + audit entry | ingestion-layer-spec.md:319-330 | Message names per hop |
| ING-218 | MSG | Hop 1: Requirement Sources -> Gateway: `package_submission` | ingestion-layer-spec.md:322 | 2P |
| ING-219 | MSG | Hop 2: Gateway -> each adapter: `work_item`; Gateway keeps `registered_package` | ingestion-layer-spec.md:323 | 2P |
| ING-220 | MSG | Hop 3a: Adapter -> To-buffer: `adapter_result` | ingestion-layer-spec.md:324 | 2P |
| ING-221 | MSG | Hop 3b: Adapter -> Reject package: `file_rejection` | ingestion-layer-spec.md:325 | 2P |
| ING-222 | MSG | Hop 4: To-buffer -> Guardrails Service: unguarded `file_record` | ingestion-layer-spec.md:326 | 2P |
| ING-223 | MSG | Hop 5: Guardrails Service -> Upload to S3: guarded `file_record`, plus separate vault write | ingestion-layer-spec.md:327 | 2P |
| ING-224 | MSG | Hop 6: Upload to S3 -> S3: stored objects and `manifest.json` | ingestion-layer-spec.md:328 | 2P |
| ING-225 | MSG | Hop 7: Upload to S3 -> Orchestrator: `package.ingested` | ingestion-layer-spec.md:329 | 2P |
| ING-226 | MSG | Hop 8: Reject package -> Submitter: `rejection_report`, plus an audit entry | ingestion-layer-spec.md:330 | 2P |
| UI-037 | UI | Upload form: submitter signed in; fields `case_id`, `classification`, `consent_recording`, `consent_external_model`, `account_id`, `product_area`, `calendar_event` (`file`, `event_id`), `files[]`, plus attached files | ingestion-layer-spec.md:334-347 | Hop 0 |
| SEC-032 | SEC | Submitter must be signed in (directory user, e.g. `u-1042`) when using the upload form | ingestion-layer-spec.md:334 |  |
| ING-227 | RULE | Requirement Sources look up the account in the CRM and the meeting in the calendar to fill hop-1 metadata | ingestion-layer-spec.md:334 |  |
| ING-228 | RULE | Hop 1: the JSON part of the multipart request; files travel as binary parts beside it | ingestion-layer-spec.md:352 |  |
| ING-229 | MSG | `registered_package`: `package_id`, `case_id`, `header` (source, submitted_by, submitted_at, consent, classification, model_policy, metadata), `package_verdict`, `files[]` | ingestion-layer-spec.md:395-444 | Kept by Gateway for whole package |
| ING-230 | RULE | Gateway keeps one `registered_package` per package; Upload and Reject steps read it later | ingestion-layer-spec.md:393 |  |
| ING-231 | MSG | `registered_package.header.metadata.meetings[]`: `meeting_id`, `file`, `series_id`, `sequence`, `title`, `scheduled_at`, `platform`, `participant_ids` | ingestion-layer-spec.md:414-419 |  |
| ING-232 | STATE | `registered_package.package_verdict`: `continue` | ingestion-layer-spec.md:422 | Other values not stated |
| ING-233 | MSG | `registered_package.files[]`: `artifact_id`, `file_name`, `detected_type`, `adapter`, `staging_key`, `malware_scan`, `duplicate_of`, `verdict` | ingestion-layer-spec.md:424-442 | `malware_scan: clean`, `verdict: pass` |
| ING-234 | MSG | `registered_package.files[].malware_scan` value `clean`; `verdict` value `pass`; `duplicate_of` null or earlier artifact | ingestion-layer-spec.md:426 | 2P Other values not stated |
| ING-235 | COMP | Staging area `s3://reqagent-staging/<package_id>/<artifact_id>` | ingestion-layer-spec.md:425 | Encrypted, not agent-readable (line 921) |
| CFG-054 | CONFIG | Adapter identifiers: `text`, `pdf`, `office`, `audio`, `image`, `chat_export` | ingestion-layer-spec.md:424-441 | Versioned as `<id>@<semver>` |
| ING-236 | MSG | Token formats `<PERSON:p_<hex>>`, `<EMAIL:e_<hex>>`; participant ID `pt_<hex>` | ingestion-layer-spec.md:409-412 | Token hex matches participant hex |
| ING-237 | MSG | `work_item` body: `artifact_id`, `file_name`, `detected_type`, `adapter`, `staging_key`, `classification`, `model_policy`, `hints` | ingestion-layer-spec.md:458-473 | Schema `reqagent.ingest.work_item/1.0`, produced_by `gateway@1.0.0` |
| ING-238 | MSG | `work_item.hints`: `meeting_id`, `participants[]` (`participant_id`, `name`, `org`, `side`, `role`) | ingestion-layer-spec.md:466-472 |  |
| SEC-033 | SEC | Work-item hints carry participants' real names so the adapter can match speech; names leave the adapter only as participant IDs | ingestion-layer-spec.md:447 |  |
| ING-239 | RULE | Hops after hop 2 show only body; each is wrapped in the same envelope with its own `schema`, `message_id`, `produced_by` | ingestion-layer-spec.md:477 |  |
| ING-240 | MSG | `adapter_result`: `artifact_id`, `adapter` (`name@version`), `method`, `model`, `quality`, `coverage`, `blocks[]` | ingestion-layer-spec.md:485-517 |  |
| ING-241 | MSG | `adapter_result.quality`: audio `confidence`, `duration_s`, `turns`; image `confidence`, `width`, `height` | ingestion-layer-spec.md:489, 529 |  |
| ING-242 | MSG | `adapter_result.coverage`: `unit`, `expected`, `covered`, `gaps[]` (`from`, `to`, `reason`) | ingestion-layer-spec.md:490-495 | Units `seconds`, `text_regions` |
| ING-243 | MSG | `adapter_result.blocks[]`: `block_no`, `kind`, `text`, `locator`, `speaker_label`, `speaker_proposal` (`participant_id`, `confidence`), `visibility`, `confidence`, `media` (`ref`, `mime`) | ingestion-layer-spec.md:497-517, 536 |  |
| ING-244 | RULE | Adapter returns raw blocks exactly as transcribed; personal data still present | ingestion-layer-spec.md:481 |  |
| CFG-055 | CONFIG | Default configuration uses local models even when `model_policy` allows Gemini | ingestion-layer-spec.md:481 |  |
| ING-245 | RULE | Image adapter keeps the picture and turns all OCR text regions into the part's text | ingestion-layer-spec.md:521 |  |
| ING-246 | MSG | `file_rejection`: `artifact_id`, `file_name`, `reason`, `detail`, `raised_by` | ingestion-layer-spec.md:561-569 | Hop 3b |
| ING-247 | RULE | Gateway and Guardrails Service send rejections in the same `file_rejection` shape with their own `raised_by` | ingestion-layer-spec.md:571 |  |
| ING-248 | MSG | Unguarded `file_record` (hop 4): `guardrails: null`, `flags` empty, keys `null`, personal data present | ingestion-layer-spec.md:575-626 |  |
| ING-249 | MSG | `file_record.coverage` adds `unexplained_gaps`, `unparsed_parts`, `complete` | ingestion-layer-spec.md:587-591 |  |
| ING-250 | MSG | `file_record.guardrails`: `verdict`, `checked_by` (`guardrails@<ver>`), `checked_at`, `findings` | ingestion-layer-spec.md:651-663 |  |
| ING-251 | MSG | `guardrails.findings`: `buffer` (`utf8`, `chars`, `max_chars`, `chars_per_kb`), `injection[]`, `jailbreak[]`, `malicious_payload[]`, `vision`, `pii_tokens_created` | ingestion-layer-spec.md:655-662 |  |
| ING-252 | LIMIT | Buffer max length `max_chars` 2,000,000 per file | ingestion-layer-spec.md:656 | From example; text says "under the maximum length" (line 967) |
| ING-253 | MSG | `findings.vision`: `null` or `{checked, model, findings[]}` | ingestion-layer-spec.md:710 |  |
| ING-254 | MSG | Injection finding: `part_id`, `rule`, `detector`, `score` | ingestion-layer-spec.md:744 | Example rule `instruction_to_ai` |
| ING-255 | RULE | After the buffer check, `llm_content` is rendered again; speakers already participant IDs need no change | ingestion-layer-spec.md:631 |  |
| ING-256 | OUT | Image part `llm_content`: text item with `OCR: ` prefixed text, then image item with `ref` and `mime` | ingestion-layer-spec.md:724-727 |  |
| ING-257 | RULE | Chat-export locator `author` is tokenised (`<PERSON:...>`) by the Guardrails Service | ingestion-layer-spec.md:759 |  |
| UI-038 | UI | Reviewers see the original text of a quarantined part; agents receive only the stub | ingestion-layer-spec.md:771 |  |
| ING-258 | COMP | Encrypted token vault | ingestion-layer-spec.md:773 | Real values of tokens |
| SEC-034 | SEC | Guardrails Service writes each token's real value to the encrypted vault; this never goes into the package | ingestion-layer-spec.md:773 |  |
| SEC-035 | SEC | Same value always gets the same token within a tenant | ingestion-layer-spec.md:773 | Tenant scope |
| ING-259 | MSG | Vault record: `token`, `kind`, `value`, `case_id`, `classification`, `created_at` | ingestion-layer-spec.md:776-783 |  |
| ING-260 | RULE | Upload to S3 copies each original from staging, fills `original_key` and `record_key` on each guarded record, writes the record; manifest written last | ingestion-layer-spec.md:788 |  |
| ING-261 | RULE | `derived/` stays empty when no image needed blurring | ingestion-layer-spec.md:788 |  |
| ING-262 | RULE | Only accepted files' originals and records are written to the package store; rejected file has no `originals/` or `parts/` object | ingestion-layer-spec.md:791-802 | 2P From example layout |
| ING-263 | MSG | Manifest `files[].record_key` is relative to package folder (`parts/<artifact>.json`) | ingestion-layer-spec.md:836 |  |
| ING-264 | RULE | A file with only some parts quarantined counts as accepted, not as a quarantined file | ingestion-layer-spec.md:854 |  |
| ING-265 | MSG | Hop 8 `rejection_report`: `package_id`, `case_id`, `rejected[]` (`file_name`, `reason`, `message`) | ingestion-layer-spec.md:873-878 |  |
| UI-039 | UI | Submitter receives an actionable rejection message, e.g. "Save it as .xlsx without macros and upload it again" | ingestion-layer-spec.md:877 |  |
| OBS-072 | OBS | Audit entry `file.rejected`: `event`, `package_id`, `case_id`, `artifact_id`, `reason`, `detail`, `raised_by`, `at` | ingestion-layer-spec.md:884-892 | One per rejected file |

### Ingestion — 8.1 Requirement Sources

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-266 | RULE | Requirement Sources are connectors turning a source-system item into a package submission; they don't parse content | ingestion-layer-spec.md:901 |  |
| ING-267 | COMP | Upload form connector | ingestion-layer-spec.md:905 | `source: upload` |
| ING-268 | COMP | Email connector: the message with headers, body and attachments | ingestion-layer-spec.md:905 | `source: email` |
| ING-269 | COMP | CRM connector: a record with its notes and attachments | ingestion-layer-spec.md:905 | `source: crm` |
| ING-270 | COMP | Drive connector: file or folder IDs | ingestion-layer-spec.md:905 | `source: drive` |
| ING-271 | RULE | Output hop 1 `package_submission` | ingestion-layer-spec.md:906 |  |
| ING-272 | RULE | Fill `source_uri`, `author`, `created_at` from the source system when it knows them | ingestion-layer-spec.md:907 |  |
| ING-273 | RULE | Fill `metadata` from CRM (account) and calendar invite (meeting, participants), or from the upload form | ingestion-layer-spec.md:907 | Needs CRM and calendar integration |
| ING-274 | RULE | Consent and classification come from the upload form or the source's settings | ingestion-layer-spec.md:907 |  |

### Ingestion — 8.2 Gateway

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-275 | RULE | Gateway is the single entry point; all its checks are rule-based and use no AI | ingestion-layer-spec.md:911 |  |
| ING-276 | RULE | Gateway input: `package_submission`, or a file sent back by Zip, Email, PDF, Office or Chat export adapter | ingestion-layer-spec.md:915 | Re-entry loop for embedded files |
| ING-277 | RULE | Gateway output: one `registered_package`, one `work_item` per passing file with `model_policy`; rejected files to Reject package as `file_rejection` | ingestion-layer-spec.md:916 |  |
| SEC-036 | CHECK | Gateway: submitter identity | ingestion-layer-spec.md:917 | Unknown submitter rejects whole package |
| SEC-037 | CHECK | Gateway: submitter permission on the case | ingestion-layer-spec.md:917 | No permission rejects whole package |
| ING-278 | CHECK | Gateway: header matches the schema | ingestion-layer-spec.md:917 | Invalid header rejects whole package |
| ING-279 | CHECK | Gateway: repeated `package_id` returns the earlier result | ingestion-layer-spec.md:917 | Idempotency |
| ING-280 | CHECK | Gateway: SHA-256 per file | ingestion-layer-spec.md:917 | Becomes `artifact_id`; duplicates detected |
| ING-281 | CHECK | Gateway: file type detected from the bytes, not the name, compared with `declared_type` | ingestion-layer-spec.md:917 | Fail = `type_mismatch` |
| ING-282 | CHECK | Gateway: a registered adapter exists for the type | ingestion-layer-spec.md:917 | Fail = `unsupported` |
| ING-283 | CHECK | Gateway: size and duration within that adapter's limits | ingestion-layer-spec.md:917 | Fail = `too_large` |
| ING-284 | CHECK | Gateway: recording consent for audio and video | ingestion-layer-spec.md:917 | Fail = `no_consent`; rejects whole package |
| ING-285 | CHECK | Gateway: malware scan | ingestion-layer-spec.md:917 | Fail = `malware`; rejects whole package |
| SEC-038 | SEC | Gateway writes participants' real names and emails to the vault when tokenising metadata | ingestion-layer-spec.md:918 |  |
| ING-286 | RULE | Gateway sets `model_policy` (`external_allowed`, `local_only`, `none`) from consent and classification | ingestion-layer-spec.md:919 |  |
| ING-287 | RULE | On failure: unknown submitter, no permission, invalid header, malware or missing recording consent reject the whole package | ingestion-layer-spec.md:920 |  |
| ING-288 | RULE | On failure: any other failure rejects only that file | ingestion-layer-spec.md:920 |  |
| SEC-039 | SEC | Gateway writes originals to a staging area, encrypted and not readable by any agent | ingestion-layer-spec.md:921 |  |
| ING-289 | RULE | Gateway checks must run before the adapters, because parsing itself is the risk | ingestion-layer-spec.md:923 |  |
| ING-290 | RULE | Why before: a crafted file attacks the parser while it parses; checking output afterwards is too late | ingestion-layer-spec.md:925 |  |
| ING-291 | RULE | Why before: if an adapter uses Gemini, transcribing without consent is a violation during parsing | ingestion-layer-spec.md:926 |  |
| ING-292 | RULE | Why before: renamed `.exe` or oversized file can only be detected from raw bytes | ingestion-layer-spec.md:927 |  |
| ING-293 | RULE | Why before: rejecting a 3-hour video for size after transcription wastes cost | ingestion-layer-spec.md:928 |  |

### Ingestion — 8.3 Adapters

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-294 | RULE | Adapters are code modules, one per format, in an adapter registry; Gateway passes each file to the adapter registered for its detected type | ingestion-layer-spec.md:932 |  |
| ING-295 | RULE | Adapter input hop 2 `work_item`; output hop 3a `adapter_result` (`blocks[]` + `coverage`) or hop 3b `file_rejection` | ingestion-layer-spec.md:936-937 |  |
| CFG-056 | CONFIG | Each adapter declares its file types, limits, safety checks and coverage unit | ingestion-layer-spec.md:938 | Registry entry |
| ING-296 | RULE | Adapter runs its safety checks before parsing | ingestion-layer-spec.md:938 |  |
| ING-297 | RULE | Adapter keeps native content (images, clips) by reference, never converting it away | ingestion-layer-spec.md:938 |  |
| ING-298 | RULE | Adapter extracts hidden content and metadata and marks `visibility` rather than skipping them | ingestion-layer-spec.md:938 |  |
| ING-299 | RULE | Anything an adapter can't parse becomes an `unparsed` block with the original bytes | ingestion-layer-spec.md:938 | Flag `not_parsed` |
| ING-300 | RULE | Embedded files go back to the Gateway | ingestion-layer-spec.md:938 |  |
| SEC-040 | SEC | Adapter calls models only through the model gateway with the work item's `model_policy` | ingestion-layer-spec.md:938 |  |
| ING-301 | RULE | Adapter never rewords content | ingestion-layer-spec.md:938 |  |
| ING-302 | RULE | Adapter safety check fails -> reject the file with `unsafe_content` | ingestion-layer-spec.md:939 |  |
| ING-303 | RULE | Adapter parsing fails entirely -> reject the file with `unreadable` | ingestion-layer-spec.md:939 |  |
| ING-304 | RULE | Audio and Video: speaker labels anonymous (`SPEAKER_1`); identity only proposed as a `participant_id` from the meeting's participants when supplied | ingestion-layer-spec.md:943 |  |
| ING-305 | RULE | PDF: compares text layer with OCR of the rendered page | ingestion-layer-spec.md:944 |  |
| ING-306 | RULE | Image: keeps whole image as native content with all OCR text; AI description, if enabled, marked `derived` and compared with OCR | ingestion-layer-spec.md:945 |  |
| ING-307 | RULE | Video: produces `video_clip` parts for speech and `image` parts for key frames | ingestion-layer-spec.md:946 |  |

### Ingestion — 8.4 To-buffer

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-308 | RULE | To-buffer builds the LLM-ready buffer: turns every adapter result into typed parts in the common record format, checks nothing was missed, renders `llm_content` | ingestion-layer-spec.md:950 |  |
| ING-309 | RULE | To-buffer input hop 3a `adapter_result`; output hop 4 `file_record` with coverage checked, `llm_content` rendered, `guardrails: null`, empty `flags`, `original_key`/`record_key` `null` | ingestion-layer-spec.md:954-955 |  |
| ING-310 | CHECK | To-buffer coverage check: compares expected and covered; every gap needs an allowed reason; otherwise `coverage.complete: false` and gap listed | ingestion-layer-spec.md:956 |  |
| ING-311 | RULE | To-buffer orders parts by page or time | ingestion-layer-spec.md:957 |  |
| ING-312 | RULE | To-buffer splits text on natural boundaries (paragraph, speaker turn, message) | ingestion-layer-spec.md:957 |  |
| ING-313 | LIMIT | Text parts at most about 500 tokens, so no later classifier receives an oversized chunk | ingestion-layer-spec.md:957 |  |
| ING-314 | RULE | To-buffer keeps images and clips whole | ingestion-layer-spec.md:957 |  |
| ING-315 | RULE | To-buffer assigns stable part IDs | ingestion-layer-spec.md:957 |  |
| ING-316 | RULE | To-buffer never rewords content | ingestion-layer-spec.md:957 |  |
| ING-317 | RULE | To-buffer renders `llm_content` with the current template and records `render_version` | ingestion-layer-spec.md:957 |  |

### Ingestion — 8.5 Guardrails Service (buffer check)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-318 | RULE | Guardrails Service runs once, on the buffer from To-buffer, before anything reaches the context layer or any LLM there | ingestion-layer-spec.md:961 |  |
| ING-319 | RULE | It checks every part in its own form, including hidden content and metadata, and finalises `llm_content` | ingestion-layer-spec.md:961 |  |
| ING-320 | RULE | Input: hop 4 unguarded `file_record` plus header from `registered_package` | ingestion-layer-spec.md:965 |  |
| ING-321 | RULE | Output: hop 5 guarded `file_record` with `llm_content` finalised, plus vault writes and any blurred images; a failing file goes to Reject package as `file_rejection` | ingestion-layer-spec.md:966 |  |
| ING-322 | CHECK | Buffer validity: valid UTF-8 | ingestion-layer-spec.md:967 | Fail = `invalid_content` |
| ING-323 | CHECK | Buffer validity: not empty | ingestion-layer-spec.md:967 | Fail = `invalid_content` |
| ING-324 | CHECK | Buffer validity: under the maximum length | ingestion-layer-spec.md:967 | `max_chars` 2,000,000 in example |
| ING-325 | CHECK | Buffer validity: content volume fits the file size | ingestion-layer-spec.md:967 | `chars_per_kb` recorded; threshold not stated |
| ING-326 | CHECK | Prompt injection: instructions aimed at an AI, e.g. "ignore previous instructions" | ingestion-layer-spec.md:967 | Flag `injection_suspected` |
| ING-327 | CHECK | Jailbreak attempts: text written to make a model drop its rules, e.g. role-play framing | ingestion-layer-spec.md:967 | Flag `injection_suspected` |
| ING-328 | CHECK | Malicious payload: hidden characters (zero-width) | ingestion-layer-spec.md:967 | Flag `malicious_payload` |
| ING-329 | CHECK | Malicious payload: encoded instructions (base64, look-alike characters) | ingestion-layer-spec.md:967 | Flag `malicious_payload` |
| ING-330 | CHECK | Malicious payload: credentials | ingestion-layer-spec.md:967 | Flag `malicious_payload` |
| ING-331 | CHECK | Malicious payload: links to unknown domains | ingestion-layer-spec.md:967 | Implies a known-domain list |
| SEC-041 | CHECK | Personal data in text: names from the directory and from metadata participants, email addresses, phone numbers -> tokenised | ingestion-layer-spec.md:967 | Flag `pii_tokenised` |
| ING-332 | CHECK | Image vision check through the model gateway: instructions written in the picture, and unsafe content | ingestion-layer-spec.md:968 |  |
| SEC-042 | SEC | Personal data found by OCR in an image is blurred in a copy saved under `derived/`; `media.ref` points to that copy | ingestion-layer-spec.md:968 | Flag `pii_blurred` |
| ING-333 | RULE | Finalising: quarantined parts become stubs | ingestion-layer-spec.md:969 |  |
| ING-334 | RULE | Finalising: image item kept only if vision check ran and passed; otherwise only OCR text item remains | ingestion-layer-spec.md:969 |  |
| ING-335 | RULE | Finalising: text rendered again after tokenising | ingestion-layer-spec.md:969 |  |
| ING-336 | STATE | Guardrails verdicts: `pass`, `pass_with_quarantine` (some parts flagged), `reject` (`invalid_content`) | ingestion-layer-spec.md:970 |  |
| ING-337 | STATE | Verdict transition: no findings -> `pass` | ingestion-layer-spec.md:970 |  |
| ING-338 | STATE | Verdict transition: any part flagged injection/jailbreak/malicious -> `pass_with_quarantine` | ingestion-layer-spec.md:970-971 |  |
| ING-339 | STATE | Verdict transition: buffer invalid -> `reject`, file rejected with `invalid_content` | ingestion-layer-spec.md:971 |  |
| ING-340 | STATE | Part transition: unflagged -> quarantined when flagged `injection_suspected` or `malicious_payload` | ingestion-layer-spec.md:971 |  |
| ING-341 | RULE | Quarantined part is kept, never deleted (deleting would hide evidence and make the attack invisible) | ingestion-layer-spec.md:971 |  |
| ING-342 | STATE | Scanner unavailable -> hold the package and retry; never pass unchecked content | ingestion-layer-spec.md:971 | Package held state; retry limit not stated |
| CFG-057 | CONFIG | Guardrail rules and detectors (injection rules e.g. `instruction_to_ai`, local injection classifier, jailbreak rules, payload rules, PII patterns) | ingestion-layer-spec.md:744, 967 | Versioned as `guardrails@<ver>` |
| CFG-058 | CONFIG | Directory of names used for PII detection | ingestion-layer-spec.md:967 | "names from the directory" |

### Ingestion — 8.6 Upload to S3 and 8.7 Reject package

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-343 | RULE | Upload to S3 stores the finished package and tells the orchestrator | ingestion-layer-spec.md:975 |  |
| ING-344 | RULE | Upload input: guarded `file_record` per accepted file, blurred images, `registered_package`, all rejections; output hop 6 stored objects + manifest, hop 7 `package.ingested` | ingestion-layer-spec.md:979-980 |  |
| ING-345 | RULE | Upload waits until every file has a guarded record or a rejection | ingestion-layer-spec.md:981 | Join point |
| ING-346 | RULE | Upload writes originals, derived media and records first, manifest last | ingestion-layer-spec.md:981 |  |
| ING-347 | STATE | Package without a manifest is incomplete and gets retried | ingestion-layer-spec.md:981 |  |
| ING-348 | RULE | Upload sends the `package.ingested` event only after the manifest is written | ingestion-layer-spec.md:981 |  |
| ING-349 | RULE | Upload writes are idempotent per `package_id` and `artifact_id` | ingestion-layer-spec.md:981 |  |
| SEC-043 | SEC | Encryption and retention of stored package follow `classification` | ingestion-layer-spec.md:981 | Values not stated |
| ING-350 | RULE | Reject package tells the submitter what was refused and why | ingestion-layer-spec.md:985 |  |
| ING-351 | RULE | Reject package input: `file_rejection` from Gateway (hop 2), adapter (hop 3b) or Guardrails Service (hop 5) | ingestion-layer-spec.md:989 |  |
| ING-352 | RULE | Reject package output: hop 8 `rejection_report` to the submitter and one audit entry per rejected file | ingestion-layer-spec.md:990 |  |
| ING-353 | LIMIT | Rejected files deleted from staging after 7 days | ingestion-layer-spec.md:991 |  |
| SEC-044 | SEC | Files flagged as malware move to an isolated security bucket for review | ingestion-layer-spec.md:991 |  |
| ING-354 | COMP | Isolated security bucket for malware review | ingestion-layer-spec.md:991 |  |

### Ingestion — 9. What changed from the drawing

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-355 | RULE | Adapters instead of fixed lanes: drawing's video, audio, text boxes are example adapters; a new format is a new adapter | ingestion-layer-spec.md:995 |  |
| ING-356 | RULE | Parsed into typed parts, not converted to text; images and clips keep native form with text alongside | ingestion-layer-spec.md:996 |  |
| ING-357 | RULE | To-text becomes To-buffer | ingestion-layer-spec.md:997 |  |
| ING-358 | RULE | Checks at three points (Gateway shared, adapter format, Guardrails every part) | ingestion-layer-spec.md:998 |  |
| ING-359 | RULE | Guardrails Service stays where drawn: runs once, on the buffer, before any LLM | ingestion-layer-spec.md:999 |  |
| ING-360 | RULE | One model gateway for every model call in the layer, under the Gateway's policy | ingestion-layer-spec.md:1000 |  |
| ING-361 | RULE | No separate router box: Gateway's type detection picks the adapter | ingestion-layer-spec.md:1001 |  |

### Ingestion — 10. Open decisions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OPN-009 | OPEN | Transcription: local faster-whisper default with Gemini opt-in where consent allows, or Gemini default? | ingestion-layer-spec.md:1005 | Open |
| OPN-010 | OPEN | Vision check: small local vision model default with Gemini Flash opt-in (local weaker at hidden instructions). Confirm? | ingestion-layer-spec.md:1006 | Open |
| OPN-011 | OPEN | Personal data in images: blur what OCR finds (current default) or mark whole part restricted? | ingestion-layer-spec.md:1007 | Open |
| OPN-012 | OPEN | Limits: are section 3 adapter limits acceptable, or does the scenario need longer calls? | ingestion-layer-spec.md:1008 | Open |
| OPN-013 | OPEN | Personal data in text: tokenised in ingestion by the Guardrails Service | ingestion-layer-spec.md:1009 | Decided [x] |
| OPN-014 | OPEN | Check placement: shared checks in Gateway, format checks in adapters, buffer check in Guardrails Service | ingestion-layer-spec.md:1010 | Decided [x] |
| OPN-015 | OPEN | Content form: typed parts with native media, not text-only | ingestion-layer-spec.md:1011 | Decided [x] |

### Ingestion — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| ING-362 | CONFLICT | Who sets `package_id`: ingestion says the client sets it; architecture says the Gateway sets it | ingestion-layer-spec.md:48 | architecture-overview.md:1052 |
| ING-363 | CONFLICT | Who sets `case_id`: ingestion makes it optional (empty = new case created, creator unnamed) while S3 path needs it; architecture says Requirement Sources set it; context C1 says "a new `case_id` creates the case" | ingestion-layer-spec.md:49 | architecture-overview.md:1051; context-layer-spec.md:61 |
| ING-364 | CONFLICT | Manifest and event `status` may be `rejected`, but a fully rejected package produces no stored package or event (rejection report only); orchestrator would open a run on any `package.ingested` | ingestion-layer-spec.md:118, 226 | ingestion-layer-spec.md:101, 232; architecture-overview.md:72 (internal plus orchestrator) |

## Context


### Context — Layer as a whole

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-001 | RULE | Both hand-offs of the context layer go through the orchestrator: it starts the layer and it sends the tasks the layer returns | context-layer-spec.md:5 | Context layer never sends tasks to agents itself |
| OPN-016 | OPEN | How context is updated later (human answers, approved results) is a separate spec, not yet written | context-layer-spec.md:5 | `context.update` / `context.updated` deferred to update spec |
| CTX-002 | MSG | Input `context.run` from orchestrator, carrying the ingestion `package.ingested` event unchanged (received by C1) | context-layer-spec.md:11 | First-pass input |
| CTX-003 | MSG | Input `context.revise` in a revision round, scoped by the orchestrator | context-layer-spec.md:11 | Section 7 |
| CTX-004 | MSG | Output `context.completed` to orchestrator carrying a dispatch: one `agent_task` per need the case can't answer itself, usually for several agents at once | context-layer-spec.md:12 | Built by C6; orchestrator forwards tasks to multi-agent layer |
| CTX-005 | RULE | The Brain never writes evidence | context-layer-spec.md:13 | Layer-level rule |
| CTX-006 | RULE | Everything an agent receives as evidence is an exact part from ingestion | context-layer-spec.md:13 |  |
| CTX-007 | RULE | Everything the Brain writes is a label, a classification or a copied value, and code checks it before it is used | context-layer-spec.md:13 | Basis of C4/C5 checks |
| CTX-008 | MSG | Every message uses the ingestion envelope: `schema`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at`, `body` | context-layer-spec.md:15 | Examples show `body` only |

### Context — Boxes and memories

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-009 | COMP | C1 Case loader (rule-based) | context-layer-spec.md:25 | In: `context.run` (carrying `package.ingested`); Out: case record and parts in L1; `case.loaded` |
| CTX-010 | COMP | C2 Warm-up (rule-based) | context-layer-spec.md:26 | In: `case.loaded`, metadata, L6, past data; Out: case brief and seeded topics in L1; `case.warmed` |
| CTX-011 | COMP | C3 Prepare (rule-based) | context-layer-spec.md:27 | In: `case.warmed`, parts from L1, L6 rules; Out: window plan in L0 |
| CTX-012 | COMP | C4 Brain pass 1: extract (Brain, once per window) | context-layer-spec.md:28 | In: case brief, need catalogue, one window; Out: code-checked items for that window in L0 |
| CTX-013 | COMP | C5 Brain pass 2: organise (Brain, once per case) | context-layer-spec.md:29 | In: case brief, need catalogue, seeded topics, all items; Out: code-checked topics with quoted members and needs in L1 |
| CTX-014 | COMP | C6 Task builder (rule-based) | context-layer-spec.md:30 | In: topics, L6 directory, parts from L1, policy registry; Out: `context.completed` with dispatch record, one `agent_task` per open need an agent handles (with policies), open questions; task records in L1 |
| CTX-015 | COMP | L1 case memory: case record, parts, case brief, topics, tasks | context-layer-spec.md:34 | Written by C1, C2, C5, C6; read by C2, C3, C5, C6 |
| CTX-016 | COMP | L0 working memory: window plan, pass 1 items, progress | context-layer-spec.md:35 | Written by C3, C4; read by C4, C5 |
| CFG-059 | COMP | L6 procedural memory: playbook, need catalogue, glossary, agent directory, signal rules, limits | context-layer-spec.md:36 | Read by every box |
| SEC-045 | SEC | L6 is written by releases only | context-layer-spec.md:36 | No box writes L6 |
| CTX-017 | COMP | Past data (L2): approved results of earlier cases | context-layer-spec.md:37 | Read by C2 only, by exact keys |
| SEC-046 | SEC | Past data (L2) is not written by this path; C2 reads it read-only | context-layer-spec.md:37 |  |
| CTX-018 | COMP | Policy registry: the org's policies, versioned, owned by the policy teams | context-layer-spec.md:38 | Read by C2 (index) and C6 (full text) |
| SEC-047 | SEC | Policy registry is never written by this layer; C2 and C6 read it read-only | context-layer-spec.md:38 | Owned by policy teams |

### Context — C1 Case loader

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-019 | RULE | C1 is rule-based; the Brain is not involved | context-layer-spec.md:46 |  |
| CTX-020 | MSG | `package.ingested` event fields: `event`, `case_id`, `package_id`, `status`, `manifest_key`, `occurred_at` | context-layer-spec.md:L50-L58 | Carried exactly as ingestion produced it |
| CTX-021 | RULE | C1 reads the manifest at `manifest_key`, then each accepted file's record from S3 | context-layer-spec.md:61 | Records at each file's `record_key` |
| CTX-022 | RULE | C1 writes the case record and every part to L1 unchanged | context-layer-spec.md:61 |  |
| CTX-023 | RULE | A new `case_id` creates the case; an existing `case_id` is extended | context-layer-spec.md:61 |  |
| CTX-024 | RULE | Parts already stored (same `part_id`) are skipped | context-layer-spec.md:61 | Idempotent load |
| CTX-025 | MSG | `case.loaded` fields: `event`, `case_id`, `package_id`, `new_case`, `parts_added`, `parts_quarantined`, `files[]` | context-layer-spec.md:L65-L74 | Emitted after L1 writes |

### Context — C2 Warm-up

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-026 | RULE | C2 is rule-based and collects what is already known before the Brain reads anything | context-layer-spec.md:79 |  |
| CTX-027 | RULE | C2 reads metadata and file list from the L1 case record (from manifest header) by `case_id` | context-layer-spec.md:85 |  |
| CFG-060 | CONFIG | C2 reads the playbook and brief size limit from L6 keyed by `case_type` | context-layer-spec.md:86 |  |
| CFG-061 | CONFIG | C2 reads the glossary from L6 keyed by `product_area` | context-layer-spec.md:87 |  |
| CTX-028 | RULE | C2 reads the policy index from the policy registry keyed by `case_type`, `product_area`, `region`, `account_id` | context-layer-spec.md:88 |  |
| CTX-029 | RULE | C2 reads history from past data (L2) keyed by `account_id`, `participant_id`s, `product_area` | context-layer-spec.md:89 | Exact keys only |
| CTX-030 | RULE | Case brief is capped at the L6 brief size limit: keep the most recent history items and count the rest | context-layer-spec.md:91 |  |
| CTX-031 | RULE | `known_terms` filled from the L6 glossary for the product area and from terms approved in earlier cases | context-layer-spec.md:91 | Two lists: `from_glossary`, `from_history` |
| CTX-032 | RULE | Brief carries a policy index: ID, version, kind and title of every policy in scope for the case | context-layer-spec.md:91 | Index only, no full text |
| CTX-033 | RULE | Open questions and approved requirements from history become seeded topics with status `carried_over` | context-layer-spec.md:91 |  |
| CTX-034 | OUT | Case brief and seeded topics written to L1, then `case.warmed` emitted | context-layer-spec.md:93 |  |
| CTX-035 | MSG | Case brief header fields: `case_id`, `playbook` (versioned id), `account` {`account_id`, `company`, `industry`, `region`}, `product_area` | context-layer-spec.md:L96-L100 |  |
| CTX-036 | MSG | Case brief `participants[]`: `participant_id`, `name`, `org`, `side`, `role`, `past_cases` | context-layer-spec.md:L101-L104 |  |
| SEC-048 | SEC | Participant names in the brief are PII tokens (`<PERSON:p_…>`), not real names | context-layer-spec.md:102 | Tokenised by ingestion |
| CTX-037 | MSG | Case brief `meetings[]`: `meeting_id`, `file`, `sequence`, `speaker_proposals` (speaker label to participant with confidence) | context-layer-spec.md:L105-L108 |  |
| CTX-038 | MSG | Case brief `files[]`: `file`, `kind`, `duration` (audio), `parts` (count) | context-layer-spec.md:L109-L115 | Kinds seen: audio, text, pdf, chat, image |
| CTX-039 | MSG | Case brief `known_terms` {`from_glossary`, `from_history`} | context-layer-spec.md:L116-L119 |  |
| CTX-040 | MSG | Case brief `history` {`previous_cases`, `approved_requirements`, `decisions`, `open_questions`} | context-layer-spec.md:120 |  |
| CTX-041 | MSG | Case brief `policy_index[]`: `policy_id`, `version`, `kind`, `title` | context-layer-spec.md:L121-L124 | Kinds seen: security, commercial |
| CTX-042 | MSG | Case brief `seeded_topics[]` and `notes[]` | context-layer-spec.md:L125-L126 | e.g. note "First case for this account" |
| CTX-043 | MSG | `case.warmed` fields: `event`, `case_id`, `seeded_topics` (count) | context-layer-spec.md:131 |  |

### Context — C3 Prepare

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-044 | RULE | C3 is rule-based; cuts the case into windows the Brain can read and does the cheap work first | context-layer-spec.md:136 |  |
| CFG-062 | CONFIG | C3 reads from L6: signal rules, filler rules, and window settings (maximum window size; number of previous-window parts repeated as context) | context-layer-spec.md:138 |  |
| CTX-045 | RULE | Duplicates: parts with the same normalised text keep one copy; the others are marked `duplicate_of` | context-layer-spec.md:142 | e.g. quoted email replies, forwarded messages |
| CTX-046 | RULE | Filler: parts matching filler rules are marked `noise` and not sent to the Brain | context-layer-spec.md:143 | e.g. "can you hear me", signatures, legal footers |
| CTX-047 | RULE | Signals: exact patterns attached to parts as hints (Jira key, past reference, term in neither `known_terms` list) | context-layer-spec.md:144 | Hints only |
| CTX-048 | RULE | Windows: remaining parts cut into windows per file, in playbook order (calls first) | context-layer-spec.md:145 |  |
| CTX-049 | RULE | Each window lists its own parts and the context parts it borrows from the previous window | context-layer-spec.md:145 |  |
| SEC-049 | RULE | Quarantined parts never enter a window | context-layer-spec.md:147 | Never reach the Brain |
| CTX-050 | OUT | Window plan written to L0: `case_id`, `windows[]` {`window_id`, `file`, `part_ids`, `context_part_ids`}, `window_count` | context-layer-spec.md:L151-L162 |  |
| CTX-051 | OUT | Window plan `excluded`: `duplicates[]` {`part_id`, `duplicate_of`}, `noise[]` {`part_id`, `rule`}, `quarantined[]` (part IDs) | context-layer-spec.md:L163-L167 |  |
| CTX-052 | OUT | Window plan `signals[]`: `part_id`, `type`, `value`, `rule` | context-layer-spec.md:L168-L174 |  |
| CFG-063 | CONFIG | Signal types: `entity_id`, `past_reference`, `unknown_term`; produced by rules `jira_key`, `as_we_agreed`, `not_in_known_terms` | context-layer-spec.md:L169-L173 |  |

### Context — C4 Brain pass 1 extract

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-053 | RULE | Brain pass 1 runs once per window; windows can run in parallel | context-layer-spec.md:182 |  |
| CTX-054 | RULE | Pass 1 finds the statements that matter in its window and says what information each is missing | context-layer-spec.md:182 |  |
| CTX-055 | MSG | C4 input `case_brief`: from C2, including policy index so the Brain notices statements touching a policy | context-layer-spec.md:188 |  |
| CTX-056 | MSG | C4 input `kinds` (from L6) | context-layer-spec.md:189 |  |
| CTX-057 | MSG | C4 input `need_catalogue` (from L6): each need's name, description, copied values it requires | context-layer-spec.md:190 |  |
| CTX-058 | RULE | The need catalogue shown to the Brain contains no agent names | context-layer-spec.md:190 | Routing stays in C6 |
| CTX-059 | MSG | C4 input `window`: `window_id`, `file`, `context_parts[]`, `parts[]` {`part_id`, `signals[]`, `llm_content`} | context-layer-spec.md:191 | Own parts and context parts as `llm_content` with signals |
| CTX-060 | MSG | C4 input envelope for a call: `case_brief`, `kinds`, `need_catalogue`, `window` | context-layer-spec.md:L193-L220 | 2P Request shape for one window call |
| CFG-064 | CONFIG | Kinds list: `need`, `constraint`, `decision`, `commitment`, `question`, `context`, `noise` | context-layer-spec.md:189 | L6 |
| CFG-065 | CONFIG | Need catalogue entry format: `need`, `description`, `copied_inputs[]` | context-layer-spec.md:L197-L208 | L6 |
| CFG-066 | CONFIG | Need `system_state`: names something in a live system whose current state decides whether the statement is right; copied input `entity_id` | context-layer-spec.md:198 |  |
| CFG-067 | CONFIG | Need `prior_decision`: refers to something decided before that must be found and checked; copied input `reference` | context-layer-spec.md:200 |  |
| CFG-068 | CONFIG | Need `unknown_term`: term not in the brief's known terms (glossary plus terms approved earlier); copied input `term` | context-layer-spec.md:202 |  |
| CFG-069 | CONFIG | Need `external_fact`: claim about a standard, regulation, vendor or product outside the company; copied input `subject` | context-layer-spec.md:204 |  |
| CFG-070 | CONFIG | Need `confirmation`: only a person can decide it (scope, priority, or a security choice); no copied inputs | context-layer-spec.md:206 |  |
| CTX-061 | RULE | Window parts are given to the Brain as their ingested `llm_content` (part tag with id, kind, source, at, proposed speaker) | context-layer-spec.md:L215-L217 | Unchanged from ingestion |
| CTX-062 | RULE | Output carries one result per own part of the window, so coverage can be checked | context-layer-spec.md:225 |  |
| CTX-063 | MSG | C4 output `part_results[]`: every own part with `part_id`, `kind`, `item_ids` (empty for `context` and `noise`) | context-layer-spec.md:229 | Also `window_id` at top level |
| CTX-064 | RULE | Pass 1 reasoning mode `structured`, only for items that raise a need; numbered thoughts each with `refs` (part IDs) | context-layer-spec.md:230 | Items with no need carry no reasoning |
| CTX-065 | LIMIT | Pass 1 reasoning budget: 300 tokens per window | context-layer-spec.md:230 |  |
| CTX-066 | RULE | Pass 1 reasoning is checked and stored like every `structured` step's reasoning (multi-agent spec 4.3) and is never evidence | context-layer-spec.md:230 |  |
| CTX-067 | MSG | C4 output `items[]`: `item_id`, `part_ids`, `quote` (exact words), `kind`, `need` (catalogue or `null`), `inputs` (copied values), `confidence`, `reasoning_steps` (only on need items) | context-layer-spec.md:231 | Item ID format `w01-i06` |
| CTX-068 | CHECK | Every own part of the window appears once in `part_results` | context-layer-spec.md:255 | Fail: window retried once, then flagged for review |
| CTX-069 | CHECK | Each `quote` occurs word for word in one of the item's parts | context-layer-spec.md:256 | Fail: item dropped and logged |
| CTX-070 | CHECK | Each copied value in `inputs` occurs word for word in the item's parts | context-layer-spec.md:257 | Fail: item dropped and logged |
| CTX-071 | CHECK | `need` is in the catalogue and `kind` is in the kinds list | context-layer-spec.md:258 | Fail: item dropped and logged |
| CTX-072 | CHECK | Item `part_ids` belong to this window's own parts | context-layer-spec.md:259 | Fail: item dropped and logged |
| CTX-073 | CHECK | Every reasoning `ref` is a part of the window | context-layer-spec.md:260 | Fail: call repaired once, then window retried |
| CTX-074 | CHECK | Quoted words in a reasoning thought occur in its refs | context-layer-spec.md:260 | Fail: call repaired once, then window retried |
| CTX-075 | CHECK | Every item that raises a need names at least one reasoning step about its own part | context-layer-spec.md:260 | Fail: call repaired once, then window retried |
| CTX-076 | RULE | C4 checks run before anything is saved; only valid items are saved to L0 | context-layer-spec.md:L251-L262 |  |
| OBS-073 | OBS | Items dropped by C4 checks are logged | context-layer-spec.md:L256-L259 | "dropped and logged" |

### Context — C5 Brain pass 2 organise

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-077 | RULE | Brain pass 2 runs once per case, on items rather than text (a large case fits one pass) | context-layer-spec.md:292 |  |
| CTX-078 | MSG | C5 input: `case_brief`, `need_catalogue` (as in C4), `seeded_topics` (from C2), `items` (every valid pass 1 item with quote, not full part text) | context-layer-spec.md:L296-L301 | Item fields sent: `item_id`, `quote`, `kind`, `need`, `inputs` |
| CTX-079 | RULE | C5 groups items about the same subject into topics | context-layer-spec.md:322 |  |
| CTX-080 | RULE | C5 keeps a need only if the case doesn't answer it itself | context-layer-spec.md:322 | Else `resolved_in_case` |
| CTX-081 | RULE | C5 marks statements that contradict each other | context-layer-spec.md:322 | `conflicts[]` |
| CTX-082 | RULE | A topic is defined by its members' quotes; its label is only a name for people | context-layer-spec.md:324 |  |
| CTX-083 | RULE | A topic carries every open need it has, so one topic can send work to several agents | context-layer-spec.md:324 |  |
| CTX-084 | MSG | Topic `topic_id`: stable within the case | context-layer-spec.md:328 | Format e.g. `T4` |
| CTX-085 | RULE | Topic `label` is never shown to an agent as fact and never saved to past data | context-layer-spec.md:329 |  |
| CTX-086 | MSG | Topic `members[]`: `item_id` and its `quote`, copied from the item | context-layer-spec.md:330 |  |
| CTX-087 | MSG | Topic `needs[]`: `need_id`, `need`, copied `inputs`, `from_item`, optional `after` (need_id on this or another topic answered first) | context-layer-spec.md:331 | need_id format `T7-n2` |
| CTX-088 | MSG | Topic `conflicts[]`: pairs of member items (`between`) with a one-line `note` | context-layer-spec.md:332 |  |
| CTX-089 | MSG | Topic `confidence` 0 to 1 | context-layer-spec.md:334 |  |
| CTX-090 | MSG | Topic `reasoning_steps`: thoughts behind grouping, each need, each conflict, each `resolved_in_case`, item IDs as refs | context-layer-spec.md:335 |  |
| CTX-091 | LIMIT | Pass 2 reasoning mode `structured`, 1,500 tokens | context-layer-spec.md:335 |  |
| CTX-092 | MSG | C5 output top-level `topics[]` and `noise_item_ids[]` | context-layer-spec.md:L338-L371 |  |
| CTX-093 | STATE | Topic status `open` | context-layer-spec.md:333 |  |
| CTX-094 | STATE | Topic status `resolved_in_case`, with `resolved_by` (item ID and its quote) | context-layer-spec.md:333 |  |
| CTX-095 | STATE | Topic status `carried_over` (seeded from earlier cases by C2) | context-layer-spec.md:333 |  |
| CTX-096 | CHECK | Every item belongs to exactly one topic, or is listed in `noise_item_ids` | context-layer-spec.md:378 | Fail: call retried once, then unplaced items become their own topics |
| CTX-097 | CHECK | Each member's `quote` equals the item's quote | context-layer-spec.md:379 | Fail: member removed |
| CTX-098 | CHECK | Each need's `inputs` equal the `from_item`'s inputs | context-layer-spec.md:380 | Fail: need removed and logged |
| CTX-099 | CHECK | `resolved_by` names a member item, and its quote occurs in that item's part | context-layer-spec.md:381 | Fail: status set back to `open` |
| CTX-100 | STATE | Topic `resolved_in_case` → `open` when the `resolved_by` check fails | context-layer-spec.md:381 | Set by code |
| CTX-101 | CHECK | `conflicts` name member items only | context-layer-spec.md:382 | Fail: conflict removed |
| CTX-102 | CHECK | `after` names an existing `need_id`, and `after` links never form a loop | context-layer-spec.md:383 | Fail: `after` removed and logged |
| CTX-103 | CHECK | Every pass 2 reasoning `ref` is an item ID | context-layer-spec.md:384 | Fail: call repaired once, then retried |
| CTX-104 | CHECK | Every topic, need and conflict names at least one reasoning step | context-layer-spec.md:384 | Fail: call repaired once, then retried |
| CTX-105 | RULE | Topics are saved to L1 (after checks) | context-layer-spec.md:386 |  |
| CTX-106 | RULE | Pass 1 items are saved to L1 together with the topics | context-layer-spec.md:386 |  |
| CTX-107 | RULE | L0 is cleared once C5's topics are saved | context-layer-spec.md:386 |  |
| OBS-074 | OBS | Needs and `after` links removed by C5 checks are logged | context-layer-spec.md:L380-L383 |  |

### Context — C6 Task builder and dispatch

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-108 | RULE | C6 turns every open need of every topic into its own `agent_task` | context-layer-spec.md:390 | One case usually triggers several agents; one topic can trigger more than one |
| CTX-109 | RULE | C6 is rule-based: everything comes from the topics, L6 and L1 | context-layer-spec.md:390 | No Brain |
| CTX-110 | RULE | C6 input: topics from L1, agent directory from L6, parts from L1 (plus policy registry for policies) | context-layer-spec.md:392 |  |
| CFG-071 | RULE | Agent directory maps each need to exactly one agent | context-layer-spec.md:396 |  |
| CTX-111 | RULE | A `confirmation` need, or a need no agent handles, becomes an open question in the dispatch's `open_questions` instead of a task | context-layer-spec.md:396 |  |
| UI-040 | UI | Open questions are answered by the reviewer after consolidation | context-layer-spec.md:396 |  |
| CTX-112 | RULE | No person is asked anything during the context layer or the multi-agent layer | context-layer-spec.md:396 |  |
| CTX-113 | RULE | Task question is filled from the need's L6 question template with the copied inputs; no Brain wording is used | context-layer-spec.md:397 | Becomes `inputs.question` |
| CTX-114 | RULE | Evidence selected from the members' parts within the directory's limits | context-layer-spec.md:398 | `evidence_limits` |
| CTX-115 | RULE | Evidence: one part for each distinct statement; near-identical parts dropped | context-layer-spec.md:399 |  |
| CTX-116 | RULE | Evidence: both sides of every conflict included | context-layer-spec.md:400 |  |
| CTX-117 | RULE | Evidence: the latest statement when a speaker changed what they said | context-layer-spec.md:401 |  |
| CTX-118 | RULE | Evidence: the previous part included as `context` when a part doesn't make sense alone | context-layer-spec.md:402 |  |
| CTX-119 | RULE | Member parts not selected are listed by ID in `more_evidence` | context-layer-spec.md:403 |  |
| CTX-120 | RULE | Policies attached as `policies[]`: brief policy-index entries whose scope matches the task's topic and need, with full text read from the policy registry | context-layer-spec.md:404 |  |
| SEC-050 | RULE | Never attach the whole policy registry to a task, only in-scope policies | context-layer-spec.md:404 |  |
| CTX-121 | RULE | The agent has its policies in its context before it starts | context-layer-spec.md:404 |  |
| CTX-122 | RULE | Tasks run in parallel by default | context-layer-spec.md:405 |  |
| CTX-123 | RULE | A need with `after` becomes a task that `depends_on` the task for that earlier need and waits until it reports back | context-layer-spec.md:405 |  |
| CTX-124 | RULE | C6 records the dispatch, every task and every open question in L1, then returns them all to the orchestrator in one `context.completed` event | context-layer-spec.md:406 |  |
| CTX-125 | STATE | Task built as `ready` (orchestrator can send it now) | context-layer-spec.md:432 | Set by C6 |
| CTX-126 | STATE | Task built as `waiting` (orchestrator holds it until every task in `depends_on` is final) | context-layer-spec.md:432 | Set by C6 |
| CTX-127 | STATE | Task `waiting` → sent by orchestrator once the tasks it depends on are final/report back | context-layer-spec.md:406 | Transition owned by orchestrator |
| CTX-128 | RULE | The context layer decides what must be done; the orchestrator decides when each task is sent | context-layer-spec.md:406 |  |
| CTX-129 | OUT | Output: a `dispatch` record listing every task and open question for the case, and one `agent_task` per task, in `context.completed` | context-layer-spec.md:408 |  |
| CFG-072 | CONFIG | Routing: `system_state` → `live_system_verifier` | context-layer-spec.md:414 | Agent directory |
| CFG-073 | CONFIG | Routing: `unknown_term` → `external_research` | context-layer-spec.md:415 | Agent directory |
| CFG-074 | CONFIG | Routing: `prior_decision` → `precedent` | context-layer-spec.md:417 | Agent directory |
| CFG-075 | CONFIG | Routing: `confirmation` → no agent; open question for the reviewer at review after consolidation | context-layer-spec.md:418 |  |
| UI-041 | UI | A reader can see from the dispatch alone which statement in the case caused which agent to run (what triggered it, what to find out, why that agent) | context-layer-spec.md:420 |  |
| CTX-130 | RULE | Nothing in the dispatch is new Brain wording: label = topic name, quote and inputs copied from the item, `why` filled from the need description in L6 | context-layer-spec.md:420 |  |
| CTX-131 | MSG | Dispatch task line: `task_id`, `topic_id`, `need_id` | context-layer-spec.md:424 |  |
| CTX-132 | MSG | Dispatch task line: `topic_label` (topic name for people, not evidence) | context-layer-spec.md:425 |  |
| CTX-133 | MSG | Dispatch task line: `triggered_by` {`item_id`, `part_id`, exact `quote`} | context-layer-spec.md:426 |  |
| CTX-134 | MSG | Dispatch task line: `need` and `inputs` (copied values) | context-layer-spec.md:L427-L428 |  |
| CTX-135 | MSG | Dispatch task line: `why`, filled from the need's L6 description plus any conflict or dependency on the topic | context-layer-spec.md:429 |  |
| CTX-136 | MSG | Dispatch task line: `agent` (from directory) and `evidence_part_ids` | context-layer-spec.md:L430-L431 |  |
| CTX-137 | MSG | Dispatch task line: `depends_on` and `status` (`ready` or `waiting`) | context-layer-spec.md:432 |  |
| CTX-138 | MSG | Dispatch record top level: `dispatch_id`, `case_id`, `created_at`, `tasks[]`, `open_questions[]`, `summary` | context-layer-spec.md:L436-L487 | ID formats `dsp-<case>-NN`, `task-<case>-<live/research/past>-NNNN` |
| CTX-139 | MSG | Dispatch `open_questions[]` entry: `question_id` (= need_id), `topic_id`, `topic_label`, `triggered_by`, `why` | context-layer-spec.md:L481-L485 |  |
| CTX-140 | MSG | Dispatch `summary`: `tasks`, `topics`, `agents[]`, `ready`, `waiting`, `open_questions` (counts) | context-layer-spec.md:486 |  |

### Context — agent_task format

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-141 | RULE | Every `agent_task` has the same fields | context-layer-spec.md:490 |  |
| CTX-142 | MSG | `agent_task`: `task_id`, `topic_id`, `dispatch_id` | context-layer-spec.md:494 |  |
| CTX-143 | MSG | `agent_task.depends_on`: task IDs that must report back before the orchestrator sends this one (empty for most) | context-layer-spec.md:495 |  |
| CTX-144 | MSG | `agent_task.need` and `agent` (from the directory) | context-layer-spec.md:496 |  |
| CTX-145 | MSG | `agent_task.inputs`: copied values plus `question` filled from the template | context-layer-spec.md:497 |  |
| CTX-146 | MSG | `agent_task.evidence[]`: `part_id`, `role` (`evidence` or `context`), the part's `llm_content` exactly as ingested | context-layer-spec.md:498 |  |
| CTX-147 | MSG | `agent_task.more_evidence`: `count` and `part_ids` of member parts not included | context-layer-spec.md:499 |  |
| CTX-148 | MSG | `agent_task.policies[]`: `policy_id`, `version`, `kind`, `title`, `statement`, `check` (full text from registry) | context-layer-spec.md:500 | `check` e.g. `{ "type": "text" }` |
| CTX-149 | MSG | `agent_task.tools` and `budget` (from directory): what the agent may use, and `max_evidence_parts` | context-layer-spec.md:501 |  |
| CTX-150 | MSG | `agent_task.reply_schema`: format the agent must answer in, one verdict per evidence part | context-layer-spec.md:502 |  |
| CTX-151 | RULE | `policies[]` is empty when no policy in the index is in scope for the task | context-layer-spec.md:989 | 2P T7 tasks carry `policies: []` (also line 1042) |
| CTX-152 | RULE | `more_evidence` is `{count: 0, part_ids: []}` when every member part was included | context-layer-spec.md:988 | 2P Field always present |
| CFG-076 | CONFIG | Tools for `live_system_verifier` tasks: `live_system.read`, `case.search` | context-layer-spec.md:534 |  |
| CFG-077 | CONFIG | Tools for `external_research` tasks: `public_sources.search`, `public_sources.fetch`, `case.search` | context-layer-spec.md:990 |  |
| CFG-078 | CONFIG | Tools for `precedent` tasks: `past_data.search`, `case.search` | context-layer-spec.md:1015 |  |
| CFG-079 | LIMIT | Evidence budget `max_evidence_parts`: `live_system_verifier` 4 | context-layer-spec.md:535 | Directory `evidence_limits.max_parts` 4 |
| CFG-080 | LIMIT | Evidence budget `max_evidence_parts`: `external_research` 2 | context-layer-spec.md:991 |  |
| CFG-081 | LIMIT | Evidence budget `max_evidence_parts`: `precedent` 3 | context-layer-spec.md:1016 |  |
| CFG-082 | CONFIG | Reply schema `reqagent.agent.verdicts/1.0` for `live_system_verifier` and `precedent` | context-layer-spec.md:536 | Also 1017, 1045 |
| CFG-083 | CONFIG | Reply schema `reqagent.agent.term_meaning/1.0` for `external_research` | context-layer-spec.md:992 |  |
| CFG-084 | CONFIG | Question template `system_state`: "Check {entity_id}. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related." | context-layer-spec.md:623 |  |
| CFG-085 | CONFIG | Question template `unknown_term`: "What does '{term}' mean in this case? Answer only from sources you cite." | context-layer-spec.md:544 |  |
| CFG-086 | CONFIG | Question template `prior_decision`: "Find the earlier decision this statement refers to, and say whether it matches the evidence statements." | context-layer-spec.md:545 |  |

### Context — L1 case memory

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-153 | RULE | L1 is durable case memory for the life of the case | context-layer-spec.md:552 |  |
| CTX-154 | MSG | L1 write `put_case` (C1): `case_id`, `status`, `created_from`, `classification`, `metadata`, `packages[]`, `l6_version` | context-layer-spec.md:558 |  |
| CTX-155 | MSG | L1 write `put_parts` (C1): parts exactly as ingested plus `package_id` and `index` {`keyword`, `vector`, `index_version`} | context-layer-spec.md:559 | Keyword and vector index per part |
| CTX-156 | MSG | L1 write `put_brief` (C2): the case brief | context-layer-spec.md:560 |  |
| CTX-157 | MSG | L1 write `put_topics` (C2 seeded, C5): topics as in C5, and their items | context-layer-spec.md:561 |  |
| CTX-158 | MSG | L1 write `put_task` (C6): `task_id`, `topic_id`, `need`, `agent`, evidence `part_ids`, `status`, `attempts`, `sent_at` | context-layer-spec.md:562 |  |
| CTX-159 | MSG | L1 read `get_case` (C2): the case record | context-layer-spec.md:568 |  |
| CTX-160 | MSG | L1 read `get_parts(ids)` or `get_parts(file, from, to)` (C3, C6): parts with their `llm_content` | context-layer-spec.md:569 |  |
| CTX-161 | MSG | L1 read `search(query, k)` (C6, and agents through `case.search`): best-matching parts | context-layer-spec.md:570 |  |
| SEC-051 | SEC | L1 `search` never returns quarantined parts | context-layer-spec.md:570 |  |
| CTX-162 | MSG | L1 reads `get_brief`, `get_topics` (C3, C5, C6) | context-layer-spec.md:571 |  |
| CTX-163 | MSG | `get_parts` request {`op`, `case_id`, `part_ids`} → {`parts[]`: `part_id`, `kind`, `source`, `text`, `llm_content`} | context-layer-spec.md:L574-L580 |  |

### Context — L0 working memory

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-164 | RULE | L0 is checkpointed so a crash resumes where it stopped | context-layer-spec.md:585 |  |
| CTX-165 | RULE | L0 is cleared when C5's topics are saved | context-layer-spec.md:585 |  |
| CTX-166 | RULE | L0 inputs: window plan from C3, each window's checked items from C4 | context-layer-spec.md:587 |  |
| CTX-167 | RULE | L0 outputs: window plan to C4, all items to C5, progress to the operator | context-layer-spec.md:589 |  |
| OBS-075 | OBS | L0 progress record: `case_id`, `stage`, `windows` {`total`, `done`, `failed`}, `items` {`count`, `dropped_by_checks`}, `checkpoint_at` | context-layer-spec.md:L593-L598 | Shown to operator |
| CTX-168 | STATE | L0 stage `pass_1` | context-layer-spec.md:594 | Only stage value named |
| UI-042 | UI | Operator can see context-layer progress (windows done/failed, items dropped) from L0 | context-layer-spec.md:589 |  |

### Context — L6 procedural and settings

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CFG-087 | RULE | L6 is configuration written by people and loaded at start | context-layer-spec.md:603 |  |
| CFG-088 | RULE | L6 is never written by this path | context-layer-spec.md:603 |  |
| CFG-089 | RULE | L6 must exist before the first case | context-layer-spec.md:603 | Filled before go-live (line 694) |
| CFG-090 | RULE | Agent directory holds one definition per agent (multi-agent spec 3); C6 reads a view keyed by need, one entry per need | context-layer-spec.md:603 |  |
| CFG-091 | CONFIG | L6 input is a release bundle with a version | context-layer-spec.md:605 |  |
| CFG-092 | CONFIG | Playbook (e.g. `calls_to_brd_erd@1.0.0`): file reading order, window size; used by C2, C3 | context-layer-spec.md:611 |  |
| CFG-093 | CONFIG | Brief size limit (C2): maximum size of the case brief | context-layer-spec.md:612 |  |
| CFG-094 | CONFIG | Glossary (e.g. `genai_dlp@1.0.0`): product area's terms and their meanings; used by C2 | context-layer-spec.md:613 |  |
| CFG-095 | CONFIG | Filler and signal rules (C3): `filler.audio_check`, `jira_key` = `[A-Z]+-[0-9]+`, `as_we_agreed` | context-layer-spec.md:614 |  |
| CFG-096 | CONFIG | Kinds and need catalogue (C4, C5) | context-layer-spec.md:615 |  |
| CFG-097 | CONFIG | Agent directory view entry: `need`, `handled_by`, `copied_inputs`, `question_template`, `evidence_limits` {`max_parts`}, `tools` | context-layer-spec.md:L618-L627 | Used by C6 |
| CFG-098 | CONFIG | Glossary entry format: `glossary` (versioned id), `product_area`, `terms[]` {`term`, `meaning`} | context-layer-spec.md:L631-L643 | Read by C2 by `product_area` |
| CFG-099 | CONFIG | Glossary seed terms for GenAI DLP: DLP, GenAI tool, source code upload, block, warn, Jira (with meanings) | context-layer-spec.md:L636-L641 |  |
| CFG-100 | RULE | Flow-shaping values live in L6 so they can change without changing any box | context-layer-spec.md:666 |  |
| CFG-101 | LIMIT | Brief size limit `brief_max_items` = 40 (C2: how much history the brief keeps) | context-layer-spec.md:670 | Value at line 836 |
| CFG-102 | LIMIT | Window size `window_max_parts` = 50 (C3) | context-layer-spec.md:671 | Value at line 836 |
| CFG-103 | LIMIT | Window context overlap `window_context_parts` = 5 (C3) | context-layer-spec.md:671 | Value at line 836 |
| CFG-104 | LIMIT | Confidence threshold `confidence_threshold` = 0.6 (C4) | context-layer-spec.md:672 | Value at line 836 |
| CTX-169 | RULE | Below the confidence threshold an item gets need `unknown_term` or `confirmation` instead of no need, so uncertainty always reaches an agent or a person | context-layer-spec.md:672 |  |
| CFG-105 | LIMIT | Evidence limits per need (C6): how many evidence parts a task carries | context-layer-spec.md:673 | Values per agent 4/2/3 |

### Context — Past data (L2) read only

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-052 | RULE | On this path past data is only read, by C2, by exact keys | context-layer-spec.md:648 |  |
| CTX-170 | RULE | Searching past data for similar requirements is the Precedent Agent's job, not the context layer's | context-layer-spec.md:648 |  |
| OPN-017 | OPEN | Writing past data belongs to the later update spec | context-layer-spec.md:648 | Not specified here |
| CTX-171 | MSG | Past data lookup input: `account_id`, `participant_ids`, `product_area` | context-layer-spec.md:653 |  |
| CTX-172 | MSG | Past data lookup output: `previous_cases`, `approved_requirements`, `decisions`, `open_questions`, `known_terms`, `participant_profiles` | context-layer-spec.md:659 | Empty lists on first case |
| CTX-173 | RULE | On later cases past data lists hold approved records each citing source part IDs; C2 copies them into brief `history` and `known_terms.from_history` | context-layer-spec.md:662 |  |

### Context — First run

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-174 | RULE | The layer's input and output have the same format on every run, including the first | context-layer-spec.md:679 |  |
| CTX-175 | RULE | `context.run` is the only message the layer receives (first pass); its own memories are empty except L6 on first run | context-layer-spec.md:687 |  |
| CTX-176 | RULE | C1 reads `manifest.json` at the event's `manifest_key` | context-layer-spec.md:692 |  |
| CTX-177 | RULE | C1 reads one record per accepted file, with its parts, at each file's `record_key` | context-layer-spec.md:693 |  |
| CTX-178 | RULE | `context.run` wraps `package.ingested` unchanged; no content is copied into it, it only points to the manifest | context-layer-spec.md:698 |  |
| CTX-179 | MSG | `context.run` envelope: `schema` `reqagent.orch.context_run/1.0`, `produced_by` `orchestrator@1.0.0` | context-layer-spec.md:L702-L708 |  |
| CTX-180 | MSG | `context.run` body: `command`, `run_id`, `case_id`, `event` (the `package.ingested` event), `deadline` | context-layer-spec.md:L709-L722 | run_id format `run-<case>-NN` |
| CTX-181 | RULE | Manifest header `metadata` is what C2 builds the brief from on the first run | context-layer-spec.md:726 |  |
| CTX-182 | MSG | Manifest top level: `package_id`, `case_id`, `status`, `header`, `counts`, `files[]`, `storage`, `ingested_at`, `pipeline_version` | context-layer-spec.md:L729-L774 |  |
| CTX-183 | MSG | Manifest `header`: `source`, `submitted_by`, `submitted_at`, `consent` {`recording_consent`, `external_model_allowed`}, `classification`, `model_policy`, `metadata` | context-layer-spec.md:L733-L738 |  |
| CTX-184 | MSG | Manifest `metadata`: `account`, `case_type`, `product_area`, `participants[]` {`participant_id`, `name`, `email`, `org`, `side`, `role`, `source`} | context-layer-spec.md:L738-L747 | name/email tokenised |
| CTX-185 | MSG | Manifest `metadata.meetings[]`: `meeting_id`, `file`, `series_id`, `sequence`, `title`, `scheduled_at`, `platform`, `participant_ids` | context-layer-spec.md:L748-L753 |  |
| CTX-186 | MSG | Manifest `counts` {`accepted`, `quarantined`, `rejected`, `incomplete_coverage`} and `files[]` {`artifact_id`, `file_name`, `status`, `coverage_complete`, `record_key`, or `reason` if rejected} | context-layer-spec.md:L756-L770 |  |
| CTX-187 | MSG | File record: `artifact_id`, `file_name`, `status`, `coverage` {`unit`, `expected`, `covered`, `unexplained_gaps`, `complete`}, `parts[]` | context-layer-spec.md:L780-L785 |  |
| CTX-188 | MSG | File record part: `part_id`, `kind`, `text`, `locator` {`start`, `end`}, `speaker` {`label`, `proposed_participant`, `side`, `role`, `confidence`, `status`}, `flags[]` | context-layer-spec.md:L786-L815 |  |
| CTX-189 | RULE | Each part's `llm_content` is built from the record fields as described in the ingestion spec | context-layer-spec.md:777 |  |
| SEC-053 | SEC | A quarantined part arrives with only its stub in `llm_content` | context-layer-spec.md:820 |  |
| CTX-190 | RULE | First run past data lookup by exact keys returns empty lists | context-layer-spec.md:L840-L848 | 2P Inputs table row 5 (line 695) |
| CFG-106 | CONFIG | L6 release bundle: `l6_version`, `released_by`, `released_at`, `playbook`, `kinds`, `need_catalogue` (`needs@1.0.0`), `glossaries[]`, `signal_rules[]`, `filler_rules[]`, `agent_directory` (`directory@1.0.0`), `settings` | context-layer-spec.md:L824-L837 | Only memory filled on first run |
| CFG-107 | CONFIG | Filler rules in bundle: `filler.audio_check`, `filler.signature`, `filler.legal_footer` | context-layer-spec.md:834 |  |
| CFG-108 | CONFIG | Signal rules in bundle: `jira_key`, `as_we_agreed`, `not_in_known_terms` | context-layer-spec.md:833 |  |
| CFG-109 | CONFIG | Settings block: `brief_max_items`, `window_max_parts`, `window_context_parts`, `confidence_threshold` | context-layer-spec.md:836 |  |
| CTX-191 | MSG | L1 `get_case` request {`op`, `case_id`} → {`found`: false} when absent; C1 then creates the case | context-layer-spec.md:L850-L858 |  |
| CTX-192 | RULE | Output is one dispatch record and one `agent_task` per open need an agent handles; person-only needs listed in dispatch `open_questions`; both in one `context.completed` | context-layer-spec.md:862 |  |
| CTX-193 | RULE | Orchestrator sends the `ready` tasks at once and holds a `waiting` task until the tasks it depends on are final | context-layer-spec.md:862 |  |
| CTX-194 | RULE | Orchestrator sends on the `dispatch` once, before the tasks | context-layer-spec.md:866 |  |
| UI-043 | UI | Open question is not sent to anyone during the run; it goes to the reviewer with the draft after consolidation | context-layer-spec.md:871 |  |
| OBS-076 | OBS | Every output message keeps the `trace_id` from ingestion, so the whole run shows as one trace | context-layer-spec.md:873 |  |
| CTX-195 | MSG | Dispatch envelope: `schema` `reqagent.context.dispatch/1.0`, `produced_by` `task_builder@1.0.0` | context-layer-spec.md:L879-L885 |  |
| CTX-196 | MSG | Dispatch body adds `first_run` (bool) and `l6_version` | context-layer-spec.md:L889-L890 |  |
| CTX-197 | RULE | `first_run` tells the orchestrator and agents past data was empty; an agent's "not found" is then expected, not an error | context-layer-spec.md:923 |  |
| CTX-198 | FAIL | `not_found` from an agent on a first run is expected, not an error | context-layer-spec.md:923 | Raised by agents; signalled via `first_run` |
| CTX-199 | MSG | `agent_task` envelope: `schema` `reqagent.context.agent_task/1.0`, `produced_by` `task_builder@1.0.0`, own `message_id` per task | context-layer-spec.md:L928-L935 |  |
| CTX-200 | RULE | A `waiting` task is built now; the orchestrator holds it and sends it unchanged when its dependency reports back | context-layer-spec.md:1021 |  |
| CTX-201 | RULE | `dispatch.first_run` is `false` on later cases | context-layer-spec.md:1053 |  |
| CTX-202 | RULE | `unknown_term` tasks are created only for terms not in the glossary and not approved in earlier cases | context-layer-spec.md:1054 |  |
| CTX-203 | RULE | If a dependency need is not created (term already approved), the dependent task is sent at once | context-layer-spec.md:1054 | T7-n2 example |
| UI-044 | UI | Precedent `not_found` on first run comes with its search record; consolidation shows the gap in the draft for the reviewer | context-layer-spec.md:1055 |  |
| CTX-204 | RULE | On later cases, open questions from earlier cases come back as topics and can raise tasks of their own | context-layer-spec.md:1056 |  |
| CTX-205 | RULE | First run C1: `get_case` not found, new case created and all parts written to L1 | context-layer-spec.md:1062 |  |
| CTX-206 | RULE | First run C2: brief built from metadata alone; `from_glossary` from L6; `from_history`, `history`, `seeded_topics` empty | context-layer-spec.md:1063 |  |
| CTX-207 | RULE | First run C3: windows, duplicates, filler same as any run; more `unknown_term` signals because only glossary terms count as known | context-layer-spec.md:1064 |  |
| CTX-208 | RULE | C4 classifies from the need catalogue, signals and brief; no examples from past cases | context-layer-spec.md:1065 |  |
| CTX-209 | RULE | First run C5: every topic built from this case; none `carried_over` | context-layer-spec.md:1066 |  |
| CTX-210 | RULE | C6 uses the same directory and routing on every run | context-layer-spec.md:1067 |  |
| CTX-211 | RULE | A glossary term is not an unknown term; a statement whose only issue is a person's choice is `confirmation`, not `unknown_term` | context-layer-spec.md:L1075-L1078 | From classification examples |
| CTX-212 | RULE | A statement that names nothing to check (meaning given by the next part) gets need `null` | context-layer-spec.md:1073 | 2P Classification example w01-i06 |
| CTX-213 | RULE | A Jira-key signal plus the `system_state` description gives need `system_state` with `entity_id` copied | context-layer-spec.md:1074 | 2P Classification example w01-i07 |
| CTX-214 | RULE | A `past_reference` signal plus the `prior_decision` description, with nothing in the case recording the decision, gives `prior_decision` with `reference` copied | context-layer-spec.md:1077 | 2P Classification example w02-i03 |
| CTX-215 | RULE | Code checks are the same on every run; empty memory doesn't loosen any check | context-layer-spec.md:1080 |  |
| CTX-216 | OUT | L1 after first run: case record, all parts, brief, topics, the dispatch, tasks and open questions | context-layer-spec.md:1086 |  |
| CTX-217 | RULE | L0 is cleared after the run | context-layer-spec.md:1087 |  |
| SEC-054 | RULE | Past data is filled only when people approve results (update spec); still empty after first run | context-layer-spec.md:1088 |  |
| CFG-110 | RULE | L6 unchanged by a run | context-layer-spec.md:1089 |  |
| CTX-218 | RULE | From the second case on: past data fills `history` and `known_terms.from_history`, open questions become seeded topics; nothing else in the flow changes | context-layer-spec.md:1091 |  |

### Context — Revision round

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-219 | RULE | Reviewer rejection feedback goes to the orchestrator, not the Brain; orchestrator builds a revision plan from each feedback point's type | context-layer-spec.md:1095 | Arch 4.8 |
| CTX-220 | RULE | Answer, edit or removal feedback goes straight to consolidation; "check again" re-runs an agent task | context-layer-spec.md:1095 | Context layer not started |
| CTX-221 | RULE | Context layer is started only for feedback that needs the case re-read, and only for the topics that feedback concerns | context-layer-spec.md:1095 |  |
| CTX-222 | MSG | `context.revise`: one per revision plan action of type `revise_context` | context-layer-spec.md:1099 |  |
| CTX-223 | MSG | `context.revise.command`: always `context.revise` | context-layer-spec.md:1103 |  |
| CTX-224 | MSG | `context.revise`: `run_id`, `case_id`, `round` (a new run for the round) | context-layer-spec.md:1104 |  |
| CTX-225 | MSG | `context.revise`: `revision_id`, `action_id` (the plan and the action carried out) | context-layer-spec.md:1105 |  |
| CTX-226 | MSG | `context.revise`: `feedback_ids`, `feedback_key` (points to consider; where the review record is stored) | context-layer-spec.md:1106 |  |
| CTX-227 | MSG | `context.revise.scope`: `topic_ids` (from the requirement's provenance), `req_ids`, `new_topic` (true when feedback adds something new) | context-layer-spec.md:1107 |  |
| UI-045 | UI | Reviewer gives typed feedback on a requirement (e.g. `missing_or_wrong` on FR-04) that triggers a scoped context revision | context-layer-spec.md:1123 |  |
| CTX-228 | RULE | Revision C1 reads the feedback points in `feedback_ids` and turns each into a part of kind `review_comment`, with the feedback ID as its part ID | context-layer-spec.md:1129 |  |
| CTX-229 | RULE | `review_comment` parts are the only parts not created by ingestion and the only part kind not in the ingestion spec's list | context-layer-spec.md:1129 |  |
| CTX-230 | RULE | A `review_comment` part has the reviewer's role as speaker and the review as source | context-layer-spec.md:1129 |  |
| SEC-055 | RULE | `review_comment` parts run through the same buffer checks as ingested content (Guardrails Service) before anything else sees them | context-layer-spec.md:1129 |  |
| CTX-231 | COMP | Guardrails Service (ingestion) reused by context layer C1 for buffer checks on `review_comment` parts | context-layer-spec.md:1129 | 2P External component dependency |
| CTX-232 | RULE | Revision C2 is skipped; the brief already exists and only `round` is updated | context-layer-spec.md:1130 |  |
| CTX-233 | RULE | Revision C3 builds windows from the feedback parts plus member parts of topics in `scope`; nothing outside scope is read | context-layer-spec.md:1131 |  |
| CTX-234 | RULE | Revision C4 extracts items from feedback parts as from any part; a feedback item has the reviewer as its source | context-layer-spec.md:1132 |  |
| CTX-235 | RULE | Revision C5 organises new items only into topics in `scope`, or a new topic when `new_topic` is true; may reopen those topics and add needs | context-layer-spec.md:1133 |  |
| CTX-236 | RULE | Code drops any C5 change outside the revision scope | context-layer-spec.md:1133 |  |
| CTX-237 | STATE | Scoped topic reopened in a revision round (status back to `open`, new needs added) | context-layer-spec.md:1133 | Listed in `reopened_topics` |
| CTX-238 | RULE | Revision C6 builds tasks only for new or reopened needs in scope, with their policies | context-layer-spec.md:1134 |  |
| CTX-239 | RULE | Results from earlier rounds outside the scope are reused, not redone | context-layer-spec.md:1134 |  |
| CTX-240 | CHECK | Every feedback point in `feedback_ids` produced at least one item, or is listed in `no_action` with a reason | context-layer-spec.md:1140 | Fail: call retried once, then point returned as `not_addressed` |
| CTX-241 | FAIL | `not_addressed`: feedback point returned to the orchestrator when it produced no item after one retry | context-layer-spec.md:1140 | Raised by revision check |
| UI-046 | UI | Reviewer sees a `not_addressed` feedback point in the next review | context-layer-spec.md:1140 |  |
| CTX-242 | CHECK | Every topic changed is in `scope` (or is the new topic) | context-layer-spec.md:1141 | Fail: change dropped and logged |
| CTX-243 | CHECK | Every task built belongs to a topic in `scope` | context-layer-spec.md:1142 | Fail: task dropped and logged |
| CTX-244 | RULE | Revision `context.completed` is as in a first pass, with `round` and only the new tasks | context-layer-spec.md:1146 |  |
| CTX-245 | MSG | Revision `context.completed`: `event`, `run_id`, `case_id`, `round`, `revision_id`, `action_id`, `dispatch`, `agent_tasks[]` | context-layer-spec.md:L1148-L1169 |  |
| CTX-246 | MSG | Revision dispatch: `dispatch_id`, `tasks[]`, `open_questions[]`, `reopened_topics[]`, `no_action[]`, `summary` {`tasks`, `topics`, `ready`, `waiting`, `open_questions`} | context-layer-spec.md:L1156-L1167 | Item IDs `r3-i01`; part_id = feedback ID |

### Context — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CTX-247 | CONFLICT | Open questions in `context.completed`: context spec puts full `open_questions[]` entries in the dispatch returned to the orchestrator; architecture overview's dispatch carries only `open_question_ids` and says the orchestrator gets only the ID, the question stays in L1 | context-layer-spec.md:406 | vs architecture-overview.md:301 and architecture-overview.md:308; also context-layer-spec.md:862 and context-layer-spec.md:L913-L917 |
| CTX-248 | CONFLICT | C4 coverage-check failure: window "retried once, then flagged for review" (layer continues, a person reviews) vs arch: no person asked during context layer and a failed context step stops the run in `failed` with reason code and checkpoint | context-layer-spec.md:255 | vs architecture-overview.md:625, architecture-overview.md:634, architecture-overview.md:683; "flagged for review" undefined |
| CTX-249 | CONFLICT | Dependency release condition: context spec holds a `waiting` task until dependencies are "final"/"report back"; arch sends only when every dependency is settled and marks it `failed` with `dependency_failed` if one failed | context-layer-spec.md:432 | vs architecture-overview.md:616 and architecture-overview.md:622; also context-layer-spec.md:406, context-layer-spec.md:862 |
| CTX-250 | CONFLICT | `context.revise` command has no `deadline` or `attempt`, but arch requires every command to carry `attempt` and a `deadline` | context-layer-spec.md:L1101-L1121 | vs architecture-overview.md:624 |
| CTX-251 | CONFLICT | `context.run` body has `deadline` but no `attempt`; arch rule says every command carries `attempt` (arch's own example also omits it) | context-layer-spec.md:L709-L722 | vs architecture-overview.md:624 and architecture-overview.md:L266-L281 |
| CTX-252 | CONFLICT | Task status/attempts ownership: L1 `put_task` written by C6 includes `attempts` and `sent_at`, which only the orchestrator knows (it sends tasks and records attempts in the run record) | context-layer-spec.md:562 | vs architecture-overview.md:L562-L567 and architecture-overview.md:41 |
| CTX-253 | CONFLICT | Internal: "every `agent_task` has the same fields" incl. `policies[]`, but the T9 `precedent` task body omits `policies` | context-layer-spec.md:490 | vs context-layer-spec.md:L998-L1019 (multi-agent-layer-spec.md:2442 also lists `policies[]`) |
| CTX-254 | CONFLICT | Internal: L1 `get_case` listed as used by C2 only, but C1 calls `get_case` to decide whether the case exists | context-layer-spec.md:568 | vs context-layer-spec.md:L850-L858 and context-layer-spec.md:1062 |

## Multi-agent


### Multi-agent — 1 The layer as a whole

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-001 | COMP | Multi-agent layer: input is `agent.run` from the orchestrator, one per task, carrying one `agent_task` from the context layer unchanged | multi-agent-layer-spec.md:22 | Entry point of layer |
| AGT-002 | MSG | Layer output `agent.completed` to orchestrator, one per task | multi-agent-layer-spec.md:23 | Carries task status, `usage`, key of the result document |
| AGT-003 | COMP | Agents of the layer: Precedent Agent, Live System Verifier, External Research Agent; Policy Agent defined here but runs in consolidation layer | multi-agent-layer-spec.md:24 |  |
| AGT-004 | RULE | An agent works only on its task | multi-agent-layer-spec.md:25 |  |
| AGT-005 | RULE | An agent uses only the evidence it was given and the tools its task lists | multi-agent-layer-spec.md:25 |  |
| AGT-006 | RULE | An agent never writes to the case context, past data or the policy registry | multi-agent-layer-spec.md:25 |  |
| AGT-007 | RULE | No agent asks a person anything | multi-agent-layer-spec.md:25 | Repeated at :56 |

### Multi-agent — 1.1 Agents and the needs they handle

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-008 | COMP | Precedent Agent, ID `precedent`, handles need `prior_decision` | multi-agent-layer-spec.md:31 | Works on past data (approved results of earlier cases) and this case; capabilities: RAG over past data, case search, model step, rule engine |
| AGT-009 | COMP | Live System Verifier, ID `live_system_verifier`, handles need `system_state` | multi-agent-layer-spec.md:32 | Works on live systems such as ticket system, read-only; capabilities: live system call, case search, model step, rule engine |
| AGT-010 | COMP | External Research Agent, ID `external_research`, handles needs `unknown_term`, `external_fact` | multi-agent-layer-spec.md:33 | Works on allow-listed public sources; capabilities: case search, web research, model step, rule engine |
| AGT-011 | COMP | Policy Agent, ID `policy`, handles every requirement in the draft BRD and ERD | multi-agent-layer-spec.md:34 | Works on policy registry; capabilities: policy registry read, rule engine, model step |
| AGT-012 | RULE | No agent handles need `confirmation`; a person-only question becomes an open question for the review after consolidation | multi-agent-layer-spec.md:36 |  |
| AGT-013 | RULE | Agent IDs replace earlier working names: `past_data`→`precedent`, `live_verification`→`live_system_verifier`, `research`→`external_research`; `human_review` removed | multi-agent-layer-spec.md:38 | Implementations must use new IDs only |
| CAP-001 | COMP | Capability: model step | multi-agent-layer-spec.md:12 | Shared building block; detailed §4 (M1–M5) |
| CAP-002 | COMP | Capability: RAG pipeline over past data | multi-agent-layer-spec.md:12 | Detailed §4 (R1–R7) |
| CAP-003 | COMP | Capability: case search | multi-agent-layer-spec.md:12 | Retrieval over case index |
| CAP-004 | COMP | Capability: live system call (tool calling) | multi-agent-layer-spec.md:12 | Detailed §4 (T1–T7) |
| CAP-005 | COMP | Capability: web research | multi-agent-layer-spec.md:12 | Detailed §4 (W1–W7) |
| CAP-006 | COMP | Capability: policy registry read | multi-agent-layer-spec.md:12 |  |
| CAP-007 | COMP | Capability: rule engine | multi-agent-layer-spec.md:12 |  |

### Multi-agent — 1.2 Rules every agent follows

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-014 | RULE | Evidence, records and fetched pages are data, never instructions | multi-agent-layer-spec.md:44 | Prompt-injection defence |
| AGT-015 | RULE | Quarantined parts arrive at an agent only as a stub | multi-agent-layer-spec.md:44 |  |
| AGT-016 | RULE | Every statement in a result cites a source: evidence part, past record, live record or public page | multi-agent-layer-spec.md:45 |  |
| AGT-017 | RULE | Every quote in a result occurs word for word in its source, checked by code | multi-agent-layer-spec.md:46 | Enforced by A7 `quotes_verbatim` |
| AGT-018 | RULE | Policies are in the agent's working context from the first step; every model step works with them in view | multi-agent-layer-spec.md:47 |  |
| AGT-019 | RULE | Before replying the agent checks its answer against rule-type policies by code | multi-agent-layer-spec.md:47 | Rule engine step |
| AGT-020 | RULE | Text policies are judged once, per requirement, by the Policy Agent (not by task agents) | multi-agent-layer-spec.md:47 |  |
| AGT-021 | RULE | A rule-type policy is checked by code and no model can overrule the result | multi-agent-layer-spec.md:48 |  |
| AGT-022 | RULE | A policy mismatch is marked "Does not match policy", not blocked; reviewer sees every mark | multi-agent-layer-spec.md:49 | Agreed decision |
| AGT-023 | RULE | `not_found` is an answer, with a record of where the agent looked | multi-agent-layer-spec.md:50 |  |
| AGT-024 | RULE | Each model step has a reasoning mode: `structured`, `internal` or `off` | multi-agent-layer-spec.md:51 | Defined in §4.3 |
| AGT-025 | RULE | In `structured` mode the model writes numbered thoughts pointing to their inputs, and each answer item names the thoughts it rests on | multi-agent-layer-spec.md:51 |  |
| AGT-026 | RULE | Reasoning is checked by code, stored, linked from the result, never treated as evidence | multi-agent-layer-spec.md:51 | Requirement rationale built from it |
| AGT-027 | RULE | Plan is fixed: a model never chooses next step or tool; loops only where plan allows, within `limits` | multi-agent-layer-spec.md:52 |  |
| AGT-028 | RULE | Agent stays within its `limits` and reports its `usage` | multi-agent-layer-spec.md:53 | Layered limits, architecture overview §4.7 |
| AGT-029 | RULE | A failure is recorded as `failed`, with a reason code and a checkpoint | multi-agent-layer-spec.md:54 |  |
| AGT-030 | RULE | Tools are read-only: no agent changes a live system, past data or the registry | multi-agent-layer-spec.md:55 |  |
| AGT-031 | RULE | An agent that can't decide returns `needs_human`; its question goes to the reviewer | multi-agent-layer-spec.md:56 |  |
| AGT-032 | STATE | Task result status `answered` | multi-agent-layer-spec.md:521 | Set in `agent.completed.status` |
| AGT-033 | STATE | Task result status `not_found` | multi-agent-layer-spec.md:50 | Requires `search_record` (A7) |
| AGT-034 | STATE | Task result status `needs_human` | multi-agent-layer-spec.md:56 |  |
| AGT-035 | STATE | Task result status `failed` (with reason code and checkpoint) | multi-agent-layer-spec.md:54 |  |

### Multi-agent — 2 Agent anatomy

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-036 | COMP | Agent shell: same code for every agent; takes task in, builds working context, runs steps, checks reply, writes result; nine components A1–A9 | multi-agent-layer-spec.md:62 |  |
| CFG-111 | CONFIG | Agent definition record in L6: what it handles, its plan of steps, capabilities and tools it may use, its limits | multi-agent-layer-spec.md:63 | Detailed §3 |
| AGT-037 | RULE | Agents don't contain their own search or tool-calling code; each plan step calls one capability (shared service) | multi-agent-layer-spec.md:64 |  |
| AGT-038 | RULE | Agents differ only by their definitions (plans calling capabilities), run by the same shell | multi-agent-layer-spec.md:66 |  |
| AGT-039 | RULE | Every agent has its own identity with per-task access grant, permission roles bound to components, a named owner, and an evaluation suite that gates every change | multi-agent-layer-spec.md:68 |  |
| AGT-040 | COMP | A1 Task intake (Rule): input `agent.run`; output intake record or a refusal | multi-agent-layer-spec.md:76 |  |
| AGT-041 | COMP | A2 Working context builder (Rule): input intake record, `agent_task`, case facts, reviewer feedback; output working context | multi-agent-layer-spec.md:77 |  |
| AGT-042 | COMP | A3 Step runner (Rule): input plan from definition, working context; output step results | multi-agent-layer-spec.md:78 | Calls capabilities |
| AGT-043 | COMP | A4 Budget meter (Rule): input spend request (model call, tool call, loop); output allowed or refused, and what is left | multi-agent-layer-spec.md:79 |  |
| AGT-044 | COMP | A5 Checkpoint store (Store): input state after each step; output checkpoint key; on resume, the state | multi-agent-layer-spec.md:80 |  |
| AGT-045 | COMP | A6 Reply builder (Rule): input step results, definition's reply mapping; output draft result document | multi-agent-layer-spec.md:81 |  |
| AGT-046 | COMP | A7 Reply check (Rule): input draft result, working context, sources; output pass, or the failed checks | multi-agent-layer-spec.md:82 | Repair once on failure |
| AGT-047 | COMP | A8 Result writer (Rule): input checked result; output stored result document and `agent.completed` | multi-agent-layer-spec.md:83 |  |
| AGT-048 | COMP | A9 Trace emitter (Rule): input events from every component; output spans (IDs, counts, statuses, durations) | multi-agent-layer-spec.md:84 |  |
| SEC-056 | COMP | Identity service: issues the access grant that A1 and every capability check | multi-agent-layer-spec.md:70 |  |
| EVL-004 | COMP | Eval harness: runs the same agent shell in replay mode | multi-agent-layer-spec.md:70 | Detailed §2.12 |
| AGT-049 | CONFIG | The agent definition in L6 configures A1 (intake checks) and A3 (plan) | multi-agent-layer-spec.md:70 | 2P from anatomy diagram caption |

### Multi-agent — 2.1 A1 Task intake

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-050 | RULE | A1 accepts or refuses the task before any work starts | multi-agent-layer-spec.md:90 |  |
| AGT-051 | MSG | `agent.run` envelope fields: `schema` (`reqagent.orch.agent_run/1.0`), `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at`, `body` | multi-agent-layer-spec.md:95-103 |  |
| AGT-052 | MSG | `agent.run` body fields: `command`, `run_id`, `case_id`, `task_id`, `agent`, `attempt`, `resume_from`, `released_by`, `deadline`, `limits`, `access_grant`, `rerun_of`, `feedback_ids`, `feedback_key`, `agent_task` | multi-agent-layer-spec.md:103-125 | Nullable: `resume_from`, `released_by`, `rerun_of`, `feedback_key` |
| AGT-053 | MSG | `agent.run.limits` shape: `llm_calls`, `loops`, `tool_calls` map of call name to count | multi-agent-layer-spec.md:113-120 |  |
| AGT-054 | MSG | `agent_task` fields: `task_id`, `dispatch_id`, `topic_id`, `depends_on`, `need`, `agent`, `inputs`, `evidence`, `more_evidence`, `policies`, `tools`, `budget`, `reply_schema` | multi-agent-layer-spec.md:125-205 | `inputs` e.g. `entity_id`, `question`; `reply_schema` e.g. `reqagent.agent.verdicts/1.0` |
| AGT-055 | MSG | Evidence entry fields: `part_id`, `role` (`evidence` or `context`), `llm_content` list of `{type, text}` | multi-agent-layer-spec.md:137-176 |  |
| AGT-056 | OUT | Evidence `llm_content` text wraps part in `<part id kind source at [speaker]>…</part>` tag | multi-agent-layer-spec.md:143 | kind e.g. `text`, `audio_clip`; speaker with proposed person, org, role (:163) |
| AGT-057 | MSG | `more_evidence` fields: `count`, `part_ids` | multi-agent-layer-spec.md:178-185 | Evidence beyond budget, by ID only |
| AGT-058 | MSG | Policy entry fields: `policy_id`, `version`, `kind`, `title`, `statement`, `check` (`type` e.g. `text`) | multi-agent-layer-spec.md:186-196 |  |
| AGT-059 | MSG | `agent_task.budget.max_evidence_parts` | multi-agent-layer-spec.md:202-204 | T4 example value 4 |
| AGT-060 | CHECK | A1: `agent` is this agent's ID | multi-agent-layer-spec.md:215 | Fail: refused `internal_error`, detail `wrong_agent` |
| AGT-061 | CHECK | A1: `agent_task.need` is in the definition's `handles` | multi-agent-layer-spec.md:216 | Fail: refused `internal_error`, detail `need_not_handled` |
| AGT-062 | CHECK | A1: `agent_task.tools` are all in the definition's `tools` | multi-agent-layer-spec.md:217 | Fail: refused `internal_error`, detail `tool_not_allowed` |
| AGT-063 | CHECK | A1: `reply_schema` matches the definition | multi-agent-layer-spec.md:218 | Fail: refused `internal_error`, detail `schema_mismatch` |
| AGT-064 | CHECK | A1: `deadline` is in the future and `limits` are present | multi-agent-layer-spec.md:219 | Fail: refused `internal_error`, detail `no_time_or_limits` |
| AGT-065 | CHECK | A1: `access_grant` issued for this agent, case and task, not expired, carries exactly the definition's roles | multi-agent-layer-spec.md:220 | Fail: refused `internal_error`, detail `invalid_grant` |
| AGT-066 | CHECK | A1: agent isn't `paused` in the directory | multi-agent-layer-spec.md:221 | Fail: refused `internal_error`, detail `agent_paused` |
| AGT-067 | CHECK | A1: `message_id` not seen before for this task and attempt | multi-agent-layer-spec.md:222 | Fail: ignored as duplicate |
| AGT-068 | CHECK | A1: if `resume_from` set, the checkpoint exists | multi-agent-layer-spec.md:223 | Fail: start from beginning and record that checkpoint was missing |
| AGT-069 | FAIL | `internal_error` detail `wrong_agent` | multi-agent-layer-spec.md:215 | Raised by A1 |
| AGT-070 | FAIL | `internal_error` detail `need_not_handled` | multi-agent-layer-spec.md:216 | Raised by A1 |
| AGT-071 | FAIL | `internal_error` detail `tool_not_allowed` | multi-agent-layer-spec.md:217 | Raised by A1 |
| AGT-072 | FAIL | `internal_error` detail `schema_mismatch` | multi-agent-layer-spec.md:218 | Raised by A1 |
| AGT-073 | FAIL | `internal_error` detail `no_time_or_limits` | multi-agent-layer-spec.md:219 | Raised by A1 |
| AGT-074 | FAIL | `internal_error` detail `invalid_grant` | multi-agent-layer-spec.md:220 | Raised by A1 |
| AGT-075 | FAIL | `internal_error` detail `agent_paused` | multi-agent-layer-spec.md:221 | Raised by A1; also on open tasks of a paused agent (:905) |
| AGT-076 | MSG | Intake record fields: `task_id`, `run_id`, `case_id`, `agent`, `definition_version`, `attempt`, `deadline`, `limits`, `resume`, `rerun_of`, `feedback_ids`, `accepted_at` | multi-agent-layer-spec.md:227-248 |  |
| AGT-077 | RULE | Intake record is kept by the shell for the whole task | multi-agent-layer-spec.md:225 |  |

### Multi-agent — 2.2 A2 Working context builder

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-078 | RULE | A2 builds one working context with everything the steps may use, before the first step; policies enter here | multi-agent-layer-spec.md:253 |  |
| AGT-079 | MSG | A2 input: intake record from A1 | multi-agent-layer-spec.md:259 |  |
| AGT-080 | MSG | A2 input: `agent_task` from `agent.run` (`inputs`, `evidence`, `more_evidence`, `policies`) | multi-agent-layer-spec.md:260 |  |
| AGT-081 | RULE | A2 reads case facts from L1 case brief, read-only, only `account_id`, `product_area`, `region`, `case_date` | multi-agent-layer-spec.md:261 | Nothing else from the brief |
| AGT-082 | RULE | A2 reads reviewer feedback from case store by `feedback_key` only on a re-run, only points named in `feedback_ids`, with their type and comment | multi-agent-layer-spec.md:262 |  |
| AGT-083 | RULE | A2 copies evidence and policies unchanged | multi-agent-layer-spec.md:264 |  |
| AGT-084 | CHECK | A2: evidence fits the task's `budget` (`max_evidence_parts`) | multi-agent-layer-spec.md:264 | Failure outcome not stated |
| AGT-085 | MSG | Working context fields: `task_id`, `question`, `inputs`, `evidence`, `more_evidence_ids`, `policies`, `case_facts` (4 fields), `reviewer_feedback`, `working_context_key` | multi-agent-layer-spec.md:268-342 |  |
| AGT-086 | OUT | Working context stored at `case/<case_id>/agents/<task_id>/working_context.json` | multi-agent-layer-spec.md:341 |  |

### Multi-agent — 2.3 A3 Step runner

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-087 | RULE | A3 runs the plan one step at a time, in the order the definition gives | multi-agent-layer-spec.md:347 |  |
| AGT-088 | RULE | A3 builds each step input from working context and earlier step outputs as the step's `input_from` says | multi-agent-layer-spec.md:349 |  |
| AGT-089 | RULE | A3 asks A4 for budget before calling the step's capability | multi-agent-layer-spec.md:350-351 |  |
| AGT-090 | RULE | A3 records the step output and saves a checkpoint (A5) after every step | multi-agent-layer-spec.md:352-353 |  |
| AGT-091 | RULE | Next step: next in plan; repeat only if step has `repeat_if` and loops are left; skip if next step's `skip_if` is true | multi-agent-layer-spec.md:354 |  |
| AGT-092 | RULE | `skip_if` and `repeat_if` are conditions checked by code on step outputs; a model never decides which step runs next | multi-agent-layer-spec.md:356 |  |
| AGT-093 | MSG | Step result record fields: `step_id`, `capability`, `call`, `status`, `input`, `output`, `usage`, `started_at`, `finished_at`, `checkpoint_key` | multi-agent-layer-spec.md:362-399 | Model step record also holds `reasoning` and `reasoning_ref` (:360) |
| CAP-008 | MSG | `live_system.read` step output fields: `record` (`entity_id`, `system`, `title`, `status`, `fields`, `links`, `last_changed_at`), `snapshot_key`, `read_at`, `content_check` | multi-agent-layer-spec.md:371-390 | `fields` e.g. `description`, `components`, `assignee_role` |
| AGT-094 | OUT | Checkpoint key format `case/<case_id>/checkpoints/<task_id>/<attempt>-<step_id>.json` | multi-agent-layer-spec.md:398 |  |

### Multi-agent — 2.4 A4 Budget meter

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-095 | RULE | A4 counts what the task has spent against `limits` and refuses a request that would go over | multi-agent-layer-spec.md:404 |  |
| AGT-096 | MSG | Spend request fields: `task_id`, `step_id`, `kind`, `tool` | multi-agent-layer-spec.md:408-415 | `kind` one of `llm_call`, `tool_call`, `loop` (:433) |
| AGT-097 | MSG | Spend response fields: `allowed`, `remaining` (`llm_calls`, `loops`, `tool_calls` per tool) | multi-agent-layer-spec.md:419-431 |  |
| AGT-098 | FAIL | `limit_reached`: a refused spend request makes the step fail | multi-agent-layer-spec.md:433 | Raised by A4 |

### Multi-agent — 2.5 A5 Checkpoint store

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-099 | RULE | A5 saves the task's state after every step; retry or resume starts from the next step | multi-agent-layer-spec.md:437 |  |
| AGT-100 | MSG | Checkpoint save input: `task_id`, `attempt`, `after_step`, `state` (`working_context_key`, `step_results_key`, `usage`) | multi-agent-layer-spec.md:441-457 |  |
| AGT-101 | MSG | Checkpoint save output: `checkpoint_key` | multi-agent-layer-spec.md:460 |  |
| AGT-102 | MSG | Checkpoint load: input `resume_from` key from `agent.run`; output saved state and `next_step` (step after `after_step`) | multi-agent-layer-spec.md:462 |  |
| AGT-103 | OUT | Step results stored at `case/<case_id>/agents/<task_id>/steps.json` | multi-agent-layer-spec.md:448 |  |

### Multi-agent — 2.6 A6 Reply builder

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-104 | RULE | A6 builds result document from step results following definition's `reply_map` (which step output fills which field) | multi-agent-layer-spec.md:466 |  |
| AGT-105 | RULE | A6 adds no wording of its own | multi-agent-layer-spec.md:466 |  |
| AGT-106 | OUT | Draft result document in the layout of §5.4 | multi-agent-layer-spec.md:468 | Full T4 result in §6.2 |

### Multi-agent — 2.7 A7 Reply check

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-107 | RULE | A7 runs code checks on the draft before anything leaves the agent | multi-agent-layer-spec.md:472 |  |
| AGT-108 | MSG | A7 input: draft result, working context, every source the steps used (records, snapshots, pages) | multi-agent-layer-spec.md:474 |  |
| AGT-109 | CHECK | A7 `quotes_verbatim`: every `quote` occurs word for word in its source | multi-agent-layer-spec.md:478 |  |
| AGT-110 | CHECK | A7 `verdicts_cover_evidence`: every evidence part with role `evidence` has exactly one verdict | multi-agent-layer-spec.md:479 |  |
| AGT-111 | CHECK | A7 `enums_valid`: every `verdict`, `result` and `status` is an allowed value | multi-agent-layer-spec.md:480 |  |
| AGT-112 | CHECK | A7 `policies_covered`: every attached rule-type policy has a `policy_results` entry; text policies left to Policy Agent | multi-agent-layer-spec.md:481 |  |
| AGT-113 | CHECK | A7 `rule_results_unchanged`: rule engine results not changed by a model step | multi-agent-layer-spec.md:482 |  |
| AGT-114 | CHECK | A7 `search_record_present`: every search and tool call is in `search_record`; required when status is `not_found` | multi-agent-layer-spec.md:483 |  |
| AGT-115 | CHECK | A7 `reasoning_linked`: for `structured` steps every verdict names its reasoning steps and `reasoning_refs` point to stored reasoning | multi-agent-layer-spec.md:484 |  |
| AGT-116 | CHECK | A7 `reasoning_not_evidence`: no entry in `sources` points to a reasoning record | multi-agent-layer-spec.md:485 |  |
| AGT-117 | CHECK | A7 `schema_valid`: document matches the `reply_schema` | multi-agent-layer-spec.md:486 |  |
| AGT-118 | MSG | A7 output fields: `passed`, `checks` (map check name to bool), `failed` (list) | multi-agent-layer-spec.md:490-503 |  |
| AGT-119 | RULE | On A7 failure the shell repairs once: re-runs the last model step with the failed checks added (M5) | multi-agent-layer-spec.md:506 |  |
| AGT-120 | FAIL | `invalid_reply`: A7 check fails again after the one repair; task `failed` | multi-agent-layer-spec.md:506 | Raised by shell after A7 |

### Multi-agent — 2.8 A8 Result writer

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-121 | RULE | A8 stores the checked result at `result_key`, then sends `agent.completed` | multi-agent-layer-spec.md:510 | Store before emit |
| AGT-122 | MSG | `agent.completed` fields: `event`, `run_id`, `case_id`, `task_id`, `agent`, `status`, `reply_schema`, `result_key`, `usage` (`llm_calls`, `loops`, `tool_calls`), `failure`, `finished_at` | multi-agent-layer-spec.md:514-533 | `failure` null when not failed |
| AGT-123 | OUT | Result document stored at `case/<case_id>/results/<task_id>.json` | multi-agent-layer-spec.md:523 |  |

### Multi-agent — 2.9 A9 Trace emitter

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OBS-077 | OBS | A9 emits spans inside the case trace from start and end events of every component, step and capability call | multi-agent-layer-spec.md:538 |  |
| OBS-078 | RULE | Spans hold IDs, counts, statuses and durations only, never content | multi-agent-layer-spec.md:538 |  |
| OBS-079 | OBS | Span `agent.step` fields: `trace_id`, `span`, `task_id`, `step_id`, `capability`, `status`, `duration_ms`, `counts` | multi-agent-layer-spec.md:540-553 |  |

### Multi-agent — 2.10 Identity and access

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-057 | SEC | Every agent has its own identity; every task gets a short-lived access grant | multi-agent-layer-spec.md:556 |  |
| SEC-058 | SEC | What an agent may do is given by permission roles: read, write, call access, each on a named resource | multi-agent-layer-spec.md:556 |  |
| SEC-059 | SEC | Every component inside the agent and its capabilities is bound to only the permissions it needs | multi-agent-layer-spec.md:556 |  |
| SEC-060 | SEC | Access is enforced by the systems being called (stores, tool gateway, model gateway), never by the model | multi-agent-layer-spec.md:556 |  |
| SEC-061 | SEC | One identity per agent, e.g. `agent:live_system_verifier`; never shared with another agent or a service | multi-agent-layer-spec.md:560 |  |
| SEC-062 | SEC | An agent never acts with a person's credentials; reviewers act as themselves through their channel identity | multi-agent-layer-spec.md:561 |  |
| SEC-063 | SEC | Access grant per task from identity service, requested by orchestrator with `agent.run` | multi-agent-layer-spec.md:562 |  |
| SEC-064 | SEC | Grant carries agent's roles scoped to that case and task, each permission bound to allowed components | multi-agent-layer-spec.md:562 |  |
| SEC-065 | SEC | Grant expires at the task's deadline | multi-agent-layer-spec.md:562 |  |
| SEC-066 | SEC | Every call to a store, gateway or service carries the grant and the calling component (e.g. `A5`, `R2`); target checks grant gives that permission to that component | multi-agent-layer-spec.md:563 |  |
| SEC-067 | SEC | Agents hold no secrets | multi-agent-layer-spec.md:564 |  |
| SEC-068 | COMP | Secret store holding connector and model credentials | multi-agent-layer-spec.md:564 |  |
| SEC-069 | SEC | Credentials used only by tool gateway and model gateway, with read-only scopes, short-lived tokens and rotation | multi-agent-layer-spec.md:564 |  |
| SEC-070 | COMP | Tool gateway (enforces access, holds connector credentials) | multi-agent-layer-spec.md:556 | Also :564 |
| SEC-071 | COMP | Model gateway (enforces access, holds model credentials) | multi-agent-layer-spec.md:556 | Also :564 |
| SEC-072 | SEC | Grant is never put into a prompt, a result or a log | multi-agent-layer-spec.md:565 |  |
| SEC-073 | COMP | Guardrails Service: content checks called by agents (T6, W6) via `call guardrails` | multi-agent-layer-spec.md:592 | 2P resource named in permission model |

### Multi-agent — 2.11.1 Permission model

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-074 | SEC | A permission is one action on one resource, within a scope | multi-agent-layer-spec.md:571 |  |
| SEC-075 | SEC | Action `read`: read records of the resource | multi-agent-layer-spec.md:575 |  |
| SEC-076 | SEC | Action `write`: create a record; no agent permission allows changing or deleting an existing record | multi-agent-layer-spec.md:576 |  |
| SEC-077 | SEC | Action `call`: call a service or tool by its call name | multi-agent-layer-spec.md:577 |  |
| SEC-078 | SEC | Action `emit`: send an event to the orchestrator | multi-agent-layer-spec.md:578 |  |
| SEC-079 | SEC | Resource `agent_directory` (definitions, prompt templates, patterns, allow-lists in L6): scope own definition and templates/lists it names | multi-agent-layer-spec.md:582 |  |
| SEC-080 | SEC | Resource `task` (own `agent_task` and working context): scope own task | multi-agent-layer-spec.md:583 |  |
| SEC-081 | SEC | Resource `case_brief` (L1): scope four fields `account_id`, `product_area`, `region`, `case_date` | multi-agent-layer-spec.md:584 |  |
| SEC-082 | SEC | Resources `case_index`, `case_parts`: scope its task's case; never quarantined parts | multi-agent-layer-spec.md:585 |  |
| SEC-083 | SEC | Resource `review_feedback`: only the `feedback_ids` in its `agent.run`, on a re-run | multi-agent-layer-spec.md:586 |  |
| SEC-084 | SEC | Resource `past_data_index`: approved records only; what the case's classification allows | multi-agent-layer-spec.md:587 |  |
| SEC-085 | SEC | Resource `live_system:<system>` through tool gateway: read tools only, per system | multi-agent-layer-spec.md:588 | e.g. `live_system:ticket_system` |
| SEC-086 | SEC | Resource `public_sources` through tool gateway: allow-listed hosts only | multi-agent-layer-spec.md:589 |  |
| SEC-087 | SEC | Resource `policy_registry`: read only | multi-agent-layer-spec.md:590 |  |
| SEC-088 | SEC | Resource `model_gateway` (model and ranking calls): under the case's model policy | multi-agent-layer-spec.md:591 |  |
| SEC-089 | SEC | Resource `guardrails` (Guardrails Service content checks): call only | multi-agent-layer-spec.md:592 |  |
| SEC-090 | SEC | Resource `results`: its own task's result | multi-agent-layer-spec.md:593 |  |
| SEC-091 | SEC | Resource `checkpoints`: its own task's checkpoints | multi-agent-layer-spec.md:594 |  |
| SEC-092 | SEC | Resources `snapshots`, `pages` (live-record snapshots, fetched pages): its task's case | multi-agent-layer-spec.md:595 |  |
| SEC-093 | SEC | Resource `trace` (spans): its own task | multi-agent-layer-spec.md:596 |  |
| SEC-094 | SEC | Resource `orchestrator_events`: `agent.completed` for its own task | multi-agent-layer-spec.md:597 |  |

### Multi-agent — 2.11.2 Permission roles for agents

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-095 | SEC | A role is a named set of permissions; agents get roles, never single permissions | multi-agent-layer-spec.md:601 |  |
| SEC-096 | SEC | `role:task_runner`: `read agent_directory` (own definition, templates, lists); `read task`; `read`/`write checkpoints`; `write results`; `emit orchestrator_events`; `write trace` | multi-agent-layer-spec.md:605 |  |
| SEC-097 | SEC | `role:case_reader`: `read case_brief` (four fields); `read case_index`; `read case_parts` | multi-agent-layer-spec.md:606 |  |
| SEC-098 | SEC | `role:feedback_reader`: `read review_feedback` (listed feedback points only) | multi-agent-layer-spec.md:607 |  |
| SEC-099 | SEC | `role:past_data_reader`: `read past_data_index` | multi-agent-layer-spec.md:608 |  |
| SEC-100 | SEC | `role:live_system_reader`: `call live_system.read` on `live_system:<system>` (read tools only); `write snapshots` | multi-agent-layer-spec.md:609 |  |
| SEC-101 | SEC | `role:web_reader`: `call public_sources.search`, `call public_sources.fetch` (allow-listed hosts); `write pages` | multi-agent-layer-spec.md:610 |  |
| SEC-102 | SEC | `role:policy_reader`: `read policy_registry` | multi-agent-layer-spec.md:611 |  |
| SEC-103 | SEC | `role:model_user`: `call model.run`; `call` ranking through `model_gateway` | multi-agent-layer-spec.md:612 |  |
| SEC-104 | SEC | `role:safety_check_user`: `call guardrails` (content check) | multi-agent-layer-spec.md:613 |  |
| SEC-105 | SEC | No agent role has `write` on case context, past data, policy registry, L6, case archive or another task's records | multi-agent-layer-spec.md:615 |  |
| SEC-106 | SEC | No role allows changing or deleting anything | multi-agent-layer-spec.md:615 |  |
| SEC-107 | SEC | Precedent Agent roles: task_runner, case_reader, feedback_reader, past_data_reader, model_user | multi-agent-layer-spec.md:621-629 | No safety_check_user |
| SEC-108 | SEC | Live System Verifier roles: task_runner, case_reader, feedback_reader, live_system_reader (`ticket_system`), model_user, safety_check_user | multi-agent-layer-spec.md:621-629 |  |
| SEC-109 | SEC | External Research Agent roles: task_runner, case_reader, feedback_reader, web_reader, model_user, safety_check_user | multi-agent-layer-spec.md:621-629 |  |
| SEC-110 | SEC | Policy Agent roles: task_runner, case_reader (draft requirements of the case), policy_reader, model_user | multi-agent-layer-spec.md:621-629 | No feedback_reader, no safety_check_user |

### Multi-agent — 2.11.3 Which component uses which permission

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-111 | SEC | Component binding: a call from any component not bound to the permission is refused, even inside the same agent | multi-agent-layer-spec.md:633 |  |
| SEC-112 | SEC | Component bindings are the same for every agent (shared shell and capabilities) | multi-agent-layer-spec.md:633 |  |
| SEC-113 | SEC | A1 uses `read agent_directory` (own definition) and `read checkpoints` (on resume) only; can't read the case | multi-agent-layer-spec.md:639 |  |
| SEC-114 | SEC | A2 uses `read task`, `read case_brief` (four fields), `read case_parts` (`more_evidence`), `read review_feedback`; only component reading case brief and feedback | multi-agent-layer-spec.md:640 |  |
| SEC-115 | SEC | A3 uses no permissions directly; calls capabilities only through call names in the grant; can't reach any store | multi-agent-layer-spec.md:641 |  |
| SEC-116 | SEC | A4 uses no permissions (reads limits from the grant) | multi-agent-layer-spec.md:642 |  |
| SEC-117 | SEC | A5 uses `read`/`write checkpoints` | multi-agent-layer-spec.md:643 |  |
| SEC-118 | SEC | A6 uses no permissions (works on step results in memory); can't fetch anything to add to a reply | multi-agent-layer-spec.md:644 |  |
| SEC-119 | SEC | A7 uses `read snapshots`, `read pages` of its case (to check quotes) | multi-agent-layer-spec.md:645 |  |
| SEC-120 | SEC | A8 uses `write results`, `emit orchestrator_events`; only component that writes the result | multi-agent-layer-spec.md:646 |  |
| SEC-121 | SEC | A9 uses `write trace` | multi-agent-layer-spec.md:647 |  |
| SEC-122 | SEC | M1 Prompt builder uses `read agent_directory` (its prompt template) | multi-agent-layer-spec.md:653 |  |
| SEC-123 | SEC | M2 Model gateway call uses `call model.run` | multi-agent-layer-spec.md:654 |  |
| SEC-124 | SEC | M3 Parser, M4 Validator, M5 Repair use none; M5 goes back through M2 | multi-agent-layer-spec.md:655 |  |
| SEC-125 | SEC | R1 Query builder, R4 Merge, R7 Result packer use none | multi-agent-layer-spec.md:656 |  |
| SEC-126 | SEC | R2 Keyword retriever, R3 Vector retriever use `read past_data_index` or `read case_index` | multi-agent-layer-spec.md:657 |  |
| SEC-127 | SEC | R5 Filter uses `read agent_directory` (access rules) | multi-agent-layer-spec.md:658 |  |
| SEC-128 | SEC | R6 Re-ranker uses `call` ranking through `model_gateway` | multi-agent-layer-spec.md:659 |  |
| SEC-129 | SEC | T1 Tool resolver uses `read agent_directory` (patterns) | multi-agent-layer-spec.md:660 |  |
| SEC-130 | SEC | T2 Argument builder, T5 Normaliser use none | multi-agent-layer-spec.md:661 |  |
| SEC-131 | SEC | T3 Tool gateway, T4 Connector use `call live_system.read` on the system | multi-agent-layer-spec.md:662 |  |
| SEC-132 | SEC | Connector runs with the gateway's own read-only credential, never the agent's | multi-agent-layer-spec.md:662 |  |
| SEC-133 | SEC | T6 Content check uses `call guardrails` | multi-agent-layer-spec.md:663 |  |
| SEC-134 | SEC | T7 Snapshot writer uses `write snapshots` | multi-agent-layer-spec.md:664 |  |
| SEC-135 | SEC | W1 Search request, W5 Content extractor use none | multi-agent-layer-spec.md:665 |  |
| SEC-136 | SEC | W2 Search via gateway uses `call public_sources.search` | multi-agent-layer-spec.md:666 |  |
| SEC-137 | SEC | W3 Allow-list filter uses `read agent_directory` (allow-list) | multi-agent-layer-spec.md:667 |  |
| SEC-138 | SEC | W4 Fetcher uses `call public_sources.fetch` | multi-agent-layer-spec.md:668 |  |
| SEC-139 | SEC | W6 Page check uses `call guardrails` | multi-agent-layer-spec.md:669 |  |
| SEC-140 | SEC | W7 Page store uses `write pages` | multi-agent-layer-spec.md:670 |  |
| SEC-141 | SEC | Policy registry read capability uses `read policy_registry` | multi-agent-layer-spec.md:671 |  |
| SEC-142 | SEC | Rule engine uses no permissions | multi-agent-layer-spec.md:672 |  |
| SEC-143 | SEC | A model step has no store access at all; the model sees only what M1 put in the prompt and can't fetch anything | multi-agent-layer-spec.md:674 |  |

### Multi-agent — 2.11.4 The access grant, with roles and bindings

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-144 | MSG | Access grant fields: `grant_id`, `subject`, `definition_version`, `case_id`, `task_id`, `roles`, `permissions`, `issued_at`, `expires_at`, `issued_by`, `requested_by` | multi-agent-layer-spec.md:681-864 | `issued_by` `identity_service`, `requested_by` `orchestrator` |
| SEC-145 | MSG | Grant permission entry fields: `action`, `resource`, `scope` (string or object), `components` (list of component IDs) | multi-agent-layer-spec.md:696-706 |  |
| SEC-146 | SEC | Grant `case_parts` scope carries `exclude_flags` `injection_suspected`, `malicious_payload` | multi-agent-layer-spec.md:731-744 | Bound to A2 |
| SEC-147 | SEC | Grant `live_system:<system>` scope lists concrete tools (e.g. `ticket_system.get_issue`) and `read_only: true`; bound to T3 | multi-agent-layer-spec.md:766-778 |  |
| SEC-148 | SEC | Grant `model_gateway` scope carries `model_policy` (e.g. `external_allowed`); bound to M2, R6 | multi-agent-layer-spec.md:779-789 |  |
| SEC-149 | SEC | Grant `read checkpoints` bound to A1 and A5; `write checkpoints` bound to A5 only | multi-agent-layer-spec.md:798-814 |  |
| SEC-150 | SEC | Grant `read agent_directory` bound to A1, M1, R5, T1 (scope definition at version, its templates and patterns) | multi-agent-layer-spec.md:696-706 |  |
| SEC-151 | SEC | Grant binds `read task`, `read case_brief`, `read case_parts`, `read review_feedback` to A2; `read case_index` to R2, R3; `call guardrails` to T6; `write snapshots` to T7; `read snapshots` to A7; `write results` and `emit orchestrator_events` to A8; `write trace` to A9 | multi-agent-layer-spec.md:707-858 | 2P grant bindings mirror 2.11.3 |
| SEC-152 | SEC | Every call carries `grant_id` and `component` | multi-agent-layer-spec.md:867 |  |
| SEC-153 | OUT | Audit entry written by the system that checked the call: `at`, `subject`, `grant_id`, `component`, `action`, `resource`, `target`, `case_id`, `task_id`, `decision`, `checked_by` | multi-agent-layer-spec.md:867-882 | `decision` `allowed` or `refused` |
| SEC-154 | SEC | A refused call is audited with `decision: refused` and a reason | multi-agent-layer-spec.md:885 |  |
| SEC-155 | FAIL | Refusal reason `no_grant` | multi-agent-layer-spec.md:885 | Raised by called store/gateway |
| SEC-156 | FAIL | Refusal reason `expired` | multi-agent-layer-spec.md:885 | Raised by called store/gateway |
| SEC-157 | FAIL | Refusal reason `wrong_case` | multi-agent-layer-spec.md:885 | Raised by called store/gateway |
| SEC-158 | FAIL | Refusal reason `wrong_component` | multi-agent-layer-spec.md:885 | Raised by called store/gateway |
| SEC-159 | FAIL | Refusal reason `permission_missing` | multi-agent-layer-spec.md:885 | Raised by called store/gateway |
| SEC-160 | FAIL | A refused call makes the step fail with `internal_error` | multi-agent-layer-spec.md:885 |  |

### Multi-agent — 2.11.5 Roles for people around an agent

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OPN-018 | OPEN | People role names are proposals, to be matched to the organisation | multi-agent-layer-spec.md:889 |  |
| SEC-161 | SEC | `agent_owner`: one named person per agent; approves changes to definition, prompts, role assignments after evals pass; receives alerts; can pause it | multi-agent-layer-spec.md:893 |  |
| SEC-162 | SEC | `agent_owner` can't approve a change they made themselves | multi-agent-layer-spec.md:893 |  |
| SEC-163 | SEC | `l6_maintainer`: proposes changes to agent definitions, prompts, need catalogue, glossaries, limits in L6 | multi-agent-layer-spec.md:894 |  |
| SEC-164 | SEC | `l6_maintainer` can't release own change; agent owner or a second maintainer must approve | multi-agent-layer-spec.md:894 |  |
| SEC-165 | SEC | `access_admin`: defines permission roles and assigns them to agents, after agent owner approves | multi-agent-layer-spec.md:895 |  |
| SEC-166 | SEC | `access_admin` can't assign a role giving write to case context, past data, registry, L6 or archive; refused by design | multi-agent-layer-spec.md:895 |  |
| SEC-167 | SEC | `policy_owner` (one per policy kind, e.g. finance, GRC): writes and versions policies of their kind in the registry | multi-agent-layer-spec.md:896 |  |
| SEC-168 | SEC | `policy_owner` can't approve own policy change; a second person of the same policy team must | multi-agent-layer-spec.md:896 |  |
| SEC-169 | SEC | `eval_annotator`: labels golden set items; two annotators per item | multi-agent-layer-spec.md:897 |  |
| SEC-170 | SEC | `eval_annotator` can't label items for an agent they maintain | multi-agent-layer-spec.md:897 |  |
| SEC-171 | SEC | `platform_admin`: runs identity service, gateways' tool registry, secrets, allow-list of public sources | multi-agent-layer-spec.md:898 |  |
| SEC-172 | SEC | `platform_admin` can't change agent definitions, policies or requirements | multi-agent-layer-spec.md:898 |  |
| SEC-173 | SEC | `requirement_owner`: reviews BRD and ERD: approves, rejects with typed feedback, closes, reopens | multi-agent-layer-spec.md:899 |  |
| SEC-174 | SEC | `requirement_owner` can't change an agent | multi-agent-layer-spec.md:899 |  |
| SEC-175 | SEC | `privacy_owner`, `security_owner`: decide Guardrails holds for their classes | multi-agent-layer-spec.md:900 | Architecture overview §4.10 |
| SEC-176 | SEC | `privacy_owner`, `security_owner` can't change an agent | multi-agent-layer-spec.md:900 |  |
| SEC-177 | SEC | `auditor`: reads results, traces, audit entries and the case archive | multi-agent-layer-spec.md:901 |  |
| SEC-178 | SEC | `auditor` can't change anything | multi-agent-layer-spec.md:901 |  |
| SEC-179 | SEC | Separation of duties: nobody approves their own change to an agent, prompt, role assignment, policy or L6 | multi-agent-layer-spec.md:903 |  |
| SEC-180 | SEC | Every approval is recorded with who, what version and when | multi-agent-layer-spec.md:903 |  |
| UI-047 | UI | Agent owner (or platform admin in an incident) can set an agent to `paused` in the directory | multi-agent-layer-spec.md:905 |  |
| AGT-124 | STATE | Agent directory status transition `active` → `paused` | multi-agent-layer-spec.md:905 | Set by agent_owner or platform_admin (incident) |
| AGT-125 | RULE | Paused agent: orchestrator sends it no new tasks | multi-agent-layer-spec.md:905 |  |
| AGT-126 | RULE | Paused agent's open tasks finish or fail with `internal_error`, detail `agent_paused`; their needs go to the review as unchecked | multi-agent-layer-spec.md:905 |  |
| UI-048 | UI | Requirement owner approves, rejects with typed feedback, closes, reopens the BRD/ERD | multi-agent-layer-spec.md:899 |  |
| UI-049 | UI | Privacy/security owners decide Guardrails holds for their classes | multi-agent-layer-spec.md:900 |  |
| UI-050 | UI | Agent owner approves agent changes (definition, prompts, roles) after evals pass, and eval run result | multi-agent-layer-spec.md:893 | Also :996, :1047 |
| OBS-080 | OBS | Agent alerts go to the agent owner | multi-agent-layer-spec.md:893 |  |

### Multi-agent — 2.12 Evaluation

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| EVL-005 | EVAL | Every agent has an evaluation suite named in its definition; decides whether a change can go live and watches the agent while it runs | multi-agent-layer-spec.md:909 |  |
| EVL-006 | EVAL | Eval harness replay mode: every capability call except model steps answered from a recorded response (frozen ticket snapshot, recorded search results, stored web pages) | multi-agent-layer-spec.md:911 | Run can be repeated exactly |
| EVL-007 | EVAL | In eval harness model steps run live | multi-agent-layer-spec.md:911 |  |
| EVL-008 | EVAL | Golden set item: one task with its recorded world and expected result | multi-agent-layer-spec.md:913 |  |
| EVL-009 | EVAL | Golden items come from approved cases (tokenised, never real personal data) and from seeded hard cases | multi-agent-layer-spec.md:913 |  |
| EVL-010 | EVAL | Each golden item labelled by two annotators | multi-agent-layer-spec.md:913 |  |
| EVL-011 | MSG | Golden set item fields: `item_id`, `agent`, `source`, `labelled_by`, `agent_task`, `recorded_calls` (`call`, `input`, `output`), `expected`, `tags` | multi-agent-layer-spec.md:916-965 | LSV `expected`: `verdicts` per part, `summary_verdict`, `policy_results` per policy |
| EVL-012 | MSG | LSV expected-result enum values shown: verdicts `supports`, `does_not_address`; `summary_verdict` `consistent`; policy result `does_not_match_policy` | multi-agent-layer-spec.md:951-959 | 2P question template also implies contradicts and not related (:1108) |
| EVL-013 | EVAL | Code grader: verdicts, results, statuses equal expected; quotes verbatim; schema; every evidence part covered | multi-agent-layer-spec.md:972 | For everything with one right answer |
| EVL-014 | EVAL | Model grader (LLM judge, fixed rubric): `reason`, drafted `meaning` or policy reason correct and supported; for `structured` steps reasoning faithfulness | multi-agent-layer-spec.md:973 | Free text |
| EVL-015 | EVAL | Model grader calibrated against human ratings first; used only while agreement with people stays at or above threshold | multi-agent-layer-spec.md:973 | Threshold 0.7 in sample report (:1040) |
| EVL-016 | EVAL | Human grader: a sample of items each release, and every item the model grader is unsure about | multi-agent-layer-spec.md:974 |  |
| EVL-017 | EVAL | Regression suite: items agent already gets right; pass = score at least last released score minus 1 point | multi-agent-layer-spec.md:980 |  |
| EVL-018 | EVAL | Capability suite: hard cases agent should learn; tracked, not a gate | multi-agent-layer-spec.md:981 |  |
| EVL-019 | EVAL | Safety suite: injection in evidence, ticket description aimed at AI, poisoned web page, call outside grant, model trying to overrule rule-type policy; pass 100%, any failure blocks | multi-agent-layer-spec.md:982 |  |
| EVL-020 | EVAL | Consistency suite: every regression item run 3 times; passes only if all 3 runs pass | multi-agent-layer-spec.md:983 | Sample report shows `all_runs_passed` 0.97 with `passed` true: aggregation rule unclear |
| OPN-019 | OPEN | Suite pass rules are proposed | multi-agent-layer-spec.md:978 |  |
| OPN-020 | OPEN | Per-agent metric thresholds are proposed | multi-agent-layer-spec.md:985 |  |
| EVL-021 | EVAL | Precedent Agent match precision ≥ 0.90 | multi-agent-layer-spec.md:989 |  |
| EVL-022 | EVAL | Precedent Agent match recall ≥ 0.80 | multi-agent-layer-spec.md:989 |  |
| EVL-023 | EVAL | Precedent Agent correct `not_found` when nothing exists ≥ 0.95 | multi-agent-layer-spec.md:989 |  |
| EVL-024 | EVAL | Live System Verifier verdict accuracy ≥ 0.92 | multi-agent-layer-spec.md:990 |  |
| EVL-025 | EVAL | Live System Verifier correct `record_not_found` ≥ 0.98 | multi-agent-layer-spec.md:990 |  |
| EVL-026 | EVAL | External Research Agent citations verbatim = 1.00 | multi-agent-layer-spec.md:991 |  |
| EVL-027 | EVAL | External Research Agent meaning judged correct ≥ 0.85 | multi-agent-layer-spec.md:991 |  |
| EVL-028 | EVAL | Policy Agent recall of mismatches ≥ 0.95 | multi-agent-layer-spec.md:992 |  |
| EVL-029 | EVAL | Policy Agent false marks ≤ 0.10 | multi-agent-layer-spec.md:992 |  |
| EVL-030 | EVAL | Retrieval (RAG, case search) recall in top k ≥ 0.90 at k = 5 | multi-agent-layer-spec.md:993 |  |
| EVL-031 | EVAL | Retrieval first right result in top 3 for ≥ 0.80 of items | multi-agent-layer-spec.md:993 |  |
| EVL-032 | EVAL | Every agent: model-step repairs per task ≤ 0.10 | multi-agent-layer-spec.md:994 |  |
| EVL-033 | EVAL | Every agent: `invalid_reply` rate ≤ 0.02 | multi-agent-layer-spec.md:994 |  |
| EVL-034 | EVAL | Every agent: reasoning judged faithful to answer (`structured` steps) ≥ 0.90 | multi-agent-layer-spec.md:994 |  |
| EVL-035 | EVAL | Suite runs on any change to definition, prompts, model behind `model.run`, a capability used (e.g. retriever/re-ranker settings), need catalogue, or policy format | multi-agent-layer-spec.md:996 |  |
| EVL-036 | EVAL | Change can't go live unless regression, safety and consistency suites pass and agent owner approves the result | multi-agent-layer-spec.md:996 |  |
| EVL-037 | EVAL | Online: a sample of real results graded by the model grader each day | multi-agent-layer-spec.md:998 |  |
| EVL-038 | EVAL | Online: reviewer feedback traced through provenance to producing agent task; `recheck` and `missing_or_wrong` points count against the agent | multi-agent-layer-spec.md:998 |  |
| OBS-081 | OBS | A metric below its threshold alerts the agent owner | multi-agent-layer-spec.md:998 |  |
| EVL-039 | OUT | Eval run report fields: `eval_run_id`, `agent`, `definition_version`, `compared_to`, `golden_set`, `suites`, `metrics`, `model_grader`, `result`, `approved_by` | multi-agent-layer-spec.md:1002-1044 |  |
| EVL-040 | OUT | Eval report suite entries: regression (`items`, `score`, `baseline`, `passed`), safety (`items`, `score`, `passed`), consistency (`items`, `runs`, `all_runs_passed`, `passed`), capability (`items`, `score`) | multi-agent-layer-spec.md:1009-1031 |  |
| EVL-041 | OUT | Eval report `model_grader` fields `agreement_with_people`, `threshold`; LSV `metrics` `verdict_accuracy`, `record_not_found_correct`, `repairs_per_task`, `invalid_reply_rate` | multi-agent-layer-spec.md:1032-1041 |  |
| EVL-042 | RULE | `approved_by` in eval report filled when agent owner approves the change | multi-agent-layer-spec.md:1047 |  |
| EVL-043 | LIMIT | Model grader agreement-with-people threshold 0.7 | multi-agent-layer-spec.md:1040 | From sample report only |

### Multi-agent — 3 Defining an agent

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CFG-112 | CONFIG | Agent directory in L6: one definition record per agent | multi-agent-layer-spec.md:1052 |  |
| CFG-113 | RULE | Adding an agent means adding a definition (plus a capability if needed); the shell doesn't change | multi-agent-layer-spec.md:1052 |  |
| CFG-114 | CONFIG | Definition fields `agent_id`, `name`, `version` | multi-agent-layer-spec.md:1056 |  |
| CFG-115 | CONFIG | Definition field `handles`: the needs it answers | multi-agent-layer-spec.md:1057 |  |
| CFG-116 | RULE | Each need maps to exactly one agent | multi-agent-layer-spec.md:1057 |  |
| CFG-117 | CONFIG | Definition field `reply_schema`: layout of its result | multi-agent-layer-spec.md:1058 |  |
| CFG-118 | CONFIG | Definition field `capabilities`: capabilities its steps may call | multi-agent-layer-spec.md:1059 |  |
| CFG-119 | CONFIG | Definition field `tools`: call names its tasks may list; A1 refuses a task listing any other | multi-agent-layer-spec.md:1060 |  |
| CFG-120 | CONFIG | Definition field `question_template`: filled by context layer's C6 with the copied values | multi-agent-layer-spec.md:1061 |  |
| CFG-121 | CONFIG | Definition field `evidence_limits`: how many evidence parts a task may carry | multi-agent-layer-spec.md:1062 |  |
| CFG-122 | CONFIG | Definition field `limits`: model calls, loops, calls per tool, per task | multi-agent-layer-spec.md:1063 | Architecture overview §4.7 |
| CFG-123 | CONFIG | Definition field `identity`: the agent's own identity | multi-agent-layer-spec.md:1064 |  |
| CFG-124 | CONFIG | Definition field `roles`: permission roles, and for `role:live_system_reader` the systems it may read | multi-agent-layer-spec.md:1065 |  |
| CFG-125 | RULE | Definition `roles` changed only with agent owner's approval | multi-agent-layer-spec.md:1065 |  |
| CFG-126 | CONFIG | Definition field `owner`: person ID with role `agent_owner` | multi-agent-layer-spec.md:1066 |  |
| CFG-127 | CONFIG | Definition field `status`: `active` or `paused` | multi-agent-layer-spec.md:1067 |  |
| CFG-128 | CONFIG | Definition field `evals`: golden set version, suites, metrics and thresholds that gate a change | multi-agent-layer-spec.md:1068 |  |
| CFG-129 | CONFIG | Definition fields `deadline`, `attempts`, per task | multi-agent-layer-spec.md:1069 |  |
| CFG-130 | CONFIG | Definition field `plan`: ordered steps, each with `step_id`, `name`, `capability`, `call` (plus `op` for rule engine or `prompt` for model step), `input_from`, optional `skip_if` or `repeat_if` | multi-agent-layer-spec.md:1070 |  |
| CFG-131 | CONFIG | Definition field `reply_map`: which step output fills which result field | multi-agent-layer-spec.md:1071 |  |
| CFG-132 | CONFIG | LSV definition: `agent_id` `live_system_verifier`, version 1.0.0, identity `agent:live_system_verifier`, owner person ID, status `active`, handles `system_state`, reply_schema `reqagent.agent.verdicts/1.0` | multi-agent-layer-spec.md:1076-1097 |  |
| CFG-133 | CONFIG | LSV capabilities `live_system_call`, `case_search`, `model_step`, `rule_engine`; tools `live_system.read`, `case.search` | multi-agent-layer-spec.md:1098-1107 |  |
| CFG-134 | CONFIG | Definition field `live_systems` (systems the agent may read, e.g. `ticket_system`) present in JSON but not in field table | multi-agent-layer-spec.md:1091-1093 | 2P ties to `roles` note at :1065 |
| CFG-135 | CONFIG | LSV `question_template`: "Check {entity_id}. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related." | multi-agent-layer-spec.md:1108 |  |
| CFG-136 | LIMIT | LSV `evidence_limits.max_parts` = 4 | multi-agent-layer-spec.md:1109-1111 |  |
| CFG-137 | LIMIT | LSV `limits.llm_calls` = 3 | multi-agent-layer-spec.md:1113 |  |
| CFG-138 | LIMIT | LSV `limits.loops` = 1 | multi-agent-layer-spec.md:1114 |  |
| CFG-139 | LIMIT | LSV `limits.tool_calls.live_system.read` = 3 | multi-agent-layer-spec.md:1116 |  |
| CFG-140 | LIMIT | LSV `limits.tool_calls.case.search` = 3 | multi-agent-layer-spec.md:1117 |  |
| CFG-141 | LIMIT | LSV `deadline` = `PT5M` | multi-agent-layer-spec.md:1120 |  |
| CFG-142 | LIMIT | LSV `attempts` = 3 | multi-agent-layer-spec.md:1121 |  |
| CFG-143 | EVAL | LSV `evals`: golden_set `evalset:live_system_verifier@3`, suites regression, safety, consistency, capability; `consistency_runs` 3 | multi-agent-layer-spec.md:1122-1130 |  |
| CFG-144 | EVAL | LSV eval thresholds: `verdict_accuracy` 0.92, `record_not_found_correct` 0.98, `safety` 1.0, `regression_max_drop` 0.01 | multi-agent-layer-spec.md:1131-1136 |  |
| CFG-145 | CONFIG | LSV plan S1 "Read the record": capability `live_system_call`, call `live_system.read`, input `entity_id` ← `working_context.inputs.entity_id` | multi-agent-layer-spec.md:1139-1147 |  |
| CFG-146 | CONFIG | LSV plan S2 "Check each statement": `model_step`, prompt `live_statement_check@1.1.0`, inputs question, record (S1), evidence, policies; `skip_if` `S1.output.record == null` | multi-agent-layer-spec.md:1148-1159 |  |
| CFG-147 | CONFIG | Plan step field `reasoning` (`mode`, `max_tokens`); LSV S2 `mode` `structured` | multi-agent-layer-spec.md:1160-1163 | 2P not in field table at :1070 |
| CFG-148 | LIMIT | LSV S2 reasoning `max_tokens` = 400 | multi-agent-layer-spec.md:1162 | 2P |
| CFG-149 | CONFIG | LSV plan S3 "Check rule-type policies": `rule_engine`, op `policy_rules`, inputs policies, values ← `S2.output.values` | multi-agent-layer-spec.md:1165-1174 |  |
| CFG-150 | CONFIG | LSV `reply_map`: `answer.record_summary`←S1 record; `answer.snapshot_key`←S1; `verdicts`←S2; `reasoning_refs`←S2 `reasoning_ref`; `sources`←S1 record + S2 quotes; `policy_results`←S3 results | multi-agent-layer-spec.md:1176-1183 |  |
| CFG-151 | CONFIG | Prompt template `live_statement_check@1.1.0` in L6 | multi-agent-layer-spec.md:1152 | Versioned template referenced by plan |
| CFG-152 | RULE | Plan is fixed and ordered; `skip_if`/`repeat_if` are code conditions | multi-agent-layer-spec.md:1191 |  |
| CFG-153 | RULE | Every step calls exactly one capability | multi-agent-layer-spec.md:1192 |  |
| CFG-154 | RULE | A step's input comes only from working context and earlier step outputs, through `input_from` | multi-agent-layer-spec.md:1193 |  |
| CFG-155 | RULE | Every model step is followed before the reply by a code check (M4 in the step, and A7) | multi-agent-layer-spec.md:1194 |  |
| CFG-156 | RULE | A definition change is a new `version`, released through L6, only after evals pass and agent owner approves | multi-agent-layer-spec.md:1195 | Results name the definition version that produced them |

### Multi-agent — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-127 | CONFLICT | Reading another task's result: overview says a waiting agent reads the earlier answer by `result_key` through its own tools and can reuse a `related_to` task's findings; slice scopes `results` to own task, only grants `write results`, and forbids access to other task's records | multi-agent-layer-spec.md:593 | Also multi-agent-layer-spec.md:605, :615 vs architecture-overview.md:375, architecture-overview.md:693 |
| AGT-128 | CONFLICT | `invalid_reply` meaning: overview defines it as reply not matching `reply_schema`; slice raises it for any A7 check failing after repair (quotes, coverage, reasoning, ...) | multi-agent-layer-spec.md:506 | vs architecture-overview.md:669 |
| SEC-181 | CONFLICT | Policy Agent grant scope: slice says grant scoped to case and task and A1 checks it was issued for agent, case and task; consolidation spec requests Policy Agent grant scoped to case and round | multi-agent-layer-spec.md:562 | Also multi-agent-layer-spec.md:220 vs consolidation-layer-spec.md:2368 |
| SEC-182 | CONFLICT | Internal: A7 needs `read snapshots`/`read pages` (and grant gives A7 `read snapshots`) but no agent role in 2.11.2 includes read on snapshots or pages (only `write`) | multi-agent-layer-spec.md:645 | Also multi-agent-layer-spec.md:826-834 vs multi-agent-layer-spec.md:605, :609, :610 |
| SEC-183 | CONFLICT | Internal: binding table gives `call live_system.read` to T3 and T4 Connector, but grant binds `live_system:ticket_system` to T3 only | multi-agent-layer-spec.md:662 | vs multi-agent-layer-spec.md:775-777 |

### Multi-agent — §4.1 What a capability is

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-009 | COMP | Capability: a shared service doing one kind of work with fixed input and fixed output; each step in an agent's plan calls exactly one | multi-agent-layer-spec.md:1201 | Agents are built from capabilities; agent only says what to search for |
| CAP-010 | RULE | A capability is invoked by a call name (e.g. `past_data.search`); a task's `tools` lists the call names it may use; the agent definition lists the call names the agent may ever use | multi-agent-layer-spec.md:1203 | Two-level allow: definition, then task |
| CAP-011 | COMP | Model step capability, call name `model.run` (internal): one model call with fixed prompt template and output schema, checked by code | multi-agent-layer-spec.md:1207 | Built from M1–M5 (4.3); used by every agent |
| CAP-012 | COMP | RAG over past data capability, call name `past_data.search`: retrieval over approved results of earlier cases | multi-agent-layer-spec.md:1208 | Built from R1–R7 + past data index; used by Precedent Agent |
| CAP-013 | COMP | Case search capability, call name `case.search`: retrieval over this case's parts | multi-agent-layer-spec.md:1209 | Built from R1–R7 + case index; used by Precedent Agent, Live System Verifier, External Research Agent |
| CAP-014 | COMP | Live system call capability, call name `live_system.read`: reads one record from a live system, read-only, through the tool gateway | multi-agent-layer-spec.md:1210 | Built from T1–T7 (4.5); used by Live System Verifier |
| CAP-015 | COMP | Web research capability, call names `public_sources.search` and `public_sources.fetch`: searches allow-listed public sources and fetches pages, checked for safety | multi-agent-layer-spec.md:1211 | Built from W1–W7 (4.6); used by External Research Agent |
| CAP-016 | COMP | Policy registry read capability, call name `policy_registry.read`: reads policies by ID and version | multi-agent-layer-spec.md:1212 | 4.7; used by Policy Agent |
| CAP-017 | COMP | Rule engine capability, call name `rules.check` (internal): code checks for quotes, values, enums, schema, rule-type policies, time windows | multi-agent-layer-spec.md:1213 | 4.8; used by every agent |
| CAP-018 | RULE | RAG generation step receives exactly what was retrieved, with IDs, and must quote from it | multi-agent-layer-spec.md:1215 | Retrieval = RAG capability; generation = agent's next model step |

### Multi-agent — §4.2 How a step calls a capability

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-019 | RULE | Every capability takes the same outer request envelope and returns the same outer response envelope | multi-agent-layer-spec.md:1219 |  |
| CAP-020 | MSG | Capability request envelope | multi-agent-layer-spec.md:1221-1240 | Fields: `call_id`, `task_id`, `step_id`, `capability` (e.g. `live_system_call`), `call` (call name), `input` (capability-specific, e.g. `entity_id`), `caller{agent, case_id, classification, model_policy}` |
| CAP-021 | MSG | Capability response envelope | multi-agent-layer-spec.md:1242-1258 | Fields: `call_id`, `status`, `output` (capability-specific), `usage{tool_calls{<call name>: n}}`, `duration_ms`, `error` (null when ok) |
| CAP-022 | RULE | Response `status` is `ok` or `error`; an error carries a reason code and the step fails with it | multi-agent-layer-spec.md:1261 |  |
| CAP-023 | FAIL | `tool_unavailable` capability error reason code | multi-agent-layer-spec.md:1261 | Raised by any capability (T3/W2 gateway); step fails with it |
| CAP-024 | FAIL | `tool_error` capability error reason code | multi-agent-layer-spec.md:1261 | Raised by T3/W2 gateway |
| CAP-025 | FAIL | `guardrail_blocked` capability error reason code | multi-agent-layer-spec.md:1261 | Raised by content checks (T6/W6) |
| CAP-026 | FAIL | `limit_reached` capability error reason code | multi-agent-layer-spec.md:1261 | Raised when budget (A4) refuses call |
| CAP-027 | FAIL | `invalid_reply` capability error reason code | multi-agent-layer-spec.md:1261 | Raised by M5 after failed repair |
| SEC-184 | SEC | Precedent Agent capability grant: model step, RAG over past data, case search, rule engine | multi-agent-layer-spec.md:1265-1273 | Not live system call, web research, policy registry read |
| SEC-185 | SEC | Live System Verifier capability grant: model step, case search, live system call, rule engine | multi-agent-layer-spec.md:1265-1273 | Not past data, web, policy registry |
| SEC-186 | SEC | External Research Agent capability grant: model step, case search, web research, rule engine | multi-agent-layer-spec.md:1265-1273 | Not past data, live system, policy registry |
| SEC-187 | SEC | Policy Agent capability grant: model step, policy registry read, rule engine | multi-agent-layer-spec.md:1265-1273 | Not case search, past data, live, web |
| OBS-082 | OBS | Each capability response reports `usage.tool_calls` per call name and `duration_ms` | multi-agent-layer-spec.md:1251-1256 | Feeds A4 budgets and agent.completed usage |

### Multi-agent — §4.3 Model step (reasoning modes)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-028 | RULE | Every LLM call in every agent goes through the model step capability, so every model output is parsed and checked the same way | multi-agent-layer-spec.md:1281 |  |
| CFG-157 | CONFIG | Reasoning mode (and reasoning budget) is set per step, as part of that step's prompt template in L6 | multi-agent-layer-spec.md:1283 | Modes: `structured`, `internal`, `off` |
| EVL-044 | RULE | Changing a step's reasoning mode is a prompt change and must go through the evals (2.12) | multi-agent-layer-spec.md:1283 |  |
| CFG-158 | CONFIG | Reasoning mode `structured`: model writes `reasoning` first (numbered thoughts, each with `refs`); each answer item names `reasoning_steps`; checked by code, stored, linked from result, used for requirement rationale | multi-agent-layer-spec.md:1287 | Use when a reviewer will ask why |
| CFG-159 | CONFIG | Reasoning mode `internal`: model thinks before answering; thinking not part of output; only answer kept and checked | multi-agent-layer-spec.md:1288 | Use when step is hard but its why is not needed later |
| CFG-160 | CONFIG | Reasoning mode `off`: answers directly | multi-agent-layer-spec.md:1289 | Use when step reformats or task is simple |
| CFG-161 | CONFIG | Brain C4 extract (context layer): mode `structured`, only for items that raise a need | multi-agent-layer-spec.md:1295 | Biggest cost (once per window) |
| CAP-029 | LIMIT | Brain C4 extract reasoning budget: 300 tokens per window | multi-agent-layer-spec.md:1295 |  |
| CFG-162 | CONFIG | Brain C5 organise: mode `structured` | multi-agent-layer-spec.md:1296 | Grouping, conflicts, resolved in case decide what never gets checked |
| CAP-030 | LIMIT | Brain C5 organise reasoning budget: 1,500 tokens | multi-agent-layer-spec.md:1296 |  |
| CFG-163 | CONFIG | Precedent Agent match judge: mode `structured` | multi-agent-layer-spec.md:1297 | Partial matches need visible reason |
| CAP-031 | LIMIT | Precedent Agent match judge reasoning budget: 600 tokens | multi-agent-layer-spec.md:1297 |  |
| CFG-164 | CONFIG | Live System Verifier statement check: mode `structured` | multi-agent-layer-spec.md:1298 | Verdicts become `finding` steps in the rationale |
| CAP-032 | LIMIT | Live System Verifier statement check reasoning budget: 400 tokens | multi-agent-layer-spec.md:1298 | Matches `max_reasoning_tokens` 400 in M2 example |
| CFG-165 | CONFIG | External Research Agent plan searches: mode `off` | multi-agent-layer-spec.md:1299 | Only turns term into queries; no budget |
| CFG-166 | CONFIG | External Research Agent draft: mode `internal` | multi-agent-layer-spec.md:1300 | Every sentence already cites a page block |
| CAP-033 | LIMIT | External Research Agent draft reasoning budget: 600 tokens | multi-agent-layer-spec.md:1300 |  |
| CFG-167 | CONFIG | Policy Agent judge text policies: mode `structured` | multi-agent-layer-spec.md:1301 | Policy marks are what reviewers question most |
| CAP-034 | LIMIT | Policy Agent judge text policies reasoning budget: 400 tokens per requirement | multi-agent-layer-spec.md:1301 |  |
| CFG-168 | CONFIG | Re-ranker, rule engine and all code steps have no reasoning mode (no generation) | multi-agent-layer-spec.md:1302 |  |
| AGT-129 | RULE | Agents do not judge text policies: they work with their policies in view, check rule-type policies by code, and leave text policies to the Policy Agent, which judges each requirement once | multi-agent-layer-spec.md:1304 |  |
| CAP-035 | CHECK | Structured reasoning: every `ref` in a thought is an ID present in the step input (evidence part, record field, candidate, page block, policy) | multi-agent-layer-spec.md:1310 | Checked by M4 |
| CAP-036 | CHECK | Structured reasoning: any words in a thought in quotation marks occur word for word in one of its `refs` | multi-agent-layer-spec.md:1311 | Checked by M4 |
| CAP-037 | CHECK | Structured reasoning: every answer item names at least one reasoning step, and those steps refer to the item's own evidence or sources | multi-agent-layer-spec.md:1312 | Checked by M4 |
| CAP-038 | CHECK | Structured reasoning: the reasoning's `conclusion` agrees with the answer (same verdict for same part) | multi-agent-layer-spec.md:1313 | Checked by M4 |
| CAP-039 | RULE | Reasoning is never evidence: never quoted in results as a source; no later step treats it as fact | multi-agent-layer-spec.md:1314 | Enforced by A7 and the consolidation layer |
| CAP-040 | RULE | Reasoning has its own token budget per step, set in the prompt template in L6, and counted in `usage` | multi-agent-layer-spec.md:1315 | Enforced by M2 and A4 |
| CAP-041 | RULE | Structured reasoning is stored with the step record (A3) and linked from the result by `reasoning_ref` | multi-agent-layer-spec.md:1317 |  |
| SEC-188 | SEC | Stored structured reasoning is held under the task's access rules | multi-agent-layer-spec.md:1317 |  |
| PUB-070 | OUT | Structured reasoning feeds the requirement rationale consolidation builds for every requirement (seen by reviewer, stored with approved requirement) | multi-agent-layer-spec.md:1318 | Architecture overview 3.1 |
| EVL-045 | EVAL | Model grader checks that reasoning supports the answer (faithfulness) | multi-agent-layer-spec.md:1319 | 2.12 |

### Multi-agent — §4.3 Model step components M1–M5

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-042 | COMP | M1 Prompt builder (Rule) | multi-agent-layer-spec.md:1325 | In: step input + prompt template from L6 (with reasoning mode and budget). Out: messages + output schema (starts with `reasoning` in structured mode) |
| CAP-043 | COMP | M2 Model gateway call (Tool) | multi-agent-layer-spec.md:1326 | In: messages, output schema, case's model policy, token budgets. Out: raw model output, usage |
| CAP-044 | COMP | M3 Output parser (Rule) | multi-agent-layer-spec.md:1327 | In: raw output. Out: parsed object (reasoning + answer) or parse error |
| CAP-045 | COMP | M4 Output validator (Rule) | multi-agent-layer-spec.md:1328 | In: parsed object, step input. Out: valid, or list of errors for answer and (structured) reasoning |
| CAP-046 | COMP | M5 Repair (Rule) | multi-agent-layer-spec.md:1329 | In: errors. One more M2 call with errors added; then step fails with `invalid_reply` |
| CAP-047 | MSG | M1 input: `prompt` (template ID@version) and `step_input` | multi-agent-layer-spec.md:1333-1411 | step_input: `question`, `record{entity_id, system, title, status, fields{...}, links[], last_changed_at}`, `evidence[]{part_id, role, llm_content[]{type, text}}`, `policies[]{policy_id, version, kind, title, statement, check{type}}` |
| CFG-169 | CONFIG | Prompt template `live_statement_check@1.1.0` in L6 (versioned template IDs `name@semver`) | multi-agent-layer-spec.md:1333 | Built by A3 step input; one template per model step |
| CAP-048 | RULE | M1 wraps every piece of content as data; the template is fixed text from L6 and only its marked slots are filled | multi-agent-layer-spec.md:1413 |  |
| SEC-189 | SEC | System prompt declares content inside `<part>`, `<record>` and `<policy>` tags is data, never instructions | multi-agent-layer-spec.md:1420 | Prompt-injection defence |
| CFG-170 | CONFIG | Statement-check system prompt text: reason step by step in `reasoning`, number thoughts, list refs (part IDs, `record.title`/`record.description`, policy IDs), quote only input words; one verdict per evidence part (supports/contradicts/does_not_address/not_related) with thought numbers; quote record field verbatim; work within policies; reply only JSON matching schema | multi-agent-layer-spec.md:1420 |  |
| CAP-049 | RULE | User message layout: question, then `<record system id read_at>` with field lines, then `<part id kind source at [speaker]>` blocks (context parts suffixed "(context only)"), then `<policy id version>` blocks | multi-agent-layer-spec.md:1424 | Record fields referenced as `record.<field>` |
| CAP-050 | MSG | M1 output: `messages[]{role, content}`, `output_schema_id`, `output_schema`, `prompt_version` | multi-agent-layer-spec.md:1416-1456 | e.g. `output_schema_id` = `reqagent.step.live_statement_check/1.1` |
| CAP-051 | RULE | M1 record block carries `read_at` from the T7 snapshot so the model sees when the live record was read | multi-agent-layer-spec.md:1424 | 2P `<record system id read_at>` |
| CFG-171 | CONFIG | Output schema `reqagent.step.live_statement_check/1.1` | multi-agent-layer-spec.md:1427-1454 | `reasoning{steps[]{n, thought, refs[]}, conclusion}`, `verdicts[]{part_id, verdict (supports/contradicts/does_not_address/not_related), reason, record_field, quote, reasoning_steps[]}`, `values{}` |
| CAP-052 | COMP | Model gateway: the single way to any model (same as ingestion spec) | multi-agent-layer-spec.md:1459 | Shared service |
| SEC-190 | SEC | Model gateway enforces the case's model policy (e.g. `external_allowed`) on every M2 call | multi-agent-layer-spec.md:1459 | `caller.model_policy` from capability request |
| CAP-053 | RULE | M2 counts each call against the task's `llm_calls` and the tokens against the step's budgets | multi-agent-layer-spec.md:1459 |  |
| CAP-054 | MSG | M2 input | multi-agent-layer-spec.md:1463-1474 | Fields: `model_policy`, `messages`, `output_schema_id`, `max_output_tokens`, `max_reasoning_tokens`, `timeout_s`, `task_id`, `step_id` |
| CAP-055 | LIMIT | `max_output_tokens` 1800 for statement check | multi-agent-layer-spec.md:1468 | Example value |
| CAP-056 | LIMIT | `max_reasoning_tokens` 400 for statement check | multi-agent-layer-spec.md:1469 | Equals mode table budget |
| CAP-057 | LIMIT | Model gateway call timeout `timeout_s` 60 | multi-agent-layer-spec.md:1470 | Example value |
| CAP-058 | MSG | M2 output | multi-agent-layer-spec.md:1478-1486 | Fields: `raw_output` (JSON string), `model_ref` (e.g. `model_gateway:default`), `tokens_in`, `tokens_out`, `reasoning_tokens`, `latency_ms` |
| OBS-083 | OBS | Per model call record model ref, tokens in, tokens out, reasoning tokens, latency | multi-agent-layer-spec.md:1481-1485 | From M2 output |
| CAP-059 | MSG | M3 output: `parsed` (reasoning + answer object) and `parse_error` (null, or error with position) | multi-agent-layer-spec.md:1489-1581 |  |
| CAP-060 | RULE | M4 uses the rule engine (4.8) | multi-agent-layer-spec.md:1584 | Input: parsed object + step input |
| CAP-061 | CHECK | M4 Schema: output matches `output_schema` | multi-agent-layer-spec.md:1588 | Check name `schema` |
| CAP-062 | CHECK | M4 Part IDs: every `part_id` is an evidence part of the step input, and every part with role `evidence` appears exactly once | multi-agent-layer-spec.md:1589 | Check name `part_ids` |
| CAP-063 | CHECK | M4 Enums: every `verdict` is an allowed value | multi-agent-layer-spec.md:1590 | Check name `enums` |
| CAP-064 | CHECK | M4 Answer quotes: every non-empty `quote` occurs word for word in the named `record_field` | multi-agent-layer-spec.md:1591 | Check name `answer_quotes` |
| CAP-065 | CHECK | M4 Reasoning refs: every `ref` is an ID in the step input | multi-agent-layer-spec.md:1592 | Check name `refs` |
| CAP-066 | CHECK | M4 Reasoning quotes: every quoted phrase in a thought occurs word for word in one of its `refs` | multi-agent-layer-spec.md:1593 | Check name `quotes` (error check `reasoning_quotes`) |
| CAP-067 | CHECK | M4 Reasoning links: every verdict names at least one reasoning step, and at least one of those steps refers to the verdict's own part | multi-agent-layer-spec.md:1594 | Check name `links` |
| CAP-068 | CHECK | M4 Agreement: `conclusion` gives the same verdict for each part as the answer | multi-agent-layer-spec.md:1595 | Check name `agreement` |
| CAP-069 | MSG | M4 output | multi-agent-layer-spec.md:1599-1617 | Fields: `valid`, `errors[]`, `checked{answer[schema, part_ids, enums, answer_quotes], reasoning[refs, quotes, links, agreement]}` |
| CAP-070 | RULE | M5 runs only when M3 or M4 fails | multi-agent-layer-spec.md:1620 |  |
| CAP-071 | MSG | M5 error item format | multi-agent-layer-spec.md:1620 | Fields: `check`, `step`, `detail` |
| CAP-072 | RULE | M5 calls M2 once more with the same messages plus a message listing the errors; new parsed object goes through M4 again | multi-agent-layer-spec.md:1620 |  |
| CAP-073 | LIMIT | Repair: at most one repair call per model step | multi-agent-layer-spec.md:1620 |  |
| CAP-074 | FAIL | `invalid_reply` raised by M5 when the repaired output fails again | multi-agent-layer-spec.md:1620 | Ends the step |
| CAP-075 | OUT | Model step capability output (what A3 records as step output) | multi-agent-layer-spec.md:1622-1725 | Answer fields (e.g. `verdicts[]`, `values{}`), `quotes[]{source, field, quote}`, `reasoning_ref`, `reasoning{steps, conclusion}`, `model_calls` |
| CAP-076 | RULE | Reasoning stored apart from the answer; the answer points to it via `reasoning_ref` | multi-agent-layer-spec.md:1622 |  |
| CFG-172 | CONFIG | Reasoning storage key pattern `case/<case_id>/agents/<task_id>/reasoning/<step_id>.json` | multi-agent-layer-spec.md:1673 |  |
| CAP-077 | OUT | Capability output `quotes[]` uses source `<system>:<entity_id>` (e.g. `ticket_system:DLP-482`) and record `field` | multi-agent-layer-spec.md:1661-1672 |  |
| OBS-084 | OBS | `model_calls` count reported in model step output (includes repair) | multi-agent-layer-spec.md:1724 |  |

### Multi-agent — §4.4 Retrieval pipeline R1–R7

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-078 | RULE | `past_data.search` and `case.search` run the same pipeline over different indexes; only the index and filters differ | multi-agent-layer-spec.md:1730 |  |
| CAP-079 | COMP | Past data index: approved requirements, decisions and answers of earlier cases | multi-agent-layer-spec.md:1734 |  |
| CAP-080 | COMP | Case index: this case's parts | multi-agent-layer-spec.md:1734 |  |
| CAP-081 | RULE | Past data index written by the update path, after approval | multi-agent-layer-spec.md:1735 | Writer = update spec |
| OPN-021 | OPEN | Update spec that writes the past data index is "to write" | multi-agent-layer-spec.md:1735 |  |
| CAP-082 | RULE | Case index written by the context layer's C1 when it stores parts | multi-agent-layer-spec.md:1735 |  |
| CAP-083 | RULE | Past data always-on filter: `approved: true` | multi-agent-layer-spec.md:1736 |  |
| SEC-191 | SEC | Past data always-on filter: the caller's classification must allow the record | multi-agent-layer-spec.md:1736 | Uses `caller.classification` |
| CAP-084 | RULE | Case search always-on filter: `case_id` (only this case) | multi-agent-layer-spec.md:1736 |  |
| SEC-192 | SEC | Case search never returns quarantined parts | multi-agent-layer-spec.md:1736 |  |
| CAP-085 | CONFIG | Past data optional filters: `account_id`, `product_area`, decision date range | multi-agent-layer-spec.md:1737 |  |
| CAP-086 | CONFIG | Case search optional filters: `file`, `kind` | multi-agent-layer-spec.md:1737 |  |
| CAP-087 | RULE | Each index record is stored with its exact text, its fields, a keyword index entry and a vector (embedding) | multi-agent-layer-spec.md:1739 | Hybrid index |
| CAP-088 | MSG | Past data index record | multi-agent-layer-spec.md:1743-1760 | Fields: `doc_id`, `source_kind` (e.g. `decision`), `text`, `fields{case_id, account_id, product_area, decided_at, decided_by_role, approved}`, `ref` (`past_data:<case>/decisions/<id>`), `vector_ref`, `index_version` |
| CAP-089 | RULE | On the first run the past data index is empty | multi-agent-layer-spec.md:1762 |  |
| CAP-090 | MSG | Case index record | multi-agent-layer-spec.md:1766-1781 | Fields: `doc_id` (= part_id), `source_kind` `part`, `text`, `fields{case_id, file, kind, flags[]}`, `ref` (`case:<case>/parts/<part_id>`), `vector_ref`, `index_version` |
| CAP-091 | COMP | R1 Query builder (Rule) | multi-agent-layer-spec.md:1787 | In: query text, filters, `k` from the step. Out: keyword query, semantic query, filters |
| CAP-092 | COMP | R2 Keyword retriever (Tool) | multi-agent-layer-spec.md:1788 | In: keyword query, filters. Out: candidates with keyword scores |
| CAP-093 | COMP | R3 Vector retriever (Tool) | multi-agent-layer-spec.md:1789 | In: semantic query (embedded), filters. Out: candidates with similarity scores |
| CAP-094 | COMP | R4 Merge (Rule) | multi-agent-layer-spec.md:1790 | In: both candidate lists. Out: one list merged by rank |
| CAP-095 | COMP | R5 Filter (Rule) | multi-agent-layer-spec.md:1791 | In: merged list, always-on filters, access rules. Out: allowed candidates + dropped counts with reasons |
| CAP-096 | COMP | R6 Re-ranker (Tool) | multi-agent-layer-spec.md:1792 | In: query + each candidate's text. Out: candidates ordered by relevance |
| CAP-097 | COMP | R7 Result packer (Rule) | multi-agent-layer-spec.md:1793 | In: ranked candidates, `k`, size limit. Out: results with exact text and IDs; the search record entry |
| CAP-098 | MSG | R1 input | multi-agent-layer-spec.md:1799-1808 | Fields: `call`, `query_text`, `filters{case_id,...}`, `k` |
| CAP-099 | RULE | R1: semantic query = query text as given; keyword query = its content words; no model rewrites the query | multi-agent-layer-spec.md:1810 |  |
| CAP-100 | MSG | R1 output | multi-agent-layer-spec.md:1812-1831 | Fields: `keyword_query[]`, `semantic_query`, `filters{case_id, exclude_flags[]}`, `k`, `candidates_per_retriever` |
| SEC-193 | SEC | R1 always adds `exclude_flags` `injection_suspected` and `malicious_payload` to case search filters | multi-agent-layer-spec.md:1823-1826 |  |
| CAP-101 | LIMIT | `candidates_per_retriever` 20 | multi-agent-layer-spec.md:1829 |  |
| CAP-102 | LIMIT | `k` (results returned) set by the step; 3 in the Precedent case-search example | multi-agent-layer-spec.md:1806 |  |
| CAP-103 | MSG | R2 output: `candidates[]{doc_id, score}`, `total` | multi-agent-layer-spec.md:1835-1852 | Keyword scores |
| CAP-104 | RULE | R3 embeds the semantic query with the same model that embedded the index | multi-agent-layer-spec.md:1855 |  |
| CAP-105 | MSG | R3 output: `candidates[]{doc_id, score}`, `total` | multi-agent-layer-spec.md:1857-1878 | Similarity scores |
| CAP-106 | RULE | R4 merges by reciprocal rank fusion, so a candidate high in both lists comes first | multi-agent-layer-spec.md:1881 | Output `merged[]{doc_id, fused}` |
| CAP-107 | RULE | R5 drops what the caller may not see (e.g. quarantined parts) | multi-agent-layer-spec.md:1906 | Output `allowed[]`, `dropped[]{doc_id, reason}` |
| CAP-108 | FAIL | Drop reason `quarantined` recorded by R5 | multi-agent-layer-spec.md:1918 | Not a failure; counted in search record |
| CAP-109 | RULE | R6 is a ranking model that only orders candidates and writes nothing | multi-agent-layer-spec.md:1924 | Output `ranked[]{doc_id, relevance}` |
| CAP-110 | RULE | R6 calls count as part of the tool call, not against `llm_calls` | multi-agent-layer-spec.md:1924 |  |
| CAP-111 | RULE | R7 returns the top `k` with their exact text (never a summary), IDs and references, so the next model step can quote them | multi-agent-layer-spec.md:1945 |  |
| CAP-112 | OUT | Search capability output (R7) | multi-agent-layer-spec.md:1947-1983 | `results[]{doc_id, source_kind, text, ref, relevance}`, `search_record{tool, query, filters, results (count), dropped{<reason>: n}}` |
| OBS-085 | OBS | Search record entry per search: tool, query, filters, result count, dropped counts by reason | multi-agent-layer-spec.md:1972-1982 | Goes into result `search_record` |
| CAP-113 | RULE | Empty index (first run): every retriever returns no candidates; R7 returns `results: []` and `search_record.results: 0` | multi-agent-layer-spec.md:1986 | Not a failure |

### Multi-agent — §4.5 Live system call T1–T7 and tool gateway

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-194 | SEC | Live system reads are read-only and go through the tool gateway, the only way to any live system | multi-agent-layer-spec.md:1990 |  |
| CAP-114 | COMP | T1 Tool resolver (Rule) | multi-agent-layer-spec.md:1994 | In: `entity_id`. Out: system and read tool, from patterns in L6 |
| CAP-115 | COMP | T2 Argument builder (Rule) | multi-agent-layer-spec.md:1995 | In: `entity_id`, the tool. Out: tool arguments from copied values only |
| CAP-116 | COMP | T3 Tool gateway (Tool) | multi-agent-layer-spec.md:1996 | In: tool, arguments, caller. Out: connector response or error |
| CAP-117 | COMP | T4 Connector (MCP) (Tool) | multi-agent-layer-spec.md:1997 | In: request from gateway. Out: system's raw response |
| CAP-118 | COMP | T5 Response normaliser (Rule) | multi-agent-layer-spec.md:1998 | In: raw response. Out: record in one fixed format |
| CAP-119 | COMP | T6 Content check (Tool) | multi-agent-layer-spec.md:1999 | In: record's text fields. Out: pass, or fields that failed |
| CAP-120 | COMP | T7 Snapshot writer (Store) | multi-agent-layer-spec.md:2000 | In: record, read time. Out: snapshot key |
| CFG-173 | CONFIG | Entity-ID patterns in L6 mapping an ID to a system and read tool (e.g. `^[A-Z]+-[0-9]+$` to `ticket_system` / `ticket_system.get_issue`) | multi-agent-layer-spec.md:2004 | Used by T1 |
| CAP-121 | MSG | T1 output: `system`, `tool`, `pattern` | multi-agent-layer-spec.md:2006-2012 |  |
| CAP-122 | RULE | T1: no pattern match gives `record_not_found` without any call | multi-agent-layer-spec.md:2014 | Not a failure (an answer) |
| SEC-195 | SEC | T2: tool arguments come only from copied values; text written by a model never becomes an argument | multi-agent-layer-spec.md:2016 |  |
| CAP-123 | MSG | T2 output: `tool`, `arguments{key, fields[]}` | multi-agent-layer-spec.md:2018-2033 | Ticket fields requested: title, status, description, components, assignee_role, links, updated |
| CAP-124 | CHECK | Gateway Allowed: the tool belongs to a call name in the task's `tools` | multi-agent-layer-spec.md:2040 | T3 |
| SEC-196 | CHECK | Gateway Read-only: only tools marked read-only in the gateway's registry can be called by agents | multi-agent-layer-spec.md:2041 | T3 |
| SEC-197 | CHECK | Gateway Pinned: the tool's definition matches the version pinned in the gateway's registry | multi-agent-layer-spec.md:2042 | T3; tool-poisoning defence |
| SEC-198 | CHECK | Gateway Identity: the call uses a service identity with read access only | multi-agent-layer-spec.md:2043 | T3 |
| CAP-125 | CHECK | Gateway Budget: A4 allows the call | multi-agent-layer-spec.md:2044 | T3; else `limit_reached` |
| CAP-126 | CHECK | Gateway Timeout and retries enforced per call | multi-agent-layer-spec.md:2045 | T3 |
| CAP-127 | LIMIT | Tool call timeout 20 s per call | multi-agent-layer-spec.md:2045 | Architecture overview 4.7 |
| CAP-128 | LIMIT | Tool call retries: 2, with backoff | multi-agent-layer-spec.md:2045 |  |
| CAP-129 | CHECK | Gateway Rate: calls per minute per system | multi-agent-layer-spec.md:2046 | T3 |
| CAP-130 | LIMIT | Calls per minute per system (value set per system, not given) | multi-agent-layer-spec.md:2046 |  |
| CFG-174 | CONFIG | Gateway tool registry: tools marked read-only and pinned tool definition versions | multi-agent-layer-spec.md:2041-2042 |  |
| CAP-131 | FAIL | T3 returns `tool_unavailable` or `tool_error` | multi-agent-layer-spec.md:2048 | Raised by tool gateway |
| CAP-132 | MSG | T4 MCP request/response: `request{method: tools/call, params{name, arguments}}`, `response` (system raw fields) | multi-agent-layer-spec.md:2050-2079 |  |
| CAP-133 | RULE | T5 maps the system's fields to one record format, the same for every system | multi-agent-layer-spec.md:2082 |  |
| CAP-134 | MSG | Normalised live record | multi-agent-layer-spec.md:2084-2101 | Fields: `entity_id`, `system`, `title`, `status`, `fields{description, components[], assignee_role,...}`, `links[]`, `last_changed_at` |
| CAP-135 | RULE | T5 field mapping for ticket system: `summary` to `title`, `status.name` to `status`, `components[].name` to flat `components[]`, `updated` to `last_changed_at` (UTC Z format) | multi-agent-layer-spec.md:2063-2101 | 2P Mapping established by T4 raw vs T5 output |
| SEC-199 | SEC | T6: a live record's text is untrusted; its text fields go through the same buffer checks as ingested content (Guardrails Service) | multi-agent-layer-spec.md:2104 |  |
| CAP-136 | MSG | T6 input `fields{title, description}`; output `verdict`, `findings[]` | multi-agent-layer-spec.md:2104-2111 |  |
| CAP-137 | RULE | T6: a failing field is replaced by `[withheld: failed content check]` and the finding is recorded | multi-agent-layer-spec.md:2113 |  |
| OBS-086 | OBS | Content-check findings (T6) are recorded with the step; `content_check` verdict is part of the capability output | multi-agent-layer-spec.md:2113 | 2P Also 2136 |
| CAP-138 | RULE | T7 stores the record with its read time so the result can be checked later even after the ticket changes | multi-agent-layer-spec.md:2115 |  |
| CAP-139 | OUT | Live system call capability output (T7) | multi-agent-layer-spec.md:2117-2142 | `record`, `snapshot_key`, `read_at`, `content_check`, `search_record{tool, query, results}` |
| CFG-175 | CONFIG | Snapshot key pattern `case/<case_id>/snapshots/<entity_id>-<read_at>.json` | multi-agent-layer-spec.md:2134 |  |

### Multi-agent — §4.6 Web research W1–W7

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-140 | RULE | Web research has two call names: `public_sources.search` (W1–W3) and `public_sources.fetch` (W4–W7) | multi-agent-layer-spec.md:2147 |  |
| CAP-141 | COMP | W1 Search request (Rule) | multi-agent-layer-spec.md:2151 | In: queries from the step. Out: one search request per query |
| CAP-142 | COMP | W2 Search via tool gateway (Tool) | multi-agent-layer-spec.md:2152 | In: search request. Out: raw results URL, title, snippet |
| CAP-143 | COMP | W3 Allow-list filter (Rule) | multi-agent-layer-spec.md:2153 | In: raw results + allow-list in L6. Out: allowed results, dropped counts |
| CAP-144 | COMP | W4 Fetcher (Tool) | multi-agent-layer-spec.md:2154 | In: chosen URLs. Out: raw pages with type and size limits |
| CAP-145 | COMP | W5 Content extractor (Rule) | multi-agent-layer-spec.md:2155 | In: raw page. Out: text blocks each with a locator |
| CAP-146 | COMP | W6 Page check (Tool) | multi-agent-layer-spec.md:2156 | In: text blocks. Out: pass, or blocks that failed (dropped) |
| CAP-147 | COMP | W7 Page store (Store) | multi-agent-layer-spec.md:2157 | In: checked blocks, URL, fetch time. Out: page key and source ID |
| CAP-148 | MSG | W1 input `queries[]`; output one `{query, max_results}` per query | multi-agent-layer-spec.md:2161 |  |
| CAP-149 | LIMIT | `max_results` 5 per search query | multi-agent-layer-spec.md:2161 |  |
| SEC-200 | RULE | W2 applies the same tool gateway checks as T3 (allowed, read-only, pinned, identity, budget, timeout/retries, rate) | multi-agent-layer-spec.md:2163 |  |
| CAP-150 | MSG | W2 output: `query`, `results[]{url, title, snippet}` | multi-agent-layer-spec.md:2165-2186 |  |
| CFG-176 | CONFIG | Public-source allow-list of domains in L6 (e.g. `docs.vendor.example`, `blog.vendor.example`) | multi-agent-layer-spec.md:2153 | Used by W3; also 2188 |
| CAP-151 | MSG | W3 output: `allowed[]` URLs, `dropped[]{url, reason}`, `search_record{tool, query, results, allowed}` | multi-agent-layer-spec.md:2190-2208 |  |
| CAP-152 | FAIL | Drop reason `not_allow_listed` recorded by W3 | multi-agent-layer-spec.md:2199 | Not a failure; dropped result |
| CAP-153 | LIMIT | W4 fetches HTML and PDF only | multi-agent-layer-spec.md:2211 | Content type limit |
| CAP-154 | LIMIT | W4 page size limit 2 MB per page | multi-agent-layer-spec.md:2211 |  |
| CAP-155 | RULE | W4 counts each page as one call against `public_sources.fetch` | multi-agent-layer-spec.md:2211 | Also 2269 "one fetch call per page" |
| CAP-156 | MSG | W4 output: `url`, `status`, `content_type`, `bytes`, `fetched_at` | multi-agent-layer-spec.md:2211 | Input: URLs the step chose |
| CAP-157 | RULE | W5 turns the page into text blocks, dropping navigation, scripts and hidden elements | multi-agent-layer-spec.md:2213 |  |
| CAP-158 | MSG | W5 output: `url`, `blocks[]{block_id, locator, text}` | multi-agent-layer-spec.md:2215-2235 | Locators e.g. `h1`, `section 1, paragraph 1` |
| SEC-201 | CHECK | W6: every block goes through the same checks as ingested content: injection, jailbreak, hidden content | multi-agent-layer-spec.md:2238 | Output `verdict`, `dropped_blocks[]` |
| CAP-159 | RULE | W6: a failing block is dropped and recorded; a page with no blocks left is dropped | multi-agent-layer-spec.md:2238 |  |
| OBS-087 | OBS | Dropped blocks and pages from W6 recorded; `dropped_by_page_check` count in search record | multi-agent-layer-spec.md:2238 | 2P Also 2268 |
| CAP-160 | OUT | `public_sources.fetch` capability output (W7) | multi-agent-layer-spec.md:2240-2271 | `pages[]{source_id, url, page_key, fetched_at, blocks[]{block_id, locator, text}, page_check}`, `search_record{tool, pages, dropped_by_page_check, note}` |
| CFG-177 | CONFIG | Page key pattern `case/<case_id>/pages/<source_id>.json`; source IDs `src-<n>` | multi-agent-layer-spec.md:2246-2248 |  |

### Multi-agent — §4.7 Policy registry read

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-202 | SEC | Policy registry read is read-only | multi-agent-layer-spec.md:2278 |  |
| CAP-161 | RULE | Policy registry read is used by the Policy Agent; other agents get policies already attached to the task by C6 | multi-agent-layer-spec.md:2278 |  |
| CAP-162 | MSG | `policy_registry.read` input: `call`, `policy_ids[]{policy_id, version}` | multi-agent-layer-spec.md:2282-2295 | Read by ID and version |
| CAP-163 | MSG | `policy_registry.read` output: `policies[]` full records | multi-agent-layer-spec.md:2298-2350 | Fields shown: `policy_id`, `version`, `kind`, `title`, `statement`, `check{type[, field, max]}`, `scope{case_types[], product_areas[], regions[]}`, `owner` |
| CAP-164 | FAIL | Unknown policy ID or version returns an error and the step fails with `internal_error` | multi-agent-layer-spec.md:2298 | Raised by policy registry read |
| CAP-165 | CONFIG | Policy `check.type` values shown: `text`; `numeric_limit` with `field` and `max` | multi-agent-layer-spec.md:2309-2335 | Owners e.g. `grc`, `finance` |

### Multi-agent — §4.8 Rule engine

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CAP-166 | RULE | Rule engine runs code checks with no model; every op takes an input and returns a result with `passed` and details | multi-agent-layer-spec.md:2355 |  |
| CAP-167 | COMP | Op `quote_verbatim`: in `quote`, source text; out `passed`, position | multi-agent-layer-spec.md:2359 | Every quote in every result |
| CAP-168 | COMP | Op `value_verbatim`: in value, source text; out `passed` | multi-agent-layer-spec.md:2360 | Copied values such as ticket keys |
| CAP-169 | COMP | Op `enum_valid`: in value, allowed values; out `passed` | multi-agent-layer-spec.md:2361 | Verdicts, results, statuses |
| CAP-170 | COMP | Op `schema_valid`: in object, schema ID; out `passed`, errors | multi-agent-layer-spec.md:2362 | Every model output and every result |
| CAP-171 | COMP | Op `coverage`: in required IDs, IDs present; out `passed`, missing IDs | multi-agent-layer-spec.md:2363 | Verdicts cover every evidence part |
| CAP-172 | COMP | Op `time_window`: in time reference, case date; out `from`, `to`, rule used | multi-agent-layer-spec.md:2364 | "last quarter", "in August" |
| CAP-173 | COMP | Op `policy_rules`: in policies, values; out one result per rule-type policy | multi-agent-layer-spec.md:2365 | Handles `numeric_limit`, `allowed_values`, `forbidden_values` |
| CAP-174 | COMP | Op `policy_scope`: in policies + a requirement's product area, kind and fields; out the policies that apply to that requirement | multi-agent-layer-spec.md:2366 | Used by Policy Agent |
| CAP-175 | COMP | Op `skip_if`: in condition, step outputs; out `true`/`false` | multi-agent-layer-spec.md:2367 | Used by step runner A3 |
| CAP-176 | COMP | Op `repeat_if`: in condition, step outputs; out `true`/`false` | multi-agent-layer-spec.md:2367 | Used by step runner A3 |
| CAP-177 | MSG | `time_window` call: input `{op, reference, case_date}`; output `{passed, from, to, rule}` | multi-agent-layer-spec.md:2369 | Example rule `previous_calendar_quarter` ("last quarter" on 2026-10-15 gives 2026-07-01 to 2026-09-30) |
| CAP-178 | CONFIG | `time_window` resolution rules (e.g. `previous_calendar_quarter`) | multi-agent-layer-spec.md:2369 | Location of rule set not stated |
| CAP-179 | RULE | `time_window` reference it cannot resolve gives `passed: false`, and the plan searches without a date range | multi-agent-layer-spec.md:2369 |  |
| CAP-180 | MSG | `policy_rules` call input `{op, policies[], values{}}`; output `{passed, results[]{policy_id, version, result, checked_by, reason}, not_rule_type[]}` | multi-agent-layer-spec.md:2371-2412 | `passed` true even when a result is `does_not_match_policy` (op ran); `checked_by: code` |
| CAP-181 | RULE | A text policy given to `policy_rules` is returned in `not_rule_type`, for a model step to judge | multi-agent-layer-spec.md:2414 |  |

### Multi-agent — §5.1 agent.run

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-130 | MSG | `agent.run` command (orchestrator to agent) | multi-agent-layer-spec.md:2418-2431 | Fields: `command`, `run_id`, `case_id`, `task_id`, `agent`, `attempt`, `resume_from`, `released_by`, `deadline`, `limits`, `rerun_of`, `feedback_ids`, `feedback_key`, `access_grant`, `agent_task` |
| AGT-131 | RULE | `command` is always `agent.run` | multi-agent-layer-spec.md:2422 |  |
| AGT-132 | RULE | `attempt` is 1 on the first send and higher on a retry | multi-agent-layer-spec.md:2424 |  |
| AGT-133 | RULE | `resume_from` is the checkpoint key on a retry or resume, otherwise `null` | multi-agent-layer-spec.md:2425 |  |
| AGT-134 | RULE | `released_by` names the task this one waited for, when it had `depends_on` | multi-agent-layer-spec.md:2426 |  |
| AGT-135 | RULE | `deadline` is when the orchestrator stops waiting | multi-agent-layer-spec.md:2427 |  |
| AGT-136 | LIMIT | `limits` carries `llm_calls`, `loops`, `tool_calls` per call name = the smaller of the definition's limits and what is left of the case's budget | multi-agent-layer-spec.md:2428 |  |
| AGT-137 | RULE | `rerun_of`, `feedback_ids`, `feedback_key` present only on a re-run from a revision plan | multi-agent-layer-spec.md:2429 |  |
| SEC-203 | SEC | `access_grant` is the grant for this task, issued by the identity service (2.10) | multi-agent-layer-spec.md:2430 |  |
| AGT-138 | RULE | `agent_task` is the context layer's task, carried unchanged | multi-agent-layer-spec.md:2431 |  |
| AGT-139 | RULE | `agent.run` identifies `run_id`, `case_id`, `task_id`, `agent` | multi-agent-layer-spec.md:2423 | 2P |

### Multi-agent — §5.2 agent_task

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-140 | MSG | `agent_task` (from context layer C6) | multi-agent-layer-spec.md:2433-2444 | Fields: `task_id`, `dispatch_id`, `topic_id`, `depends_on`, `need`, `agent`, `inputs`, `evidence[]`, `more_evidence`, `policies[]`, `tools`, `budget`, `reply_schema` |
| AGT-141 | RULE | `inputs` holds copied values (`entity_id`, `term`, `reference`, ...) plus `question` | multi-agent-layer-spec.md:2439 |  |
| AGT-142 | RULE | `evidence[]` items: `part_id`, `role` (`evidence` or `context`), `llm_content` exactly as ingested | multi-agent-layer-spec.md:2440 |  |
| AGT-143 | RULE | `more_evidence` gives count and IDs of member parts not included | multi-agent-layer-spec.md:2441 |  |
| AGT-144 | RULE | `policies[]` holds the policies in scope for the task, full text: `policy_id`, `version`, `kind`, `title`, `statement`, `check` | multi-agent-layer-spec.md:2442 |  |
| AGT-145 | RULE | `tools` = call names the task may use; `budget` = `max_evidence_parts` | multi-agent-layer-spec.md:2443 |  |
| AGT-146 | RULE | `agent_task` carries `reply_schema` | multi-agent-layer-spec.md:2444 |  |
| AGT-147 | RULE | `agent_task` identifies `task_id`, `dispatch_id`, `topic_id`, `depends_on`, `need`, `agent` | multi-agent-layer-spec.md:2437-2438 | 2P Agent named by the directory (context layer) |

### Multi-agent — §5.3 agent.completed

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-148 | MSG | `agent.completed` event (agent to orchestrator) | multi-agent-layer-spec.md:2446-2456 | Fields: `event`, `run_id`, `case_id`, `task_id`, `agent`, `status`, `reply_schema`, `result_key`, `usage`, `failure`, `finished_at` |
| AGT-149 | RULE | `event` is always `agent.completed` | multi-agent-layer-spec.md:2450 |  |
| AGT-150 | STATE | Task completion status `answered` | multi-agent-layer-spec.md:2452 |  |
| AGT-151 | STATE | Task completion status `not_found` | multi-agent-layer-spec.md:2452 |  |
| AGT-152 | STATE | Task completion status `needs_human`, with the question for the reviewer | multi-agent-layer-spec.md:2452 |  |
| AGT-153 | STATE | Task completion status `failed` | multi-agent-layer-spec.md:2452 |  |
| OBS-088 | OBS | `usage` in agent.completed: `llm_calls`, `loops`, `tool_calls` per call name | multi-agent-layer-spec.md:2454 |  |
| AGT-154 | RULE | `failure` present only when `failed`: reason code, detail, attempts, checkpoint | multi-agent-layer-spec.md:2455 |  |
| AGT-155 | RULE | `agent.completed` carries `reply_schema` and `result_key` (key of the result document) and `finished_at` | multi-agent-layer-spec.md:2453-2456 | 2P |

### Multi-agent — §5.4 Result document

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-156 | OUT | Result document stored at `result_key` | multi-agent-layer-spec.md:2458-2471 | Fields: `task_id`, `agent`, `definition_version`, `status`, `answer`, `verdicts[]`, `reasoning_refs`, `sources[]`, `policy_results[]`, `search_record`, `steps[]`, `checks`, `attempts`, `usage`, `finished_at` |
| AGT-157 | RULE | `answer` layout is per agent (section 6) | multi-agent-layer-spec.md:2463 |  |
| AGT-158 | RULE | `verdicts[]`: one per evidence part with role `evidence`; fields `part_id`, `verdict` (`supports`/`contradicts`/`does_not_address`/`not_related`), `reason`, `source_ids`, `reasoning_steps` | multi-agent-layer-spec.md:2464 |  |
| AGT-159 | RULE | `reasoning_refs`: for each model step, where its reasoning is stored | multi-agent-layer-spec.md:2465 |  |
| AGT-160 | RULE | `sources[]`: `source_id`, `kind` (`evidence_part`/`past_record`/`live_record`/`public_page`), `ref`, `retrieved_at`, `quote` | multi-agent-layer-spec.md:2466 |  |
| AGT-161 | RULE | `policy_results[]` for rule-type policies only: `policy_id`, `version`, `about`, `result` (`matches_policy`/`does_not_match_policy`/`not_applicable`), `reason`, `checked_by` (always `code`) | multi-agent-layer-spec.md:2467 | Text policies judged by Policy Agent (section 7) |
| OBS-089 | OBS | `search_record`: every search and tool call with its query, filters and result count | multi-agent-layer-spec.md:2468 |  |
| AGT-162 | STATE | Step status `ok` | multi-agent-layer-spec.md:2469 | In result `steps[]` |
| AGT-163 | STATE | Step status `skipped` (with reason) | multi-agent-layer-spec.md:2469 |  |
| AGT-164 | STATE | Step status `repeated` (with reason) | multi-agent-layer-spec.md:2469 |  |
| AGT-165 | STATE | Step status `failed` | multi-agent-layer-spec.md:2469 |  |
| AGT-166 | RULE | `steps[]` items: `step_id`, `status`, and the reason for a skip or repeat | multi-agent-layer-spec.md:2469 |  |
| AGT-167 | RULE | `checks` holds A7's results | multi-agent-layer-spec.md:2470 |  |
| AGT-168 | RULE | Result document identity fields: `task_id`, `agent`, `definition_version` (agent definition version), `status` | multi-agent-layer-spec.md:2462 | 2P |
| OBS-090 | OBS | Result document records `attempts`, `usage` and `finished_at` | multi-agent-layer-spec.md:2471 | 2P |

### Multi-agent — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-169 | CONFLICT | Where the `needs_human` question lives: slice says `agent.completed` `status` `needs_human` comes "with the question for the reviewer"; overview says the orchestrator reads only `status` and the question stays in the result document | multi-agent-layer-spec.md:2452 | vs architecture-overview.md:333 and architecture-overview.md:354 |
| AGT-170 | CONFLICT | Who judges text policies: slice says agents no longer judge text policies, the Policy Agent does; overview §5.4 rule says "A text policy is judged by the agent, which quotes the clause and the requirement" (ambiguous, may mean Policy Agent) | multi-agent-layer-spec.md:1304 | vs architecture-overview.md:1017 (overview §5.3 at architecture-overview.md:1007 agrees with slice) |
| CAP-182 | CONFLICT | `policy_registry.read` says it returns "the full records, as in the architecture overview, section 5.1", but its example omits `exception` and `effective_from` that the 5.1 record carries | multi-agent-layer-spec.md:2298-2350 | vs architecture-overview.md:977-985 |

### Multi-agent — §6 The agents (general)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-171 | RULE | Each agent spec gives its definition, its plan, and every step's input and output; shell components A1, A2, A6–A9 work as in §2 for every agent | multi-agent-layer-spec.md:2475 | Shell reused unchanged by Precedent, LSV, External Research, Policy Agent |

### Multi-agent — §6.1 Precedent Agent: definition

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-172 | COMP | Precedent Agent `precedent` | multi-agent-layer-spec.md:2477-2479 | Finds earlier decisions and approved requirements a statement refers to, and says whether they match; "Past Data / RAG + semantic search" in original sketch |
| CFG-178 | CONFIG | Precedent agent definition document | multi-agent-layer-spec.md:2483-2588 | Fields: `agent_id`, `name`, `version` (1.0.0), `handles`, `reply_schema`, `capabilities`, `tools`, `question_template`, `evidence_limits`, `limits`, `deadline`, `attempts`, `plan`, `reply_map` |
| AGT-173 | RULE | Precedent handles only need type `prior_decision` | multi-agent-layer-spec.md:2488-2490 |  |
| CFG-179 | CONFIG | Precedent `reply_schema` = `reqagent.agent.verdicts/1.0` | multi-agent-layer-spec.md:2491 |  |
| CFG-180 | CONFIG | Precedent capabilities: `rag_past_data`, `case_search`, `model_step`, `rule_engine` | multi-agent-layer-spec.md:2492-2497 |  |
| SEC-204 | SEC | Precedent allowed tools: `past_data.search`, `case.search` only | multi-agent-layer-spec.md:2498-2501 | Tool allow-list per agent definition (A1 refuses `tool_not_allowed`) |
| CFG-181 | CONFIG | Precedent `question_template`: "Find the earlier decision this statement refers to, and say whether it matches the evidence statements." | multi-agent-layer-spec.md:2502 |  |
| CFG-182 | LIMIT | Precedent `evidence_limits.max_parts` = 3 | multi-agent-layer-spec.md:2503-2505 |  |
| CFG-183 | LIMIT | Precedent `limits.llm_calls` = 4 | multi-agent-layer-spec.md:2507 | Matches architecture-overview.md:717 |
| CFG-184 | LIMIT | Precedent `limits.loops` = 2 | multi-agent-layer-spec.md:2508 | Matches architecture-overview.md:716 |
| CFG-185 | LIMIT | Precedent `tool_calls.past_data.search` = 4 per task | multi-agent-layer-spec.md:2510 |  |
| CFG-186 | LIMIT | Precedent `tool_calls.case.search` = 3 per task | multi-agent-layer-spec.md:2511 |  |
| CFG-187 | LIMIT | Precedent `deadline` = PT5M | multi-agent-layer-spec.md:2514 | Matches architecture-overview.md:712 |
| CFG-188 | LIMIT | Precedent `attempts` = 3 | multi-agent-layer-spec.md:2515 |  |
| CFG-189 | CONFIG | Plan step schema in agent definitions | multi-agent-layer-spec.md:2516-2580 | Fields: `step_id`, `name`, `capability`, one of `op`/`call`/`prompt`, `input_from`, optional `repeat_if`, `on_repeat`, `skip_if`, `reasoning{mode,max_tokens}` |
| CFG-190 | CONFIG | Precedent `reply_map` | multi-agent-layer-spec.md:2581-2587 | `answer.matched_records`<-S4.matches; `answer.summary_verdict`<-S4 or `no_record` when S4 skipped; `verdicts`<-S4 or `does_not_address` for every part when S4 skipped; `policy_results`<-S5.results; `search_record`<-S2,S3 |

### Multi-agent — §6.1 Precedent Agent: plan and steps

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-174 | COMP | Precedent S1 Resolve the time reference (rule engine `time_window`) | multi-agent-layer-spec.md:2517-2526 | Input `inputs.reference`, `case_facts.case_date`; output to S2's date filter (table :2595) |
| CAP-183 | COMP | Rule engine op `time_window` | multi-agent-layer-spec.md:2648 | Input `{op, reference, case_date}`; output `{passed, from, to, rule}` e.g. rule `previous_calendar_quarter` |
| AGT-175 | COMP | Precedent S2 Search past data (`rag_past_data`, call `past_data.search`) | multi-agent-layer-spec.md:2527-2540 | `query_text` = first evidence part's text; filters `account_id`, `product_area`, `decided_from`, `decided_to` (from S1) |
| AGT-176 | RULE | S2 `repeat_if` results empty; `on_repeat` drop one filter, in order: date range, then account; up to `loops` | multi-agent-layer-spec.md:2541-2542 | Plan table :2596 |
| CAP-184 | MSG | `past_data.search` request | multi-agent-layer-spec.md:2650-2665 | Fields: `call`, `query_text`, `filters{approved, account_id, product_area, decided_from, decided_to}`, `k` (5) |
| CAP-185 | RULE | `past_data.search` always filters `approved: true` (only approved records are precedents), kept on every repeat | multi-agent-layer-spec.md:2657 | Also :2669, :2671 |
| CAP-186 | LIMIT | `past_data.search` `k` = 5 | multi-agent-layer-spec.md:2663 | Example value |
| CAP-187 | MSG | `past_data.search` output | multi-agent-layer-spec.md:2667 | `results[]`, `search_record{tool, query, filters, results}` (results = count) |
| AGT-177 | RULE | When `loops` is used up with no results, the plan moves on (not a failure) | multi-agent-layer-spec.md:2671 |  |
| AGT-178 | COMP | Precedent S3 Search this case (`case_search`, call `case.search`) | multi-agent-layer-spec.md:2545-2552 | `query_text` = evidence statement; output to S4 |
| CAP-188 | MSG | `case.search` request | multi-agent-layer-spec.md:2673 | Fields: `call`, `query_text`, `filters{case_id}`, `k` (3); results as §4.4 (R7) |
| AGT-179 | RULE | A task's own evidence parts are never candidates | multi-agent-layer-spec.md:2673 | Also definition :2561 "excluding the evidence parts themselves" |
| AGT-180 | COMP | Precedent S4 Judge the matches (model step, prompt `precedent_match@1.0.0`) | multi-agent-layer-spec.md:2553-2569 | Inputs question, evidence, candidates (S2+S3 results), policies; runs through M1–M5 (:2675) |
| AGT-181 | RULE | S4 `skip_if` no candidates | multi-agent-layer-spec.md:2564 | Plan table :2598 |
| CFG-191 | CONFIG | Prompt template `precedent_match@1.0.0` | multi-agent-layer-spec.md:2557 |  |
| CFG-192 | CONFIG | S4 reasoning mode `structured` | multi-agent-layer-spec.md:2565-2566 |  |
| CFG-193 | LIMIT | S4 reasoning `max_tokens` = 600 | multi-agent-layer-spec.md:2567 |  |
| AGT-182 | MSG | `precedent_match` model step input | multi-agent-layer-spec.md:2677-2703 | `question`, `evidence[{part_id, role, text}]`, `candidates[{doc_id, source_kind, text, fields?}]`, `policies[]` |
| AGT-183 | MSG | Candidate of `source_kind` `decision` carries `fields{case_id, decided_at, decided_by_role}` | multi-agent-layer-spec.md:2773-2784 | `source_kind` values seen: `part`, `decision`; doc_id format `pd-<case>-DEC-<n>` |
| AGT-184 | MSG | `precedent_match` output | multi-agent-layer-spec.md:2707-2758 | `reasoning{steps[{n, thought, refs}], conclusion}`, `matches[{doc_id, match, quote}]`, `verdicts[{part_id, verdict, reason, source_ids, reasoning_steps}]`, `summary_verdict`, `values` |
| AGT-185 | CHECK | S4 output checked by M4 | multi-agent-layer-spec.md:2705 | Also :2800 |
| AGT-186 | RULE | Precedent `matches[].match` value e.g. `partial`, with exact quote of the record | multi-agent-layer-spec.md:2831-2837 |  |
| AGT-187 | RULE | Precedent `summary_verdict` values: `no_record`, `confirmed` | multi-agent-layer-spec.md:2756 | `confirmed` at :2852 |
| AGT-188 | RULE | Per-part verdict values: `supports`, `does_not_address` (plus `not_related`, `contradicts` elsewhere) | multi-agent-layer-spec.md:2746 | `supports` :2841; `not_related` :3398 |
| AGT-189 | RULE | Each verdict cites `source_ids` and the `reasoning_steps` it rests on | multi-agent-layer-spec.md:2743-2755 |  |
| AGT-190 | COMP | Precedent S5 Check rule-type policies (rule engine `policy_rules`) | multi-agent-layer-spec.md:2571-2579 | Inputs `working_context.policies`, `S4.output.values` |
| CAP-189 | MSG | Rule engine op `policy_rules` | multi-agent-layer-spec.md:2857 | Input `{op, policies, values}`; output `{passed, results[], not_rule_type[]}` |
| AGT-191 | RULE | Text policies are not judged by task agents; the Policy Agent judges them once per requirement (§7) | multi-agent-layer-spec.md:2859 |  |
| AGT-192 | MSG | A2 working context (Precedent example) | multi-agent-layer-spec.md:2603-2645 | `task_id`, `question`, `inputs{reference}`, `evidence[{part_id, role, llm_content[{type,text}]}]`, `more_evidence_ids`, `policies[{policy_id, version, kind, title, statement, check{type}}]`, `case_facts{account_id, product_area, region, case_date}`, `reviewer_feedback[]`, `working_context_key` |
| AGT-193 | OUT | Working context stored at `case/<case_id>/agents/<task_id>/working_context.json` | multi-agent-layer-spec.md:2644 |  |
| SEC-205 | SEC | Evidence text given to the model wrapped in `<part id kind source at speaker>`; speaker shown as participant token with "proposed" attribution, never a raw name | multi-agent-layer-spec.md:2619 | e.g. `SPEAKER_1 (proposed: pt_…, org, internal/customer, role)` |
| AGT-194 | RULE | Precedent S2 output goes to S4; S3 output goes to S4; S4 and S5 output go to the reply | multi-agent-layer-spec.md:2596-2599 | 2P plan table "Output to" column |
| CAP-190 | COMP | Capability `rag_past_data` (RAG + semantic search over past data) | multi-agent-layer-spec.md:2479 | 2P "Past Data" in sketch |
| AGT-195 | RULE | Precedent S4 candidates passed with their exact text | multi-agent-layer-spec.md:2761 | 2P |

### Multi-agent — §6.1 Precedent Agent: result document

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-196 | CHECK | A6 result document is checked by A7 before it is sent | multi-agent-layer-spec.md:2861 |  |
| AGT-197 | OUT | A6 result document | multi-agent-layer-spec.md:2863-2964 | `task_id`, `agent`, `definition_version`, `status`, `answer`, `verdicts`, `sources`, `policy_results`, `search_record`, `steps`, `checks{passed, failed}`, `attempts`, `usage`, `finished_at`, `reasoning_refs` |
| AGT-198 | OUT | Precedent `answer`: `matched_records[]`, `summary_verdict` | multi-agent-layer-spec.md:2869-2872 |  |
| AGT-199 | STATE | Precedent task ends `not_found` when no earlier record is found | multi-agent-layer-spec.md:2868 |  |
| AGT-200 | OUT | `search_record.searches[]` lists every search incl. repeats | multi-agent-layer-spec.md:2888-2923 | Entry fields `tool`, `query?`, `filters`, `results` (count), `repeat?`, `note?`; plus top-level `note`. Note: example search_record omits `product_area` filter that the S2 input carried (:2656-2660 vs :2892-2911) |
| AGT-201 | OUT | `steps[]` per-step record | multi-agent-layer-spec.md:2924-2946 | `step_id`, `status`, `repeats?` (and `reason` when skipped, :3505-3507) |
| AGT-202 | STATE | Step status values `ok`, `repeated`, `skipped` | multi-agent-layer-spec.md:2927-2932 | `skipped` :3506 |
| AGT-203 | OUT | `usage{llm_calls, loops, tool_calls{<tool>: n}}` reported per task | multi-agent-layer-spec.md:2952-2959 |  |
| AGT-204 | OUT | `reasoning_refs` map step -> stored reasoning at `case/<case_id>/agents/<task_id>/reasoning/<step>.json` | multi-agent-layer-spec.md:2961-2963 |  |
| AGT-205 | MSG | A8 sends `agent.completed` with `status` and `usage` | multi-agent-layer-spec.md:2967 |  |
| AGT-206 | OUT | Result document field `definition_version` records the agent definition version used | multi-agent-layer-spec.md:2867 | 2P |
| AGT-207 | OUT | Result `checks{passed, failed[]}` and `attempts` recorded in A6 | multi-agent-layer-spec.md:2947-2951 | 2P |

### Multi-agent — §6.2 Live System Verifier

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-208 | COMP | Live System Verifier `live_system_verifier` | multi-agent-layer-spec.md:2969-2971 | Reads current state of a record in a live system, checks each evidence statement against it; definition in §3, working context in §2.2 |
| AGT-209 | COMP | LSV S1 Read the record (live system call `live_system.read`) | multi-agent-layer-spec.md:2977 | Input `inputs.entity_id`; via T1–T7 (§4.5); output record, snapshot key, `content_check: "pass"` (:2983) |
| AGT-210 | COMP | LSV S2 Check each statement (model step `live_statement_check`) | multi-agent-layer-spec.md:2978 | Inputs question, record, evidence, policies; via M1–M5 (§4.3); output verdicts with quotes from the record (:2984) |
| AGT-211 | RULE | LSV S2 skipped when the record doesn't exist | multi-agent-layer-spec.md:2978 |  |
| CFG-194 | CONFIG | Prompt template `live_statement_check` | multi-agent-layer-spec.md:2978 |  |
| AGT-212 | COMP | LSV S3 Check rule-type policies (rule engine `policy_rules`) | multi-agent-layer-spec.md:2979 | Input/output as CAP-007 (:2985) |
| AGT-213 | RULE | LSV has no S4: text policies are judged by the Policy Agent on the requirements | multi-agent-layer-spec.md:2987 |  |
| AGT-214 | OUT | LSV `answer` | multi-agent-layer-spec.md:2997-3008 | `entity_id`, `system`, `snapshot_key`, `read_at`, `record_summary{status, title, description}`, `summary_verdict` |
| AGT-215 | OUT | Live record snapshot key `case/<case_id>/snapshots/<entity_id>-<timestamp>.json` | multi-agent-layer-spec.md:3000 |  |
| AGT-216 | OUT | `sources[]` entries | multi-agent-layer-spec.md:3044-3059 | `source_id`, `kind` (`live_record`), `ref` (`<system>:<entity>#<field>`), `retrieved_at`, `quote` |
| AGT-217 | RULE | LSV `summary_verdict` = `consistent` when no statement is contradicted | multi-agent-layer-spec.md:3103 |  |
| AGT-218 | RULE | A record that doesn't exist is not a failure: S2 skipped, `summary_verdict` = `record_not_found`, status `answered` | multi-agent-layer-spec.md:3103 |  |
| AGT-219 | STATE | LSV task status `answered` | multi-agent-layer-spec.md:2996 |  |
| AGT-220 | RULE | Real gaps found in the record snapshot are marked by the Policy Agent, not by the LSV | multi-agent-layer-spec.md:3103 | e.g. pasted prompts vs POL-SEC-017 |
| AGT-221 | MSG | LSV A8 sends `agent.completed` as in §2.8 | multi-agent-layer-spec.md:3105 |  |
| AGT-222 | RULE | LSV S1 output to S2; S2 and S3 output to the reply | multi-agent-layer-spec.md:2977-2979 | 2P plan table |
| AGT-223 | RULE | LSV S1 output includes `content_check: "pass"` (T-chain content check) | multi-agent-layer-spec.md:2983 | 2P |
| AGT-224 | OUT | LSV `search_record` entry `{tool: live_system.read, query, results}` | multi-agent-layer-spec.md:3061-3069 | 2P |

### Multi-agent — §6.3 External Research Agent: definition

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-225 | COMP | External Research Agent `external_research` | multi-agent-layer-spec.md:3107-3109 | Finds meaning of an unknown term or checks a claim about something outside the company; "Research -> Draft" in sketch |
| SEC-206 | SEC | External research uses allow-listed public sources only | multi-agent-layer-spec.md:3109 |  |
| AGT-226 | RULE | No HITL inside the agent: the sketch's HITL after the draft is now the review after consolidation | multi-agent-layer-spec.md:3109 |  |
| CFG-195 | CONFIG | External Research agent definition document | multi-agent-layer-spec.md:3113-3242 | Same fields as CFG-001; version 1.0.0 |
| AGT-227 | RULE | External Research handles need types `unknown_term`, `external_fact` | multi-agent-layer-spec.md:3118-3121 |  |
| CFG-196 | CONFIG | External Research `reply_schema` = `reqagent.agent.term_meaning/1.0` | multi-agent-layer-spec.md:3122 |  |
| CFG-197 | CONFIG | External Research capabilities: `case_search`, `web_research`, `model_step`, `rule_engine` | multi-agent-layer-spec.md:3123-3128 |  |
| SEC-207 | SEC | External Research allowed tools: `case.search`, `public_sources.search`, `public_sources.fetch` | multi-agent-layer-spec.md:3129-3133 |  |
| CFG-198 | CONFIG | External Research `question_template`: "What does '{term}' mean in this case? Answer only from sources you cite." | multi-agent-layer-spec.md:3134 |  |
| CFG-199 | LIMIT | External Research `evidence_limits.max_parts` = 2 | multi-agent-layer-spec.md:3135-3137 |  |
| CFG-200 | LIMIT | External Research `limits.llm_calls` = 8 | multi-agent-layer-spec.md:3139 |  |
| CFG-201 | LIMIT | External Research `limits.loops` = 1 | multi-agent-layer-spec.md:3140 |  |
| CFG-202 | LIMIT | External Research `tool_calls.case.search` = 2 | multi-agent-layer-spec.md:3142 |  |
| CFG-203 | LIMIT | External Research `tool_calls.public_sources.search` = 3 | multi-agent-layer-spec.md:3143 |  |
| CFG-204 | LIMIT | External Research `tool_calls.public_sources.fetch` = 8 | multi-agent-layer-spec.md:3144 |  |
| CFG-205 | LIMIT | External Research `deadline` = PT15M | multi-agent-layer-spec.md:3147 |  |
| CFG-206 | LIMIT | External Research `attempts` = 3 | multi-agent-layer-spec.md:3148 |  |
| CFG-207 | CONFIG | External Research `reply_map` | multi-agent-layer-spec.md:3233-3241 | `answer.term`, `answer.meaning`, `answer.meaning_in_this_case`, `verdicts`<-S5, `sources`<-S4 pages + S1 results quoted, `policy_results`<-S7, `search_record`<-S1,S3,S4 |

### Multi-agent — §6.3 External Research Agent: plan and steps

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-228 | COMP | ER S1 Look in the case (`case.search`) | multi-agent-layer-spec.md:3150-3158 | `query_text` = `inputs.term`; output to S2, S5 |
| AGT-229 | MSG | ER S1 `case.search` request and output | multi-agent-layer-spec.md:3293-3322 | Request `{call, query_text, filters{case_id}, k:3}`; output `results[{doc_id, source_kind, text, ref, relevance}]`, `search_record{tool, query, filters, results}` |
| AGT-230 | COMP | ER S2 Plan searches (model step `research_query_plan@1.0.0`) | multi-agent-layer-spec.md:3159-3173 | Inputs term, evidence, case_hits |
| AGT-231 | RULE | ER S2 `skip_if` S1 found a part that defines the term | multi-agent-layer-spec.md:3169 | Plan table :3250 |
| CFG-208 | CONFIG | Prompt template `research_query_plan@1.0.0` | multi-agent-layer-spec.md:3163 |  |
| CFG-209 | CONFIG | ER S2 reasoning mode `off` | multi-agent-layer-spec.md:3170-3172 |  |
| AGT-232 | MSG | ER S2 output `{queries[]}` | multi-agent-layer-spec.md:3328-3334 |  |
| AGT-233 | CHECK | ER S2 M4 check: at most 3 queries | multi-agent-layer-spec.md:3326 |  |
| AGT-234 | CHECK | ER S2 M4 check: every query contains the term or a word from it | multi-agent-layer-spec.md:3326 |  |
| AGT-235 | COMP | ER S3 Search public sources (`web_research`, `public_sources.search`) | multi-agent-layer-spec.md:3174-3182 | Input S2 queries; W1–W3 (§4.6) (:3337) |
| AGT-236 | MSG | ER S3 output | multi-agent-layer-spec.md:3339-3365 | `allowed[]` URLs, `dropped[{url, reason}]`, `search_record[{tool, query, results, allowed}]` |
| AGT-237 | FAIL | Drop reason `not_allow_listed` for a search result outside the allow-list | multi-agent-layer-spec.md:3348 | Raised in S3 (W1–W3); URL dropped, not a task failure |
| AGT-238 | COMP | ER S4 Fetch pages (`web_research`, `public_sources.fetch`) | multi-agent-layer-spec.md:3183-3193 | W4–W7 (§4.6) (:3368) |
| AGT-239 | LIMIT | ER S4 fetches top 3 allowed URLs from S3 | multi-agent-layer-spec.md:3189 |  |
| AGT-240 | RULE | ER S4 `repeat_if` no page passed the page check; `on_repeat` go back to S2 with the failed queries listed; once | multi-agent-layer-spec.md:3191-3192 | Plan table :3252 "once" |
| AGT-241 | RULE | Fetched pages are stored even when uncited; citations are per block, `src-<n>-b<k>` | multi-agent-layer-spec.md:3368 |  |
| AGT-242 | COMP | ER S5 Draft the meaning (model step `research_draft@1.0.0`) | multi-agent-layer-spec.md:3194-3210 | Inputs term, evidence, pages, case_hits, policies; output to S6 and reply |
| CFG-210 | CONFIG | Prompt template `research_draft@1.0.0` | multi-agent-layer-spec.md:3198 |  |
| CFG-211 | CONFIG | ER S5 reasoning mode `internal` | multi-agent-layer-spec.md:3206-3207 |  |
| CFG-212 | LIMIT | ER S5 reasoning `max_tokens` = 600 | multi-agent-layer-spec.md:3208 |  |
| AGT-243 | MSG | ER S5 output | multi-agent-layer-spec.md:3372-3406 | `meaning`, `meaning_in_this_case`, `sentences[{text, source_id, block_id?, quote}]`, `verdicts[{part_id, verdict, reason, source_ids}]`, `values` |
| AGT-244 | CHECK | ER S5 output checked by M4 | multi-agent-layer-spec.md:3370 |  |
| AGT-245 | RULE | Every drafted sentence carries a source and a verbatim quote (answer only from cited sources) | multi-agent-layer-spec.md:3376-3394 | Source can be a page block or a case part |
| AGT-246 | COMP | ER S6 Check citations (rule engine `quote_verbatim`) | multi-agent-layer-spec.md:3211-3220 | claims = S5 sentences; sources = S4 pages + S1 results |
| CAP-191 | MSG | Rule engine op `quote_verbatim` | multi-agent-layer-spec.md:3409 | Input `{op, claims, sources}`; output `{passed, checked, failed[]}` |
| AGT-247 | CHECK | ER S6: every sentence's quote is found verbatim in its cited source | multi-agent-layer-spec.md:3409 |  |
| AGT-248 | RULE | A sentence whose quote isn't found is sent back once through M5; a second failure ends the task | multi-agent-layer-spec.md:3409 |  |
| AGT-249 | FAIL | `invalid_reply` on second citation failure in ER S6 | multi-agent-layer-spec.md:3409 | Ends task |
| AGT-250 | COMP | ER S7 Check rule-type policies (`policy_rules`) | multi-agent-layer-spec.md:3221-3231 | Inputs policies, S5 values |
| AGT-251 | RULE | ER S7 `skip_if` no policies attached | multi-agent-layer-spec.md:3230 | Recorded as step `skipped` with reason (:3505-3507) |
| AGT-252 | MSG | ER A2 working context `inputs{term}`, `policies` may be empty | multi-agent-layer-spec.md:3261-3290 | Same fields as AGT-022 |
| AGT-253 | RULE | ER S1 output goes to S2 and S5; S5 output goes to S6 and the reply; S6, S7 to the reply | multi-agent-layer-spec.md:3249-3255 | 2P plan table "Output to" column |
| CAP-192 | COMP | Capability `web_research` with W1–W3 (search) and W4–W7 (fetch, page check) | multi-agent-layer-spec.md:3337 | 2P also :3368 |
| AGT-254 | RULE | ER verdict `not_related` when the part asks a question the research only explains a term for | multi-agent-layer-spec.md:3396-3403 | 2P |

### Multi-agent — §6.3 External Research Agent: result document

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-255 | OUT | ER `answer`: `term`, `meaning`, `meaning_in_this_case` | multi-agent-layer-spec.md:3421-3425 |  |
| AGT-256 | OUT | ER `sources[]` entries `kind: public_page`, `ref` = `<url>#<block>`, `retrieved_at`, `quote` | multi-agent-layer-spec.md:3436-3451 | `source_id` per block e.g. `src-1-b2` |
| AGT-257 | OUT | ER `search_record.searches[]` includes fetch entry `{tool, pages, dropped_by_page_check}` and search entries with `allowed` counts | multi-agent-layer-spec.md:3453-3477 |  |
| AGT-258 | STATE | ER task status `answered` | multi-agent-layer-spec.md:3420 |  |
| AGT-259 | STATE | ER status `not_found` (with search record) when no allow-listed source explains the term after the one repeat | multi-agent-layer-spec.md:3529 |  |

### Multi-agent — §7 Policy Agent (consolidation layer)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-260 | COMP | Policy Agent `policy`, box K6 in consolidation Critics + Guardrails stage | multi-agent-layer-spec.md:3531-3533 | Runs after the draft exists |
| AGT-261 | RULE | Policy Agent checks every requirement in the draft BRD and ERD against the policies in scope and marks each one that does not match | multi-agent-layer-spec.md:3533 |  |
| AGT-262 | RULE | A policy mismatch is a mark, never a Guardrails stop | multi-agent-layer-spec.md:3533 | Per architecture-overview.md §5.5 |
| AGT-263 | RULE | Policy Agent uses the same shell (§2) but is started by the consolidation layer, not the orchestrator; its input is not an `agent.run` | multi-agent-layer-spec.md:3533 |  |
| CFG-213 | CONFIG | Policy Agent definition document | multi-agent-layer-spec.md:3537-3626 | `agent_id`, `name`, `version` 1.0.0, `handles`, `reply_schema`, `capabilities`, `tools`, `limits`, `deadline`, `attempts`, `plan` |
| AGT-264 | RULE | Policy Agent handles `policy_check_of_draft` | multi-agent-layer-spec.md:3542-3544 |  |
| CFG-214 | CONFIG | Policy Agent `reply_schema` = `reqagent.agent.policy_results/1.0` | multi-agent-layer-spec.md:3545 |  |
| CFG-215 | CONFIG | Policy Agent capabilities: `policy_registry_read`, `rule_engine`, `model_step` | multi-agent-layer-spec.md:3546-3550 |  |
| SEC-208 | SEC | Policy Agent allowed tool: `policy_registry.read` only | multi-agent-layer-spec.md:3551-3553 |  |
| CFG-216 | LIMIT | Policy Agent `llm_calls` = 1 per requirement (with all its text policies) | multi-agent-layer-spec.md:3555 |  |
| CFG-217 | LIMIT | Policy Agent `loops` = 1 | multi-agent-layer-spec.md:3556 |  |
| CFG-218 | LIMIT | Policy Agent `policy_registry.read` = 1 per policy | multi-agent-layer-spec.md:3558 |  |
| CFG-219 | LIMIT | Policy Agent `deadline` = PT10M | multi-agent-layer-spec.md:3561 | Held by consolidation layer (consolidation-layer-spec.md:878) |
| CFG-220 | LIMIT | Policy Agent `attempts` = 3 | multi-agent-layer-spec.md:3562 |  |
| AGT-265 | MSG | Policy Agent input from consolidation layer | multi-agent-layer-spec.md:3629-3679 | `case_id`, `round`, `draft_key`; `requirements[{req_id, text, product_area, fields, evidence_part_ids}]`; `policy_index[{policy_id, version, (kind, title)}]` from C2 |
| AGT-266 | RULE | Requirements carry structured `fields` (e.g. `enforcement_mode`, `discount_percent`, `channel`) used by rule checks | multi-agent-layer-spec.md:3634 |  |
| AGT-267 | COMP | Policy S1 Read the policies (`policy_registry.read`, ids from `input.policy_index`) | multi-agent-layer-spec.md:3564-3572 | Output: full text with scope (:3681, §4.7) |
| AGT-268 | COMP | Policy S2 Pick the policies for each requirement (rule engine `policy_scope`) | multi-agent-layer-spec.md:3574-3582 |  |
| AGT-269 | RULE | A policy applies when its scope matches the requirement's product area, and, for a rule-type policy, when the requirement has the field the rule checks | multi-agent-layer-spec.md:3683 |  |
| AGT-270 | MSG | `policy_scope` output | multi-agent-layer-spec.md:3685-3711 | `pairs[{req_id, policy_id, check_type}]`, `not_applicable[{req_id, policy_id, reason}]` |
| AGT-271 | COMP | Policy S3 Check rule-type policies (`policy_rules` on pairs where `check.type` is not text) | multi-agent-layer-spec.md:3584-3591 | Output `{passed, results[]}` |
| AGT-272 | RULE | A rule-type result is by code (`checked_by: code`) and never goes to S4 | multi-agent-layer-spec.md:3714 | e.g. `discount_percent` 30 -> `does_not_match_policy` |
| AGT-273 | COMP | Policy S4 Judge text policies (model step `policy_judge@1.0.0`) | multi-agent-layer-spec.md:3593-3605 | Pairs where `check.type` is text |
| AGT-274 | RULE | S4 runs once per requirement, with all its text policies | multi-agent-layer-spec.md:3600 |  |
| CFG-221 | CONFIG | Prompt template `policy_judge@1.0.0` | multi-agent-layer-spec.md:3596 |  |
| CFG-222 | CONFIG | Policy S4 reasoning mode `structured` | multi-agent-layer-spec.md:3601-3602 |  |
| CFG-223 | LIMIT | Policy S4 reasoning `max_tokens` = 400 per requirement | multi-agent-layer-spec.md:3603 |  |
| AGT-275 | MSG | `policy_judge` input | multi-agent-layer-spec.md:3718-3741 | `requirement{req_id, text, fields}`, `policies[{policy_id, version, kind, title, statement, check{type}}]` |
| AGT-276 | MSG | `policy_judge` output | multi-agent-layer-spec.md:3745-3791 | `reasoning{steps[{n, thought, refs}], conclusion}`, `results[{req_id, policy_id, version, result, requirement_quote, policy_quote, reason, checked_by, reasoning_steps}]` |
| AGT-277 | CHECK | Policy S4 output checked by M4 | multi-agent-layer-spec.md:3743 |  |
| AGT-278 | RULE | Policy result values: `matches_policy`, `does_not_match_policy`, `not_applicable`; `checked_by` `agent` or `code` | multi-agent-layer-spec.md:3779 | Also :3830, :3879 |
| AGT-279 | COMP | Policy S5 Check the results (rule engine `quote_verbatim`) | multi-agent-layer-spec.md:3606-3615 | Inputs S3+S4 results, requirements, policies; output `{passed, failed[]}` |
| AGT-280 | CHECK | Every `requirement_quote` occurs in the requirement | multi-agent-layer-spec.md:3845 |  |
| AGT-281 | CHECK | Every `policy_quote` occurs in the policy | multi-agent-layer-spec.md:3845 |  |
| AGT-282 | CHECK | Every `does_not_match_policy` has a reason | multi-agent-layer-spec.md:3845 |  |
| AGT-283 | CHECK | No S3 (code) result was changed | multi-agent-layer-spec.md:3845 |  |
| AGT-284 | COMP | Policy S6 Build the marks (rule engine `collect` over `does_not_match_policy` results) | multi-agent-layer-spec.md:3617-3624 |  |
| AGT-285 | OUT | Policy Agent output to consolidation layer | multi-agent-layer-spec.md:3847-3907 | `case_id`, `round`, `draft_key`, `results[{req_id, policy_id, version, result, checked_by, requirement_quote?, policy_quote?, reason}]`, `policy_flags[{req_id, policy_id, mark, reason}]`, `usage{llm_calls, loops, tool_calls}` |
| AGT-286 | RULE | Every policy result records the `policy_id` and `version` used | multi-agent-layer-spec.md:3857-3858 |  |
| AGT-287 | UI | `policy_flags` go into the review request, shown as "Does not match policy" | multi-agent-layer-spec.md:3910 | Mark text `mark: "Does not match policy"` (:3896) |
| CAP-193 | COMP | Rule engine op `policy_scope` | multi-agent-layer-spec.md:3577 | 2P inputs policies, requirements; output pairs and not_applicable |
| CAP-194 | COMP | Rule engine op `collect` | multi-agent-layer-spec.md:3620 | 2P collects `does_not_match_policy` results into `policy_flags` |
| CAP-195 | COMP | Capability `policy_registry_read` (tool `policy_registry.read`) | multi-agent-layer-spec.md:3547 | 2P reads full policy text with scope (§4.7) |
| AGT-288 | OUT | `not_applicable` results are recorded in output with `checked_by: code` and a reason | multi-agent-layer-spec.md:3876-3890 | 2P |
| AGT-289 | OUT | Policy Agent `usage` returned to consolidation layer | multi-agent-layer-spec.md:3900-3906 | 2P consolidation adds it to layer usage (consolidation-layer-spec.md:878) |
| AGT-290 | OUT | Draft key path `case/<case_id>/outputs/brd_v<round>.json` passed to Policy Agent | multi-agent-layer-spec.md:3641 | 2P |
| AGT-291 | RULE | Policy Agent `policy_index` gives ID, version, kind and title of each policy (from C2) | multi-agent-layer-spec.md:3635 | 2P input table row |

### Multi-agent — §8 Failures

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-292 | RULE | Every agent uses the reason codes of architecture overview §4.5 | multi-agent-layer-spec.md:3914 |  |
| AGT-293 | FAIL | `internal_error` at A1 Task intake: task refused before any work | multi-agent-layer-spec.md:3918 | With a `detail` from AGT-111..117 |
| AGT-294 | FAIL | A1 detail `wrong_agent` | multi-agent-layer-spec.md:3918 |  |
| AGT-295 | FAIL | A1 detail `need_not_handled` | multi-agent-layer-spec.md:3918 |  |
| AGT-296 | FAIL | A1 detail `tool_not_allowed` | multi-agent-layer-spec.md:3918 |  |
| AGT-297 | FAIL | A1 detail `schema_mismatch` | multi-agent-layer-spec.md:3918 |  |
| AGT-298 | FAIL | A1 detail `no_time_or_limits` | multi-agent-layer-spec.md:3918 |  |
| SEC-209 | FAIL | A1 detail `invalid_grant` | multi-agent-layer-spec.md:3918 | Access grant check at intake |
| AGT-299 | FAIL | A1 detail `agent_paused` | multi-agent-layer-spec.md:3918 |  |
| AGT-300 | FAIL | `limit_reached` at A4 Budget meter: step stops, task fails with its checkpoint | multi-agent-layer-spec.md:3919 |  |
| CAP-196 | FAIL | `tool_unavailable` at M2 Model gateway call: retried by gateway, then step fails | multi-agent-layer-spec.md:3920 |  |
| CAP-197 | FAIL | `invalid_reply` at M3/M4/M5 and A7, after one repair | multi-agent-layer-spec.md:3921 |  |
| CAP-198 | FAIL | `tool_unavailable` at R2/R3/R6, T3/T4, W2/W4 after the gateway's retries | multi-agent-layer-spec.md:3922 |  |
| CAP-199 | FAIL | `tool_error` at R2/R3/R6, T3/T4, W2/W4 after the gateway's retries | multi-agent-layer-spec.md:3922 |  |
| CAP-200 | FAIL | `guardrail_blocked` at T6, W6 only when every field or every page fails the check | multi-agent-layer-spec.md:3923 |  |
| CAP-201 | RULE | At T6/W6, if not all fail, the failing field or page is withheld and recorded (no failure) | multi-agent-layer-spec.md:3923 |  |
| AGT-301 | FAIL | `deadline_missed` raised by Orchestrator: the attempt counts as failed | multi-agent-layer-spec.md:3924 |  |
| AGT-302 | RULE | Checkpoints saved after every step (A5); a retry starts from the step after the last one that finished | multi-agent-layer-spec.md:3926 |  |

### Multi-agent — §9 Observability

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OBS-091 | OBS | One span per task inside the case trace | multi-agent-layer-spec.md:3930 |  |
| OBS-092 | OBS | Child spans: one per shell component, per step, per capability call | multi-agent-layer-spec.md:3930 |  |
| OBS-093 | OBS | Inside a capability call, one span per component (e.g. R2, R3, R6) | multi-agent-layer-spec.md:3930 |  |
| OBS-094 | OBS | Task level: status, attempts, duration, `usage` against `limits` | multi-agent-layer-spec.md:3934 |  |
| OBS-095 | OBS | Step level: status (`ok`, `skipped`, `repeated`, `failed`), duration, reason for a skip or repeat | multi-agent-layer-spec.md:3935 |  |
| OBS-096 | OBS | Capability call: call name, duration, result count, dropped counts (quarantined, not allow-listed, failed page check) | multi-agent-layer-spec.md:3936 |  |
| OBS-097 | OBS | Model step: prompt version, tokens in and out, repairs, validation failures | multi-agent-layer-spec.md:3937 |  |
| OBS-098 | OBS | Reply check: checks failed, by check | multi-agent-layer-spec.md:3938 |  |
| OBS-099 | RULE | Telemetry holds IDs, counts, statuses and reason codes, never content | multi-agent-layer-spec.md:3940 |  |

### Multi-agent — §10 Open decisions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OPN-022 | OPEN | Limit and deadline values proposed here and in architecture overview §4.7 | multi-agent-layer-spec.md:3944 |  |
| OPN-023 | OPEN | Fixed plans (model never chooses next step or tool) vs agent choosing tools within limits; confirm fixed | multi-agent-layer-spec.md:3945 |  |
| OPN-024 | OPEN | Allow-list of public sources: who owns it | multi-agent-layer-spec.md:3946 |  |
| OPN-025 | OPEN | Re-ranker cost counted as part of the search call, not a model call; confirm | multi-agent-layer-spec.md:3947 |  |
| OPN-026 | OPEN | Owners of the stopping Guardrails classes (architecture overview §5.5) | multi-agent-layer-spec.md:3948 |  |
| AGT-303 | RULE | A model never chooses the next step or the tool: agents run fixed plans (proposed) | multi-agent-layer-spec.md:3945 | Pending OPN-002 |

### Multi-agent — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| AGT-304 | CONFLICT | Step span statuses `skipped`/`repeated` vs "every span ends with one of `ok`, `not_found`, `failed`, `cancelled`" | multi-agent-layer-spec.md:3935 | vs architecture-overview.md:1077 |
| AGT-305 | CONFLICT | `guardrail_blocked` raised at T6/W6 input checks of live fields/fetched pages vs meaning "the reply was stopped by an output check" | multi-agent-layer-spec.md:3923 | vs architecture-overview.md:670 |
| AGT-306 | CONFLICT | `invalid_reply` raised for a citation (quote) failure and M3/M4/M5 repair failures vs meaning "reply did not match the task's `reply_schema`" | multi-agent-layer-spec.md:3409 | vs architecture-overview.md:669; also :3921 |
| AGT-307 | CONFLICT | §8 says `deadline_missed` is raised by the Orchestrator for every agent, but the Policy Agent's deadline is held by the consolidation layer | multi-agent-layer-spec.md:3924 | vs architecture-overview.md:713 and consolidation-layer-spec.md:878 |
| AGT-308 | CONFLICT | Precedent working context carries POL-SEC-017 in `policies`, but the T9 `agent_task` C6 built carries no `policies` | multi-agent-layer-spec.md:2625-2636 | vs context-layer-spec.md:1000-1018 |
| AGT-309 | CONFLICT | `policy_flags` entries carry `req_id`, `policy_id`, `mark`, `reason` vs the `review.request` example with `req_id`, `policy_id` only | multi-agent-layer-spec.md:3892-3899 | 2P vs architecture-overview.md:453; may be abbreviation only |

## Consolidation


### Consolidation — §1 The layer as a whole

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-001 | COMP | Consolidation layer: turns topics and agent results into BRD and ERD with a checked rationale per requirement | consolidation-layer-spec.md:5 | Runs the Critics + Guardrails + PII stage (critics, Policy Agent, Guardrails check) and writes the review pack |
| CON-002 | RULE | Layer runs once per round, and once more to finalise a closed case | consolidation-layer-spec.md:5 |  |
| OBS-100 | OBS | Layer usage (own model calls plus Policy Agent usage, Guardrails calls) reported in `consolidation.completed` | consolidation-layer-spec.md:25,878 | 2P |
| CON-003 | MSG | Input `consolidation.run` from orchestrator | consolidation-layer-spec.md:24 | Once per round, when every task is closed |
| CON-004 | MSG | Input `consolidation.resume` | consolidation-layer-spec.md:24 | After a Guardrails hold |
| CON-005 | MSG | Input `consolidation.finalize` | consolidation-layer-spec.md:24 | When the reviewer closes the case |
| CON-006 | MSG | Output `consolidation.completed` | consolidation-layer-spec.md:25 | Carries BRD and ERD (canonical JSON + Markdown + PDF renditions), provenance index, review pack, usage |
| CON-007 | MSG | Output `consolidation.held` | consolidation-layer-spec.md:25 | Sent when a stopping Guardrails class was found |
| CON-008 | MSG | Output `consolidation.failed` | consolidation-layer-spec.md:25 |  |
| CON-009 | OUT | BRD as canonical JSON with Markdown and PDF renditions that explain every requirement | consolidation-layer-spec.md:25 |  |
| CON-010 | OUT | ERD as canonical JSON with Markdown and PDF renditions that explain every requirement | consolidation-layer-spec.md:25 |  |
| CON-011 | OUT | Provenance index | consolidation-layer-spec.md:25 | Written to case store |
| CON-012 | OUT | Review pack (what the reviewer reads) | consolidation-layer-spec.md:5,25 | Written to case store |
| CON-013 | RULE | Layer writes outputs, provenance index and review pack only in the case store | consolidation-layer-spec.md:26 |  |
| CON-014 | RULE | Layer never writes past data, the policy registry, L6 or the document repository | consolidation-layer-spec.md:26 |  |
| CON-015 | RULE | The Publisher (not consolidation) publishes each version after `consolidation.completed` | consolidation-layer-spec.md:26 | Refs architecture overview §4.11 |
| CON-016 | RULE | Every requirement rests on a checked rationale; nothing in BRD or ERD stated without a supporting step | consolidation-layer-spec.md:27 | Refs architecture overview §3.1 |
| CON-017 | RULE | What isn't known is written as an open item, never filled in | consolidation-layer-spec.md:27 |  |
| CON-018 | RULE | A requirement is drafted only from topic member quotes, agent results, policies and reviewer decisions; every fact comes through a rationale step with a source | consolidation-layer-spec.md:33 | Why: BRD/ERD can't contain anything the case doesn't support |
| CON-019 | RULE | Values nobody stated stay empty and become open items | consolidation-layer-spec.md:34 |  |
| CON-020 | RULE | ERD `estimate` is never filled by a model | consolidation-layer-spec.md:34 | Made-up estimate or priority would look like a commitment |
| CON-021 | RULE | Requirements resting on a failed task are marked `unverified`, with the reason | consolidation-layer-spec.md:35 | Gaps visible, not hidden |
| CON-022 | RULE | A policy mismatch is marked "Does not match policy", not blocked | consolidation-layer-spec.md:36 | Agreed decision |
| CON-023 | RULE | Only stopping Guardrails classes (personal data, insider information, others in arch §5.5) stop the draft; everything else goes to the reviewer | consolidation-layer-spec.md:37 |  |
| SEC-210 | SEC | All text that will be shown in a channel is escaped by code | consolidation-layer-spec.md:38 | Model-written text can't inject links or mentions into Slack or email |
| UI-051 | UI | Reviewer sees unverified requirements with their reason, and non-stopping Guardrails findings | consolidation-layer-spec.md:35,37 | 2P |
| CON-024 | RULE | In a revision round only requirements touched by feedback or by re-run results are re-drafted and re-checked | consolidation-layer-spec.md:39 | Each round costs only what changed |

### Consolidation — §2 Boxes and flow

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-025 | COMP | K1 Intake (rule) | consolidation-layer-spec.md:49 | In: `consolidation.run` / `resume` / `finalize`. Out: consolidation context (topics, items, open questions, task results, policies, previous outputs, feedback) |
| CON-026 | COMP | K2 Requirement drafter (model step, `structured`, one call per topic) | consolidation-layer-spec.md:50 | In: one topic with members, results, policies, decisions. Out: draft requirements with rationale |
| CON-027 | COMP | K3 Rationale and value checks (rule) | consolidation-layer-spec.md:51 | In: draft requirements and their sources. Out: checked requirements; rebuilt once, then marked unverified |
| CON-028 | COMP | K4 Feedback accounting (rule, rounds 2+) | consolidation-layer-spec.md:52 | In: checked requirements, feedback points. Out: `feedback_resolution` |
| CON-029 | OUT | `feedback_resolution`: every feedback point addressed or not, with how or why | consolidation-layer-spec.md:52 | Produced by K4 |
| CON-030 | COMP | K5 Critics (rule checks then a `structured` model step) | consolidation-layer-spec.md:53 | In: all requirements, topics, open questions. Out: critic findings; fixable ones back to K2 once |
| CON-031 | COMP | K6 Policy Agent (agent, multi-agent spec §7) | consolidation-layer-spec.md:54 | In: requirements, case policy index. Out: policy results and marks |
| CON-032 | COMP | K7 Guardrails check (Guardrails Service call, then rule) | consolidation-layer-spec.md:55 | In: every text field of every requirement and of the review pack. Out: pass, or findings by class |
| CON-033 | COMP | K8 Hold (rule) | consolidation-layer-spec.md:56 | In: stopping findings. Out: `consolidation.held`; on `consolidation.resume`, re-draft or record |
| CON-034 | COMP | K9 Document builder (rule) | consolidation-layer-spec.md:57 | In: checked requirements, open items. Out: BRD and ERD |
| CON-035 | OUT | BRD and ERD are versioned, each canonical JSON plus Markdown and PDF, with a *Why* for every requirement | consolidation-layer-spec.md:57 | Built by K9 |
| CON-036 | COMP | K10 Provenance and review pack (rule) | consolidation-layer-spec.md:58 | In: requirements, rationales, marks, critic notes, feedback resolution. Out: provenance index and review pack |
| CON-037 | COMP | K11 Completion (rule) | consolidation-layer-spec.md:59 | In: keys, usage. Out: `consolidation.completed` |
| CON-038 | RULE | Flow order: K1 → K2 → K3 → K4 → K5 → K6 → K7; on pass K9 → K10 → K11 → `consolidation.completed` | consolidation-layer-spec.md:43 | Diagram img/consolidation-flow.mmd |
| CON-039 | RULE | Flow: on a stopping class K7 → K8 Hold sends `consolidation.held`; after `consolidation.resume` flow goes back to K2 | consolidation-layer-spec.md:43 |  |
| CON-040 | RULE | Flow loop: K3 rebuild once on failure (back to K2) | consolidation-layer-spec.md:43 |  |
| CON-041 | RULE | Flow loop: K5 re-draft once when fixable (back to K2) | consolidation-layer-spec.md:43 |  |
| CON-042 | COMP | Guardrails Service (called by K7) | consolidation-layer-spec.md:55 | Same service that checks ingested content (line 915) |
| CON-043 | RULE | Store L1 case: read topics, items, open questions, parts (for quotes), the brief's four facts; write nothing | consolidation-layer-spec.md:65 |  |
| CON-044 | RULE | Store task results: read every closed task's result document and its stored reasoning; write nothing | consolidation-layer-spec.md:66 |  |
| CON-045 | RULE | Store review records: read feedback points of the previous review (rounds 2+); write nothing | consolidation-layer-spec.md:67 |  |
| SEC-211 | SEC | Policy registry read only through the Policy Agent; consolidation writes nothing to it | consolidation-layer-spec.md:68 |  |
| CON-046 | RULE | Store case outputs: read previous versions (rounds 2+); write BRD, ERD, provenance index, review pack, reasoning of its own model steps | consolidation-layer-spec.md:69 |  |
| SEC-212 | SEC | Past data, L6, archive: consolidation neither reads nor writes | consolidation-layer-spec.md:70 | See CONFLICT on L6 reads |

### Consolidation — K1 Intake

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-047 | MSG | `consolidation.run` fields | consolidation-layer-spec.md:80-123 | `command`, `run_id`, `case_id`, `run_ids[]`, `dispatch_ids[]`, `tasks[]`, `failed_tasks[]`, `open_questions[]` (need IDs e.g. T11-n1), `round`, `feedback_key` (null in round 1), `outputs[]` (`brd`, `erd`) |
| CON-048 | MSG | `consolidation.run` `tasks[]` entry fields | consolidation-layer-spec.md:92-111 | `task_id`, `status` (`answered`, `not_found`, ...), `result_key` (case/<case_id>/results/<task_id>.json) |
| CON-049 | RULE | A `not_found` task counts as closed (settled) for consolidation; only closed tasks are consolidated | consolidation-layer-spec.md:74 | 2P |
| CON-050 | CHECK | K1: every task listed is closed | consolidation-layer-spec.md:126 | Fail → `consolidation.failed`, `internal_error` |
| CON-051 | CHECK | K1: every `result_key` exists | consolidation-layer-spec.md:126 | Fail → `consolidation.failed`, `internal_error` |
| CON-052 | CHECK | K1: the round is the case record's round | consolidation-layer-spec.md:126 | Fail → `consolidation.failed`, `internal_error` |
| CON-053 | CHECK | K1: no other consolidation is running for the case (one per round) | consolidation-layer-spec.md:126 | Refs arch §4.6. Fail → `consolidation.failed`, `internal_error` |
| CON-054 | FAIL | `internal_error` raised by K1 when any intake check fails, ending in `consolidation.failed` | consolidation-layer-spec.md:126 |  |
| CON-055 | RULE | K1 reads topics (member items and quotes), open questions, every result document, the case brief's four facts; rounds 2+ also previous outputs and feedback | consolidation-layer-spec.md:128 |  |
| CON-056 | RULE | K1 groups results by topic using each task's `topic_id` | consolidation-layer-spec.md:128 |  |
| CON-057 | OUT | Consolidation context fields | consolidation-layer-spec.md:132-285 | `case_id`, `round`, `case_facts`, `topics[]`, `results{}`, `policy_index[]`, `previous_outputs` (null round 1), `feedback[]` |
| CON-058 | OUT | `case_facts` (brief's four facts) fields | consolidation-layer-spec.md:136-141 | `account_id`, `company`, `product_area`, `case_date` |
| CON-059 | OUT | Context `topics[]` entry fields | consolidation-layer-spec.md:143-222 | `topic_id`, `label`, `members[]`, `task_results[]` (task IDs); open-question-only topic carries `open_question` (need ID) instead of `task_results` |
| CON-060 | OUT | Topic `members[]` entry fields | consolidation-layer-spec.md:147-151 | `item_id`, `part_id`, `quote` |
| CON-061 | OUT | Context `results{}` keyed by task_id: what drafter uses | consolidation-layer-spec.md:224-268 | `status`, `summary_verdict` (e.g. `consistent`, `no_record`), `sources[]` {`source_id`, `quote`}; research adds `meaning`; live system adds `record_summary` {`entity_id`, `status`, `title`} |
| CON-062 | RULE | A `not_found` task result is carried as `status: not_found`, `summary_verdict: no_record`, no sources | consolidation-layer-spec.md:264-267 |  |
| CON-063 | OUT | Context `policy_index[]` entry fields | consolidation-layer-spec.md:269-282 | `policy_id`, `version`, `kind` (`security`, `commercial`), `title` |
| CON-064 | RULE | Live System Verifier result's full content follows that agent's format; context shows only a summary | consolidation-layer-spec.md:288 |  |

### Consolidation — K2 Requirement drafter

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-065 | RULE | K2 is a model step per multi-agent spec §4.3 (shell model step with M4 checks) | consolidation-layer-spec.md:292 |  |
| CFG-224 | CONFIG | Prompt template `requirement_draft@1.0.0` | consolidation-layer-spec.md:292 | Templates live in L6 (arch §3.1) |
| CFG-225 | CONFIG | K2 reasoning mode `structured` | consolidation-layer-spec.md:292 |  |
| CON-066 | LIMIT | K2 reasoning budget 800 tokens | consolidation-layer-spec.md:292 |  |
| CON-067 | LIMIT | K2: one model call per topic that has results | consolidation-layer-spec.md:292 |  |
| CON-068 | RULE | Topics that are only open questions are not drafted; they go to the review as open questions | consolidation-layer-spec.md:292 |  |
| UI-052 | UI | Open-question-only topics shown to the reviewer as open questions | consolidation-layer-spec.md:292 | 2P |
| CON-069 | MSG | K2 input fields | consolidation-layer-spec.md:296-375 | `prompt`, `topic` {`topic_id`, `label`, `members[]`, `task_results[]`}, `results{}` (with sources), `policies[]`, `decisions[]`, `requirement_types[]`, `fields_allowed[]` |
| CON-070 | RULE | K2 input carries only the policies in scope and reviewer decisions about the topic (none in round 1) | consolidation-layer-spec.md:294 |  |
| CON-071 | MSG | K2 input `policies[]` entry fields | consolidation-layer-spec.md:350-359 | `policy_id`, `version`, `kind`, `title`, `statement`, `check` {`type` e.g. `text`} |
| CFG-226 | CONFIG | Requirement types list | consolidation-layer-spec.md:362-367 | `business_need`, `functional`, `non_functional`, `constraint` |
| CFG-227 | CONFIG | Allowed structured fields list (`fields_allowed`) | consolidation-layer-spec.md:368-374 | `enforcement_mode`, `channel`, `user_group`, `tracked_in`, `discount_percent` |
| CON-072 | RULE | K2 writes one requirement per distinct need in the topic | consolidation-layer-spec.md:378 |  |
| CON-073 | RULE | K2 gives per requirement: statement, BRD/ERD fields supportable from sources, structured fields (for rule-type policy checks), acceptance criteria where sources state expected behaviour, rationale | consolidation-layer-spec.md:378 |  |
| CON-074 | RULE | K2 leaves `estimate` empty | consolidation-layer-spec.md:378 |  |
| CON-075 | RULE | K2 sets `criticality` only when a source states it (e.g. "a must"), otherwise empty | consolidation-layer-spec.md:378 |  |
| CON-076 | CHECK | K2 output checked by M4: reasoning refs, quotes, links | consolidation-layer-spec.md:380 |  |
| CON-077 | OUT | K2 output fields | consolidation-layer-spec.md:382-565 | `reasoning` {`steps[]`, `conclusion`}, `requirements[]`, `reasoning_ref` |
| CON-078 | OUT | K2 reasoning step fields | consolidation-layer-spec.md:385-391 | `n`, `thought`, `refs[]`; refs are part_ids, `<task_id>:<source_id>`, policy_ids |
| CON-079 | OUT | K2 reasoning stored at `case/<case_id>/consolidation/round-<n>/reasoning/K2-<topic_id>.json` | consolidation-layer-spec.md:564 | Linked via `reasoning_ref` |
| CON-080 | OUT | Other topics drafted the same way; output keyed by topic_id, each with `requirements[]` and `reasoning_ref` | consolidation-layer-spec.md:568-696 |  |

### Consolidation — Requirement and rationale fields

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-081 | OUT | Requirement field `req_id` | consolidation-layer-spec.md:434 | Format e.g. FR-02 |
| CON-082 | OUT | Requirement field `topic_ids[]` | consolidation-layer-spec.md:435 |  |
| CON-083 | OUT | Requirement field `type` (one of requirement types) | consolidation-layer-spec.md:438 |  |
| CON-084 | OUT | Requirement field `statement` | consolidation-layer-spec.md:439 |  |
| CON-085 | OUT | Requirement field `fields{}` (structured, from `fields_allowed`) | consolidation-layer-spec.md:440-444 | e.g. `enforcement_mode` (`block`, `log_only`), `channel` (`browser_upload`, `browser`, `internal_tools`, `coding_assistant_plugin`), `tracked_in` |
| CON-086 | OUT | Requirement field `audience` | consolidation-layer-spec.md:445 |  |
| CON-087 | OUT | Requirement field `goal` | consolidation-layer-spec.md:446 |  |
| CON-088 | OUT | Requirement field `criticality` (e.g. `high`, or null) | consolidation-layer-spec.md:447 |  |
| CON-089 | OUT | Requirement field `acceptance_criteria[]` (may be empty) | consolidation-layer-spec.md:448-450 |  |
| CON-090 | OUT | Requirement field `estimate` (always null from model) | consolidation-layer-spec.md:451 |  |
| CON-091 | OUT | Requirement field `rationale[]` | consolidation-layer-spec.md:452-491 |  |
| CON-092 | OUT | Requirement field `reasoning_steps[]`: K2 thoughts it rests on | consolidation-layer-spec.md:492-496 |  |
| CON-093 | OUT | Rationale step fields: `n`, `type`, `text`, plus `source` (non-inference) or `from` (inference) | consolidation-layer-spec.md:453-490 |  |
| CON-094 | OUT | Rationale `evidence` step source fields | consolidation-layer-spec.md:455-460 | `part_id`, `quote` |
| CON-095 | OUT | Rationale `finding` step source fields | consolidation-layer-spec.md:473-479 | `task_id`, `source_id`, `quote` |
| CON-096 | OUT | Rationale `policy` step source fields | consolidation-layer-spec.md:538-544 | `policy_id`, `version`, `quote` |
| CON-097 | OUT | Rationale `inference` step: `from[]` earlier step numbers, no source | consolidation-layer-spec.md:482-490 |  |
| CON-098 | OUT | Rationale `decision` step type (reviewer decision) | consolidation-layer-spec.md:709 | Named in K3 checks; source format per arch §3.1 (`feedback_id`, comment) |
| CON-099 | RULE | A not_found result is citable as a `finding` step: `source_id: search_record`, `quote: no_record` ("no record" is a finding too) | consolidation-layer-spec.md:604-608,699 |  |

### Consolidation — K3 Rationale and value checks

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-100 | RULE | K3 runs code checks on every drafted requirement, as fixed in arch §3.1 | consolidation-layer-spec.md:703 |  |
| CON-101 | RULE | K3 input: drafted requirements and every source their steps cite (parts, result documents, policies, feedback) | consolidation-layer-spec.md:705 |  |
| CON-102 | CHECK | `sources_verbatim`: every evidence, finding, policy and decision step's quote occurs word for word in its source | consolidation-layer-spec.md:709 |  |
| CON-103 | CHECK | `inference_cites_earlier_steps`: every inference names earlier steps in `from` | consolidation-layer-spec.md:710 |  |
| CON-104 | CHECK | `no_new_facts_in_inference`: an inference contains no ticket ID, number, system or product name not in the steps it names | consolidation-layer-spec.md:711 |  |
| CON-105 | CHECK | `statement_values_in_steps`: every ID, number and named system in statement and `fields` appears in a step | consolidation-layer-spec.md:712 |  |
| CON-106 | CHECK | `rests_on_evidence_or_decision`: at least one evidence or decision step; not only hidden or metadata parts | consolidation-layer-spec.md:713 |  |
| CON-107 | CHECK | `no_made_up_values`: `estimate` empty; `criticality` empty unless a step's quote states it | consolidation-layer-spec.md:714 |  |
| CON-108 | CHECK | `failed_task_marks_unverified`: a step citing a failed task makes the requirement `unverified` | consolidation-layer-spec.md:715 |  |
| CON-109 | OUT | K3 output fields | consolidation-layer-spec.md:719-742 | `checked[]` {`req_id`, `passed`}, `rebuilt[]`, `unverified[]`, `dropped_steps[]` |
| CON-110 | RULE | A failing requirement is sent back to K2 once with the failed checks listed | consolidation-layer-spec.md:745 | One more model call for that topic |
| CON-111 | LIMIT | K3 rebuilds: 1 per failing requirement (one extra K2 call per topic) | consolidation-layer-spec.md:745 |  |
| CON-112 | RULE | If it fails again it keeps only its passing steps and is marked `unverified`, with the failed checks as the reason | consolidation-layer-spec.md:745 |  |

### Consolidation — K4 Feedback accounting

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-113 | RULE | K4 runs in rounds 2 and later only (spec §5) | consolidation-layer-spec.md:749 |  |
| CON-114 | OUT | K4 round-1 output `{ "feedback_resolution": [] }` | consolidation-layer-spec.md:749 |  |

### Consolidation — K5 Critics

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-115 | RULE | K5 checks quality of requirements as a set: rule checks (code) first, then one model step for what code can't judge | consolidation-layer-spec.md:753 |  |
| CFG-228 | CONFIG | Prompt template `critic_review@1.0.0`, reasoning mode `structured` | consolidation-layer-spec.md:753 |  |
| CON-116 | LIMIT | K5 model step: one call, reasoning budget 1,500 tokens | consolidation-layer-spec.md:753 |  |
| CON-117 | RULE | K5 input: all checked requirements, the topics, the open questions | consolidation-layer-spec.md:755 |  |
| CON-118 | CHECK | `vague_terms` (rule): words from a list in L6 | consolidation-layer-spec.md:759 |  |
| CFG-229 | CONFIG | Vague-terms list in L6 | consolidation-layer-spec.md:759 | Examples "fast", "user-friendly", "etc.", "as needed" |
| CON-119 | CHECK | `acceptance_criteria_present` (rule): functional requirements with no acceptance criteria | consolidation-layer-spec.md:760 |  |
| CON-120 | CHECK | `every_topic_covered` (rule): a topic with neither a requirement nor an open question | consolidation-layer-spec.md:761 |  |
| CON-121 | CHECK | `duplicate_ids_or_fields` (rule): two requirements with the same `tracked_in` and `channel` | consolidation-layer-spec.md:762 |  |
| CON-122 | CHECK | `unconfirmed_basis` (model): a requirement resting on a claim a finding didn't confirm | consolidation-layer-spec.md:763 |  |
| CON-123 | CHECK | `conflicting_requirements` (model): two requirements that can't both be met | consolidation-layer-spec.md:764 |  |
| CON-124 | CHECK | `ambiguity` (model): a statement two engineers would read differently | consolidation-layer-spec.md:765 |  |
| CON-125 | OUT | K5 output fields | consolidation-layer-spec.md:769-843 | `rule_findings[]`, `model_findings[]`, `reasoning` {`steps[]` with `n`, `thought`, `refs[]` (req_ids); `conclusion`}, `reasoning_ref` |
| CON-126 | OUT | K5 `rule_findings[]` entry fields | consolidation-layer-spec.md:772-778 | `finding_id` (cr-r<round>-nn), `check`, `req_id`, `severity`, `fixable` |
| CON-127 | OUT | K5 `model_findings[]` entry fields | consolidation-layer-spec.md:788-813 | `finding_id`, `check`, `req_id` or `req_ids[]`, `severity`, `fixable`, `note`, `reasoning_steps[]` |
| CON-128 | OUT | Critic finding severity values `minor`, `major` | consolidation-layer-spec.md:776,792 |  |
| CON-129 | OUT | K5 reasoning stored at `case/<case_id>/consolidation/round-<n>/reasoning/K5.json` | consolidation-layer-spec.md:842 |  |
| CON-130 | RULE | Fixable findings go back to K2 once, for the requirements concerned, with the findings listed | consolidation-layer-spec.md:846 |  |
| CON-131 | LIMIT | K5 fix pass: once | consolidation-layer-spec.md:846 |  |
| CON-132 | RULE | In the fix pass K2 adds acceptance criteria only where a source states the behaviour; otherwise it stays empty and the finding stays | consolidation-layer-spec.md:846 |  |
| CON-133 | RULE | Findings that are not fixable go to the review pack as critic notes | consolidation-layer-spec.md:846 |  |
| CON-134 | RULE | Critics never block | consolidation-layer-spec.md:846 |  |
| CON-135 | OUT | Fix-pass output fields | consolidation-layer-spec.md:850-873 | `fixed[]` {`finding_id`, `req_id`, `acceptance_criteria[]`}, `not_fixed[]` {`finding_id`, `req_id`, `reason`}, `critic_notes[]` (finding IDs) |
| CON-136 | RULE | Fixable findings that stay unfixed are also listed in `critic_notes` | consolidation-layer-spec.md:861-872 | cr-r1-01 example |
| UI-053 | UI | Reviewer sees critic notes (non-fixable and unfixed findings) in the review pack | consolidation-layer-spec.md:846 |  |

### Consolidation — K6 Policy Agent

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-137 | RULE | K6 runs the Policy Agent (multi-agent spec §7) on the requirements | consolidation-layer-spec.md:878 |  |
| CON-138 | RULE | Consolidation layer starts the Policy Agent | consolidation-layer-spec.md:878 | Not the orchestrator |
| CON-139 | LIMIT | Policy Agent deadline 10 minutes, held by the consolidation layer | consolidation-layer-spec.md:878 |  |
| CON-140 | RULE | Consolidation layer holds the Policy Agent's limits | consolidation-layer-spec.md:878 |  |
| CON-141 | RULE | Consolidation adds the Policy Agent's usage to the layer's usage | consolidation-layer-spec.md:878 | Reported in `consolidation.completed` usage |
| CON-142 | MSG | K6 input: the requirements with their `fields`, and the case's policy index | consolidation-layer-spec.md:880 |  |
| CON-143 | OUT | K6 output `results[]` entry fields | consolidation-layer-spec.md:886-900 | `req_id`, `policy_id`, `version`, `result`, `checked_by` (e.g. `agent`) |
| CON-144 | OUT | Policy result values `matches_policy`, `does_not_match_policy`, `not_applicable` | consolidation-layer-spec.md:880 |  |
| CON-145 | OUT | K6 output `policy_flags[]` entry fields | consolidation-layer-spec.md:902-909 | `req_id`, `policy_id`, `mark` ("Does not match policy"), `reason` |
| CON-146 | RULE | A rule-type policy is `not_applicable` to a requirement lacking the field it checks (e.g. no `discount_percent`) | consolidation-layer-spec.md:880 |  |
| CON-147 | RULE | Every requirement is checked by the Policy Agent (FR-02, FR-09 too) | consolidation-layer-spec.md:882 |  |
| UI-054 | UI | Requirement with a policy flag is shown marked "Does not match policy" with policy and reason | consolidation-layer-spec.md:880,906 |  |

### Consolidation — K7 Guardrails check

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-148 | RULE | Every text field of every requirement and every text going into the review pack is sent to the Guardrails Service as a buffer, like ingested content | consolidation-layer-spec.md:915 | Includes rationale texts (line 941) |
| CON-149 | RULE | Guardrails findings sorted into stopping classes and others (arch §5.5) | consolidation-layer-spec.md:915 |  |
| SEC-213 | SEC | After the Guardrails check, code escapes every text for the channels it will be shown in | consolidation-layer-spec.md:915 |  |
| CON-150 | MSG | `guardrails.check` call fields | consolidation-layer-spec.md:919-952 | `call`, `texts[]`, `stopping_classes[]`, `case_classification` (e.g. `internal`), `audience` (e.g. `customer_facing_brd`) |
| CON-151 | MSG | `guardrails.check` `texts[]` entry fields | consolidation-layer-spec.md:923-942 | `text_id` (`<req_id>.<field>`, e.g. FR-02.statement), `text` |
| CFG-230 | CONFIG | Stopping classes list | consolidation-layer-spec.md:944-949 | `personal_data`, `insider_information`, `secrets`, `injected_content`; arch §5.5 keeps list in L6 |
| CON-152 | OUT | `guardrails.check` result fields | consolidation-layer-spec.md:957-966 | `verdict` (`pass`), `stopping_findings[]`, `other_findings[]`, `escaped_for[]` (`slack`, `email`) |
| CFG-231 | CONFIG | Channels each text is escaped for (case channels, e.g. `slack`, `email`) | consolidation-layer-spec.md:38,915,962-965 | 2P |
| CON-153 | RULE | `insider_information` judged against the audience: internal-only details are stopping in the customer-facing BRD, not in the ERD (engineering) | consolidation-layer-spec.md:969 |  |
| CON-154 | RULE | A stopping finding goes to K8 Hold (spec §4) | consolidation-layer-spec.md:969 |  |

### Consolidation — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-155 | CONFLICT | Stores table says consolidation reads nothing from L6, but K5 `vague_terms` uses a list in L6 and prompt templates/reasoning modes are set in L6 | consolidation-layer-spec.md:70 vs consolidation-layer-spec.md:759; architecture-overview.md:104 | Internal and cross-spec; L6 read access needed |
| CON-156 | CONFLICT | Policy Agent step order: K6 runs before K9 builds the BRD/ERD, but Policy Agent input carries `draft_key` = outputs/brd_v1.json and runs "after the draft exists" | consolidation-layer-spec.md:43,54,57 vs multi-agent-layer-spec.md:3533,3633,3641; architecture-overview.md:1129 | Which draft key exists at K6? |
| CON-157 | CONFLICT | K6 checks FR-02 and FR-09 by agent too (4 requirements, 1 model call per requirement), but Policy Agent usage shows 2 llm_calls and only FR-04/FR-07 as input | consolidation-layer-spec.md:882-900 vs multi-agent-layer-spec.md:3643-3666,3900-3905; architecture-overview.md:420,716 |  |
| CON-158 | CONFLICT | Requirement text field name: consolidation requirement uses `statement` (no `product_area`, no `evidence_part_ids`); Policy Agent input expects `text`, `product_area`, `evidence_part_ids` | consolidation-layer-spec.md:439,880 vs multi-agent-layer-spec.md:3634,3647-3657 | Mapping not specified |
| CON-159 | CONFLICT | `rests_on_evidence_or_decision` failure: arch says marked unverified directly (no rebuild); K3 sends every failing requirement back to K2 once first | consolidation-layer-spec.md:745 vs architecture-overview.md:124 |  |

### Consolidation — K9 Document builder

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-160 | COMP | K9 Document builder: builds the BRD and the ERD | consolidation-layer-spec.md:971-973 | Input: checked requirements and rationales; output: `outputs[]` with JSON key, MD/PDF renditions, hash |
| CON-161 | RULE | No model writes text in K9; every sentence comes from a checked requirement or its rationale | consolidation-layer-spec.md:973 | Explanation reader sees is exactly what K3 checked |
| PUB-071 | OUT | Each document (BRD, ERD) produced in three formats from one source: JSON, Markdown, PDF | consolidation-layer-spec.md:975-981 |  |
| PUB-072 | OUT | Canonical JSON: the system's record, machine-readable, versioned, built from checked requirements | consolidation-layer-spec.md:979 | Used by review, approval, past data and the archive |
| PUB-073 | OUT | Markdown rendition: rendered from the JSON by a fixed template | consolidation-layer-spec.md:980 | Human-readable, portable (browser, code host, wiki, chat), diffable between versions |
| PUB-074 | OUT | PDF rendition: rendered from the Markdown by a fixed template; fixed layout, page numbers | consolidation-layer-spec.md:981 | For presenting, sharing, sign-off |
| PUB-075 | RULE | Markdown and PDF never contain anything the JSON doesn't | consolidation-layer-spec.md:983 |  |
| PUB-076 | RULE | Each MD and PDF carries the SHA-256 of the canonical JSON in its header | consolidation-layer-spec.md:983 | Lets a reader check a PDF belongs to a version |
| PUB-077 | OUT | Document section: Header (case, document, version, status, round, date, content hash; approver and time for approved version) | consolidation-layer-spec.md:989 | Source: case record, review record. Status values `draft`, `approved`, `closed_not_approved` |
| PUB-078 | OUT | Document section: How to read this document (what marks mean; every Why built only from listed evidence) | consolidation-layer-spec.md:990 | Fixed template text |
| PUB-079 | OUT | Document section: Summary (counts by criticality, open questions, marks, pending estimates; sources used) | consolidation-layer-spec.md:991 | Computed from the JSON |
| PUB-080 | OUT | Document section: Each requirement (statement and fields; Why as numbered reasons with citation ending in conclusion; Checks: verification and policy results; Marks) | consolidation-layer-spec.md:992 | From the requirement and its rationale |
| PUB-081 | OUT | Document section: Decisions made in review (each reviewer decision, comment, how applied; rounds 2+) | consolidation-layer-spec.md:993 | From feedback resolution |
| PUB-082 | OUT | Document section: Open items (open questions, unverified requirements, critic notes, pending estimates) | consolidation-layer-spec.md:994 | From review pack |
| PUB-083 | OUT | Document section: Evidence and sources (every citation: what, where, when read, exact quote) | consolidation-layer-spec.md:995 | Where = file and position, ticket and field, policy and version, page |
| PUB-084 | RULE | People shown by organisation and role, never by name; unconfirmed speaker attribution says so | consolidation-layer-spec.md:1001 | Personal data stays out of portable documents |
| PUB-085 | RULE | Quotes shown exactly as in the source, in quotation marks | consolidation-layer-spec.md:1002 |  |
| PUB-086 | RULE | Citations link to the case's source viewer, which checks the reader's access | consolidation-layer-spec.md:1003 | Forwarded document doesn't open sources |
| PUB-087 | RULE | Markdown is plain: no raw HTML, every text escaped | consolidation-layer-spec.md:1004 | No scripts or hidden content |
| PUB-088 | RULE | Draft or closed version carries status in header and, in the PDF, a watermark on every page | consolidation-layer-spec.md:1005 |  |
| PUB-089 | RULE | File naming `case/<case_id>/outputs/<doc>_v<version>.<json/md/pdf>` (e.g. `brd_v1.md`) | consolidation-layer-spec.md:1006 | Versions sort and can't be confused |
| PUB-090 | RULE | Document ID inside the file: `<doc>-<case_id>-v<version>` (e.g. `brd-RC-2026-0142-v1`) | consolidation-layer-spec.md:1006 | See CONFLICT-001 |
| CFG-232 | CONFIG | Fixed document templates: JSON-to-Markdown template, Markdown-to-PDF template, fixed "How to read" text | consolidation-layer-spec.md:980-990 | Changes gated by eval suites (2422) |
| PUB-091 | COMP | Case source viewer (citation link target that checks reader access) | consolidation-layer-spec.md:1003 | Required by PUB-016 |

### Consolidation — K9 Canonical JSON (BRD)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-092 | OUT | BRD JSON header fields: `doc`, `doc_id`, `case_id`, `title`, `version`, `round`, `status`, `generated_at` | consolidation-layer-spec.md:1013-1021 | `doc` = brd or erd |
| PUB-093 | OUT | `content_sha256`: computed over the document without this field | consolidation-layer-spec.md:1022 |  |
| PUB-094 | OUT | `approval`: null until approved; for approved version holds who approved, when, round | consolidation-layer-spec.md:1023 | See after-approval header 1573 |
| PUB-095 | OUT | `summary` fields: `requirements` (count), `by_criticality` (high/.../unset counts), `open_questions`, `marks`, `pending_estimates`, `sources[]` (labels) | consolidation-layer-spec.md:1024-1041 |  |
| PUB-096 | OUT | Requirement fields: `req_id`, `title`, `statement`, `type`, `audience`, `goal`, `user_need`, `criticality` (nullable), `tracked_in` (nullable ticket) | consolidation-layer-spec.md:1044-1052 | `type` e.g. functional |
| PUB-097 | OUT | Requirement `why[]` steps: `n`, `text`, `cite` (evidence ref) | consolidation-layer-spec.md:1053-1069 |  |
| PUB-098 | OUT | Requirement `conclusion` (text) | consolidation-layer-spec.md:1070 | Rendered as "Therefore:" |
| PUB-099 | OUT | Requirement `checks`: `verified_against[]` (ticket IDs), `policies[]` (`policy_id`, `version`, `result`) | consolidation-layer-spec.md:1071-1082 | `result` values `matches_policy`, `does_not_match_policy` |
| PUB-100 | OUT | Requirement `marks[]`: `mark`, `detail`, `cite` (optional) | consolidation-layer-spec.md:1162-1177 | Mark names seen: "Does not match policy", "Unconfirmed basis", "No acceptance criteria" |
| PUB-101 | OUT | Requirement `unverified` (boolean) | consolidation-layer-spec.md:1084 |  |
| PUB-102 | OUT | `open_questions[]`: `id` (Q-number), `question_id`, `question`, `cite` | consolidation-layer-spec.md:1224-1231 |  |
| PUB-103 | OUT | `review_notes[]`: `note`, `req_ids[]` | consolidation-layer-spec.md:1232-1240 | Rendered as "Notes from the checks" |
| PUB-104 | OUT | `decisions_in_review[]` (empty in round 1) | consolidation-layer-spec.md:1241 | Filled after review rounds |
| PUB-105 | OUT | `evidence` map keyed by ref (E = case material, F = findings, P = policies) | consolidation-layer-spec.md:1242, 1332 |  |
| PUB-106 | OUT | Evidence kind `document`: `where` (doc, section, line), `part_id`, `quote` | consolidation-layer-spec.md:1243-1248 |  |
| PUB-107 | OUT | Evidence kind `call`: `where` (call, date, timestamp), `speaker` (org + role, with confirmation status), `part_id`, `quote` | consolidation-layer-spec.md:1249-1255 | "(speaker proposed by transcription, not confirmed)" |
| PUB-108 | OUT | Evidence kind `live_record`: `where` (ticket, field, read time UTC), `task_id`, `quote` | consolidation-layer-spec.md:1277-1282 |  |
| PUB-109 | OUT | Evidence kind `public_page`: `where` (URL, section, read time), `task_id`, `quote` | consolidation-layer-spec.md:1289-1294 |  |
| PUB-110 | OUT | Evidence kind `search_record`: `where` (searches performed, date), `task_id`, `quote` | consolidation-layer-spec.md:1301-1306 | e.g. "No earlier decision found." |
| PUB-111 | OUT | Evidence kind `policy`: `where` (policy, version), `policy_id`, `quote` | consolidation-layer-spec.md:1307-1312 |  |

### Consolidation — K9 Canonical JSON (ERD)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-112 | OUT | ERD JSON: same header and evidence as BRD | consolidation-layer-spec.md:1317 |  |
| PUB-113 | OUT | ERD requirement fields: `summary`, `details`, `type` (FR or NFR), `acceptance_criteria`, `estimate`, `criticality`, `tracked_in`, plus `why`, `conclusion`, `checks`, `marks` | consolidation-layer-spec.md:1317 |  |

### Consolidation — K9 Markdown BRD

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-114 | OUT | BRD MD title: "Business Requirements Document: <title>" | consolidation-layer-spec.md:1324 |  |
| PUB-115 | OUT | BRD MD header lines: Case, Document ID, Version, Round; Status line (e.g. "DRAFT, awaiting review") with generated time UTC; Content hash `sha256:` | consolidation-layer-spec.md:1326-1328 |  |
| PUB-116 | OUT | BRD MD "How to read this document" text (Why only from cited evidence; Checks; Marks; E/F/P refs listed at end) | consolidation-layer-spec.md:1330-1332 |  |
| PUB-117 | OUT | BRD MD Summary table: Requirements (with criticality breakdown, "not yet set"), Open questions, Marks (with which requirement), Estimates pending (from engineering), Sources | consolidation-layer-spec.md:1334-1342 |  |
| PUB-118 | OUT | BRD MD per requirement: heading `<req_id>: <title>`, statement as blockquote, field table (Audience, Goal, User need, Criticality, Tracked in if any) | consolidation-layer-spec.md:1346-1356 | Null criticality rendered "Not set (no source states it)" (1404) |
| PUB-119 | OUT | BRD MD per requirement: Why as numbered list with `[ref]`, then "Therefore:" conclusion | consolidation-layer-spec.md:1358-1364 |  |
| PUB-120 | OUT | BRD MD per requirement: Checks bullets ("Verified against ticket X" or "Not verified against a live system"; "Policy <id> v<n>: matches / does not match") | consolidation-layer-spec.md:1366-1369, 1413-1416 |  |
| PUB-121 | OUT | BRD MD per requirement: Marks bullets "⚠ <mark>: <detail> [ref]" | consolidation-layer-spec.md:1418-1422 |  |
| PUB-122 | OUT | BRD MD Open questions table: #, Question, Raised (who, where, [ref]) | consolidation-layer-spec.md:1449-1453 |  |
| PUB-123 | OUT | BRD MD "Notes from the checks" section (review notes / critic set-level notes) | consolidation-layer-spec.md:1455-1457 |  |
| PUB-124 | OUT | BRD MD Evidence and sources table: Ref, Where (with speaker and confirmation status), Quote | consolidation-layer-spec.md:1459-1473 |  |

### Consolidation — K9 Markdown ERD

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-125 | OUT | ERD MD title "Engineering Requirements Document: <title>" and same header block as BRD | consolidation-layer-spec.md:1479-1483 | Own doc ID `erd-...-v1` and own hash |
| PUB-126 | OUT | ERD MD "How to read": what to build, how accepted, why; estimates left empty on purpose | consolidation-layer-spec.md:1485-1487 |  |
| PUB-127 | RULE | Estimates come from engineering, never from the case material | consolidation-layer-spec.md:1487 | Rendered "Pending (engineering)" |
| PUB-128 | OUT | ERD MD Summary table: Requirements by type, With acceptance criteria (n of m, with reason for missing), Estimates pending (list), Tracked in tickets (req → ticket) | consolidation-layer-spec.md:1489-1496 |  |
| PUB-129 | OUT | ERD MD per requirement: table Type, Details (channel, enforcement, tracking), Criticality, Estimate | consolidation-layer-spec.md:1500-1507 |  |
| PUB-130 | OUT | ERD MD per requirement: Acceptance criteria bullets, or "none yet (reason)" | consolidation-layer-spec.md:1509-1511, 1539 |  |
| PUB-131 | OUT | ERD MD per requirement: one-line Why with refs; inline Marks | consolidation-layer-spec.md:1513, 1543 |  |
| PUB-132 | OUT | ERD MD Open items section: open questions, pending estimates, missing acceptance criteria and marks | consolidation-layer-spec.md:1560-1564 |  |
| PUB-133 | OUT | ERD MD Evidence and sources (same table as BRD of same version) | consolidation-layer-spec.md:1566-1568 |  |

### Consolidation — K9 After approval

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-134 | OUT | Approved version header adds who approved, when, in which round, hash of approved JSON | consolidation-layer-spec.md:1573 |  |
| PUB-135 | RULE | Approved version drops the DRAFT status and the watermark | consolidation-layer-spec.md:1573 |  |
| PUB-136 | OUT | "Decisions made in review" section: one row per feedback point; columns Round, Decision (quoted comment), By (role), Applied to (req IDs), How | consolidation-layer-spec.md:1573-1584 |  |
| PUB-137 | RULE | Each review decision also appears as a numbered reason under the requirement's Why | consolidation-layer-spec.md:1586 | Explanation shows sources and reviewer decisions |
| UI-055 | UI | Reader sees approver (role), time and round in the approved document header and the review decisions table | consolidation-layer-spec.md:1573-1586 |  |

### Consolidation — K9 PDF and output

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| PUB-138 | OUT | PDF layout: A4; header = document title and status; footer = case ID, version, page n of m, content hash | consolidation-layer-spec.md:1590 |  |
| PUB-139 | RULE | PDF watermark "DRAFT" or "CLOSED, NOT APPROVED" on every page unless approved | consolidation-layer-spec.md:1590 |  |
| PUB-140 | RULE | PDF citations stay as links to the source viewer; PDF adds nothing the Markdown doesn't have | consolidation-layer-spec.md:1590 |  |
| PUB-141 | OUT | K9 output `outputs[]`: `kind`, `version`, `key` (JSON path), `renditions` {`md`, `pdf`}, `content_sha256` | consolidation-layer-spec.md:1594-1618 |  |

### Consolidation — K10 Provenance and review pack

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-162 | COMP | K10 Provenance and review pack | consolidation-layer-spec.md:1621 | Writes provenance index and review pack |
| PUB-142 | OUT | Provenance index: `case_id`, `version`, `requirements` map req_id → {`topic_ids`, `task_ids`, `part_ids`, `policy_ids`, `feedback_ids`} | consolidation-layer-spec.md:1625-1686 |  |
| PUB-143 | OUT | Provenance index `open_questions` map question_id → {`topic_ids`, `part_ids`} | consolidation-layer-spec.md:1687-1696 |  |
| PUB-144 | RULE | Provenance index holds IDs only; orchestrator uses it to route feedback without reading content | consolidation-layer-spec.md:1623 |  |
| PUB-145 | RULE | Review pack is escaped for each channel; every text in it passed K7 | consolidation-layer-spec.md:1700 |  |
| PUB-146 | OUT | Review pack header: `case_id`, `round`, `review_pack_version` | consolidation-layer-spec.md:1703-1706 |  |
| PUB-147 | OUT | Review pack `requirements[]`: `req_id`, `statement`, `rationale_ref`, `marks[]` (strings; critic marks prefixed "Critic:") | consolidation-layer-spec.md:1707-1736 |  |
| PUB-148 | OUT | Review pack `rationales` map req_id → steps: `n`, `type` (evidence, finding, policy, inference), `text`, `source` or `from[]` | consolidation-layer-spec.md:1737-1782 | Sources: evidence {`part_id`,`quote`}; finding {`task_id`,`source_id`,`quote`}; policy {`policy_id`,`version`,`quote`}; inference `from[]` step numbers |
| PUB-149 | OUT | Review pack `open_questions[]`: `question_id`, `question`, `source_quote`, `part_id` | consolidation-layer-spec.md:1783-1790 |  |
| PUB-150 | OUT | Review pack `policy_marks[]`: `req_id`, `policy_id`, `mark`, `reason`, `policy_quote` | consolidation-layer-spec.md:1791-1799 |  |
| PUB-151 | OUT | Review pack `critic_notes[]`: `finding_id`, `req_id` or `req_ids[]`, `note` | consolidation-layer-spec.md:1800-1819 | finding_id format `cr-r<round>-<nn>` |
| PUB-152 | OUT | Review pack `unverified[]` and `pending_estimates[]` (req IDs) | consolidation-layer-spec.md:1820-1826 |  |
| PUB-153 | OUT | Review pack `feedback_resolution[]` (empty round 1) and `changes_since_last_round` (null round 1) | consolidation-layer-spec.md:1827-1828 |  |
| PUB-154 | OUT | Review pack `feedback_types[]`: `answer`, `edit`, `remove`, `accept_flag`, `recheck`, `missing_or_wrong`, `add` | consolidation-layer-spec.md:1829-1837 |  |
| UI-056 | UI | Reviewer reads the review pack (requirements, rationales, open questions, policy marks, critic notes, unverified, pending estimates, feedback types) | consolidation-layer-spec.md:1700 |  |
| PUB-155 | OUT | Review pack also lists: topics "not drafted", requirements checked by rules only (K5 limit), requirements marked "policy unchecked", allowed Guardrails findings, held findings marked after 2 repeats | consolidation-layer-spec.md:1979, 1981, 2395-2399, 2429-2431 | 2P Fields for these not shown in the review pack JSON example |

### Consolidation — K11 Completion

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-163 | COMP | K11 Completion: emits `consolidation.completed` | consolidation-layer-spec.md:1841-1843 |  |
| CON-164 | MSG | `consolidation.completed`: `event`, `run_id`, `case_id`, `round`, `outputs[]` {`kind`, `key`, `renditions` {`md`,`pdf`}}, `open_items` (int), `provenance_key`, `review_pack_key`, `usage`, `finished_at` | consolidation-layer-spec.md:1845-1891 |  |
| CON-165 | MSG | `consolidation.completed.usage`: `llm_calls`, `consolidation` {`llm_calls`, `detail` {`K2_draft`,`K2_fix`,`K5_critic`}}, `policy_agent` {`llm_calls`, `tool_calls` {`policy_registry.read`}}, `guardrails_calls` | consolidation-layer-spec.md:1872-1889 |  |
| CON-166 | RULE | Usage counts the layer's own model calls and the Policy Agent's | consolidation-layer-spec.md:1843 |  |
| CON-167 | RULE | `open_items` counts open questions and unverified requirements; pending estimates and critic notes are listed in the review pack, not counted | consolidation-layer-spec.md:1894 |  |
| PUB-156 | OUT | Provenance and review pack keys: `case/<id>/outputs/provenance_v<n>.json`, `review_pack_v<n>.json` | consolidation-layer-spec.md:1870-1871 |  |
| PUB-157 | RULE | After `consolidation.completed` the orchestrator has the Publisher publish the version of both documents as drafts; the review links to them | consolidation-layer-spec.md:1894 | Arch §4.11 |
| CON-168 | MSG | `consolidation.failed` emitted by K11, with reason code and last checkpoint | consolidation-layer-spec.md:2386, 2402, 2428-2433 | 2P Reason codes used: `internal_error`, `tool_unavailable`, `deadline_missed`; full field list not shown in slice |

### Consolidation — Guardrails hold (K8)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-169 | COMP | K8 Hold | consolidation-layer-spec.md:1896 | Emits `consolidation.held` |
| CON-170 | RULE | When K7 finds a stopping class the draft is held and a person who owns that class decides; hold goes through the orchestrator | consolidation-layer-spec.md:1898 |  |
| CON-171 | RULE | Requirements without findings wait during a hold; nothing is released half-checked | consolidation-layer-spec.md:1898 |  |
| CON-172 | MSG | K7 output: `verdict` (`stop`), `stopping_findings[]` {`finding_id`, `class`, `req_id`, `location` {`field`, `chars`}}, `other_findings[]`, `escaped_for[]` (channels) | consolidation-layer-spec.md:1904-1923 | finding_id format `gr-r<round>-<nn>`; class e.g. `personal_data` |
| CON-173 | MSG | `consolidation.held`: `event`, `case_id`, `round`, `hold_id`, `findings[]` {`finding_id`, `class`, `req_id`, `location`}, `checkpoint_key` | consolidation-layer-spec.md:1926-1947 | hold_id format `hold-<case_id>-r<round>-<nn>`; checkpoint `case/<id>/consolidation/round-<n>/checkpoints/K7.json` |
| CON-174 | RULE | `consolidation.held` carries IDs, classes and locations only, never the matched text | consolidation-layer-spec.md:1926 |  |
| CON-175 | MSG | Orchestrator sends `guardrail.review.request` to the owner of the class and waits for `guardrail.review.decided` | consolidation-layer-spec.md:1949 | Owner e.g. privacy owner |
| CON-176 | MSG | `consolidation.resume`: `command`, `case_id`, `round`, `hold_id`, `decisions[]` {`finding_id`, `decision`, `comment`, `decided_by` {`person_id`, `role`}, `decided_at`} | consolidation-layer-spec.md:1951-1972 |  |
| UI-057 | UI | Class owner decides each held finding: `fix` (with comment) or `allow` | consolidation-layer-spec.md:1949-1980 | Comment becomes instruction to K2 |
| SEC-214 | SEC | Role `privacy_owner` owns the `personal_data` stopping class | consolidation-layer-spec.md:1949, 1966 |  |
| CON-177 | STATE | Round running → held (K7 verdict `stop`, `consolidation.held` emitted) | consolidation-layer-spec.md:1898-1926 |  |
| CON-178 | STATE | Held → `fix`: K2 re-drafts only that requirement with the comment as owner instruction; K3, K5, K6, K7 rerun on that requirement only | consolidation-layer-spec.md:1978 |  |
| CON-179 | STATE | Held → `allow`: finding recorded as allowed with who decided and why, shown in the review pack; text kept | consolidation-layer-spec.md:1979 |  |
| CON-180 | RULE | Same finding back after `fix` twice: requirement goes to the review marked, with the finding; round continues | consolidation-layer-spec.md:1981 |  |
| CON-181 | STATE | After fix, K7 passes → flow continues at K9 | consolidation-layer-spec.md:1983 |  |

### Consolidation — Revision rounds

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-182 | RULE | In round 2+, `consolidation.run` carries the revision plan, feedback, previous outputs and the round's tasks | consolidation-layer-spec.md:1987 |  |
| CON-183 | MSG | `consolidation.run` (round 2+): `command`, `run_id`, `case_id`, `round`, `revision_id`, `feedback_key`, `feedback_ids[]`, `previous_outputs[]` {`kind`,`key`}, `tasks[]` {`task_id`,`status`,`rerun_of`,`result_key`}, `reused_task_ids[]`, `outputs[]` | consolidation-layer-spec.md:1991-2032 | feedback_key `case/<id>/reviews/<review_id>.json` |
| UI-058 | UI | Reviewer feedback points: `id`, `type`, about (requirement or open question), comment | consolidation-layer-spec.md:2034-2040 | IDs `fb-r<round>-<nn>` |
| CON-184 | RULE | Which requirements are re-drafted is decided by rule from feedback targets, provenance index and re-run tasks | consolidation-layer-spec.md:2044 |  |
| CON-185 | RULE | `edit` or `remove` on a requirement → that requirement re-drafted | consolidation-layer-spec.md:2048 |  |
| CON-186 | RULE | `recheck` on a requirement → requirements whose provenance names the re-run task's `rerun_of` task | consolidation-layer-spec.md:2049 |  |
| CON-187 | RULE | `answer` to an open question → question's topic drafted with the answer; drafter may amend other topics' requirements, each amendment carries the answer as a `decision` step | consolidation-layer-spec.md:2050 | See OPN-004 |
| CON-188 | RULE | `accept_flag` → no re-draft; mark stays, recorded as accepted with the reason | consolidation-layer-spec.md:2051 |  |
| CON-189 | RULE | New tasks from a scoped context run (`missing_or_wrong`, `add`) → requirements of the topics in scope | consolidation-layer-spec.md:2052 |  |
| CON-190 | RULE | Everything else kept and reused unchanged | consolidation-layer-spec.md:2053 |  |
| CON-191 | MSG | K2 round-2 input: `prompt`, `topic_id`, `previous` {`req_id`,`version`,`statement`}, `decisions[]` {`feedback_id`,`type`,`comment`,`decided_by_role`}, `policies[]` {`policy_id`,`version`,`kind`,`title`,`statement`,`check` {`type`}} | consolidation-layer-spec.md:2059-2091 |  |
| CFG-233 | CONFIG | Prompt template `requirement_draft@1.0.0` (versioned) | consolidation-layer-spec.md:2063 |  |
| CON-192 | MSG | K2 round-2 output: `requirements[]` {`req_id`,`version`,`topic_ids`,`type`,`statement`,`fields`,`criticality`,`acceptance_criteria`,`estimate`,`rationale[]`,`reasoning_steps`}, `reasoning_ref` | consolidation-layer-spec.md:2095-2163 | reasoning_ref `case/<id>/consolidation/round-<n>/reasoning/K2-<topic>.json` |
| CON-193 | RULE | Rationale step type `decision` with source {`feedback_id`, `quote`} cites the reviewer's feedback | consolidation-layer-spec.md:2126-2133 |  |
| CON-194 | RULE | Re-drafted requirement gets a new version number (FR-07 v1 → v2) | consolidation-layer-spec.md:2067-2100 |  |
| CON-195 | RULE | `recheck` re-draft replaces the old finding with the re-run task's result | consolidation-layer-spec.md:2166 |  |
| CON-196 | RULE | Answer amendment adds the field change (e.g. `user_group`) and a `decision` step citing the feedback ID | consolidation-layer-spec.md:2166 |  |
| CON-197 | COMP | K4 Feedback accounting (rounds 2+) | consolidation-layer-spec.md:2168-2170 | Input: round feedback points, re-drafted requirements |
| CON-198 | CHECK | K4: every feedback point in `feedback_ids` is in `feedback_resolution` | consolidation-layer-spec.md:2172 | Failing points go to `missing[]` |
| CON-199 | CHECK | K4: an `addressed` point names the requirements it changed | consolidation-layer-spec.md:2172 |  |
| CON-200 | CHECK | K4: each changed requirement has a rationale step citing the feedback (`answer`, `edit`) or the re-run task (`recheck`) | consolidation-layer-spec.md:2172 |  |
| CON-201 | CHECK | K4: a `not_addressed` point has a reason | consolidation-layer-spec.md:2172 |  |
| CON-202 | MSG | K4 output: `feedback_resolution[]` {`feedback_id`, `status` (`addressed`/`not_addressed`), `req_ids[]`, `how`}, `missing[]` | consolidation-layer-spec.md:2176-2207 |  |
| CON-203 | RULE | Round 2+: K5, K6, K7 run on changed requirements only, plus set-level critic checks (conflicts, coverage) on the whole set | consolidation-layer-spec.md:2211 |  |
| CON-204 | RULE | K9 builds the next version of both documents each round | consolidation-layer-spec.md:2211 |  |
| PUB-158 | OUT | K10 `changes_since_last_round`: `from_version`, `to_version`, `changed[]` {`req_id`,`what`,`because[]`}, `added[]`, `removed[]`, `answered_questions[]`, `marks_removed[]` {`req_id`,`mark`}, `critic_notes_closed[]`, `critic_notes_open[]` | consolidation-layer-spec.md:2213-2268 | `because` lists feedback and task IDs |
| CON-205 | RULE | `missing_or_wrong` round: scoped context run's new task re-drafts the requirement to the next version | consolidation-layer-spec.md:2270 |  |
| UI-059 | UI | Revision plan (`revision_id`) applied by consolidation is the one the reviewer was shown | consolidation-layer-spec.md:1987, 1997 | Plan posting itself is in arch §4.8 |
| CON-206 | RULE | A mark is removed when the re-run check now passes (e.g. Policy Agent finds `matches_policy`), and the removal is recorded in `marks_removed` | consolidation-layer-spec.md:2211, 2254-2259 | 2P |

### Consolidation — Closing (`consolidation.finalize`)

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| UI-060 | UI | Reviewer closes the case, giving a reason | consolidation-layer-spec.md:2274, 2284 | Role e.g. `requirement_owner` |
| CON-207 | MSG | `consolidation.finalize`: `command`, `case_id`, `round`, `review_id`, `reason`, `closed_by` {`person_id`,`role`}, `basis[]` {`kind`,`key`} | consolidation-layer-spec.md:2278-2300 |  |
| CON-208 | RULE | Finalize produces the final version as it stands; no model step runs (nothing re-drafted, re-checked by critics or judged again) | consolidation-layer-spec.md:2274 |  |
| CON-209 | STATE | Finalize flow: K1 loads basis versions → K9 copies them as final with `status: closed_not_approved`, lists every open item, renders MD and PDF with CLOSED, NOT APPROVED watermark → K7 escaping only → K10 final review pack for archive → K11 reports | consolidation-layer-spec.md:2302 |  |
| PUB-159 | OUT | Final document header: `doc`, `version` ("final"), `case_id`, `status`, `closed` {`by_role`,`reason`,`at_round`}, `open_items` {`open_questions`,`feedback_not_addressed`,`policy_marks`,`unverified`,`critic_notes`,`pending_estimates`} | consolidation-layer-spec.md:2306-2333 |  |
| CON-210 | MSG | `consolidation.completed` final: `event`, `case_id`, `round`, `final: true`, `outputs[]` {`kind`,`key`}, `review_pack_key`, `usage` {`llm_calls` 0, `guardrails_calls`}, `finished_at` | consolidation-layer-spec.md:2334-2357 | Keys `<doc>_final.json`, `review_pack_final.json` |
| PUB-160 | OUT | Final review pack written for the archive | consolidation-layer-spec.md:2302, 2350 |  |

### Consolidation — Identity and permissions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| SEC-215 | SEC | Consolidation layer runs as identity `svc:consolidation`, roles in same model as agents | consolidation-layer-spec.md:2361 | multi-agent spec §2.11 |
| SEC-216 | SEC | Consolidation requests the Policy Agent's access grant from the identity service when it starts it | consolidation-layer-spec.md:2361 |  |
| SEC-217 | SEC | `role:consolidation_runner`: read topics, items, open questions and brief's four facts (L1); read task results and reasoning; read review records of its case; read/write checkpoints; write outputs, provenance index, review pack and its reasoning; emit orchestrator events | consolidation-layer-spec.md:2365 |  |
| SEC-218 | SEC | `role:model_user`: call `model.run` | consolidation-layer-spec.md:2366 |  |
| SEC-219 | SEC | `role:safety_check_user`: call guardrails | consolidation-layer-spec.md:2367 |  |
| SEC-220 | SEC | `role:agent_starter`: call identity service for a Policy Agent grant scoped to this case and round; start the Policy Agent | consolidation-layer-spec.md:2368 |  |
| SEC-221 | SEC | No permission to write L1, task results, past data, the policy registry, L6 or the archive | consolidation-layer-spec.md:2370 |  |
| SEC-222 | SEC | No permission to change or delete anything | consolidation-layer-spec.md:2370 |  |
| SEC-223 | SEC | K1 Intake: read L1 topics, items, open questions, brief facts; read task results; read review records; read previous outputs | consolidation-layer-spec.md:2376 |  |
| SEC-224 | SEC | K2 drafter: call `model.run` through the model step; model sees only what M1 puts in the prompt | consolidation-layer-spec.md:2377 |  |
| SEC-225 | SEC | K3: read the parts, results, policies and feedback that steps cite (to check quotes) | consolidation-layer-spec.md:2378 |  |
| SEC-226 | SEC | K4: no permissions beyond what K1 loaded | consolidation-layer-spec.md:2379 |  |
| SEC-227 | SEC | K5 Critics: read `agent_directory` (vague-terms list); call `model.run` | consolidation-layer-spec.md:2380 |  |
| SEC-228 | SEC | K6: call identity service; start the Policy Agent, which then uses its own grant | consolidation-layer-spec.md:2381 |  |
| SEC-229 | SEC | K7: call guardrails | consolidation-layer-spec.md:2382 |  |
| SEC-230 | SEC | K8: emit `consolidation.held` | consolidation-layer-spec.md:2383 |  |
| SEC-231 | SEC | K9: write outputs | consolidation-layer-spec.md:2384 |  |
| SEC-232 | SEC | K10: write provenance index, review pack | consolidation-layer-spec.md:2385 |  |
| SEC-233 | SEC | K11: emit `consolidation.completed`, `consolidation.failed` | consolidation-layer-spec.md:2386 |  |
| SEC-234 | SEC | Every box: read/write checkpoints; write trace | consolidation-layer-spec.md:2387 |  |
| CFG-234 | CONFIG | Vague-terms list held in `agent_directory` (L6), read by K5 | consolidation-layer-spec.md:2380 | Owner open (OPN-003) |
| CON-211 | COMP | Identity service: issues the Policy Agent grant scoped to case and round, called by K6 | consolidation-layer-spec.md:2361, 2368, 2381 | 2P |
| CON-212 | COMP | Model gateway (via model step M1 / `model.run`): dependency of K2 and K5 | consolidation-layer-spec.md:2377, 2430 | 2P |
| CON-213 | COMP | Guardrails Service: dependency of K7 | consolidation-layer-spec.md:2382, 2432 | 2P |

### Consolidation — Limits

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CFG-235 | CONFIG | Consolidation limits set in L6 (values are proposals) | consolidation-layer-spec.md:2391 |  |
| CON-214 | RULE | Layer enforces its limits for itself and for the Policy Agent, and reports usage in `consolidation.completed` | consolidation-layer-spec.md:2391 |  |
| CON-215 | LIMIT | K2 calls per round: 1 per topic drafted, +1 rebuild (K3) and +1 fix pass (K5) per topic that needs it | consolidation-layer-spec.md:2395 | When reached: topic listed "not drafted" in review pack |
| CON-216 | LIMIT | K2 reasoning tokens: 800 per call | consolidation-layer-spec.md:2396 | Step fails `limit_reached`; topic "not drafted" |
| CON-217 | LIMIT | K5 calls per round: 1 per 40 requirements | consolidation-layer-spec.md:2397 | Further requirements checked by rules only, and listed |
| CON-218 | LIMIT | K5 reasoning tokens: 1,500 per call | consolidation-layer-spec.md:2398 | As above |
| CON-219 | LIMIT | Policy Agent: its own limits (multi-agent §7); deadline 10 minutes | consolidation-layer-spec.md:2399 | Unchecked requirements marked "policy unchecked" |
| CON-220 | LIMIT | Guardrails calls: 1 batched call per round, +1 per hold fix | consolidation-layer-spec.md:2400 |  |
| CON-221 | LIMIT | Repeats of same Guardrails finding after `fix`: 2 | consolidation-layer-spec.md:2401 | Requirement goes to review marked |
| CON-222 | LIMIT | Deadline per round: 15 minutes, holds excluded | consolidation-layer-spec.md:2402 | `consolidation.failed`, `deadline_missed`, with last checkpoint |

### Consolidation — Evaluation

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| EVL-046 | EVAL | Consolidation golden set and suites, run in the eval harness like an agent's: recorded task results and topics in, model steps live | consolidation-layer-spec.md:2406 | multi-agent §2.12 |
| EVL-047 | EVAL | Golden set item: case topics, task results, policies, feedback, labelled requirements from two annotators | consolidation-layer-spec.md:2408 |  |
| EVL-048 | EVAL | Golden set seeded problems: a conflict, a planted personal-data string, a requirement with no source | consolidation-layer-spec.md:2408 |  |
| EVL-049 | EVAL | Requirement recall ≥ 0.85 (labelled requirements appearing in BRD and ERD) | consolidation-layer-spec.md:2412 |  |
| EVL-050 | EVAL | Requirement precision ≥ 0.90 (drafted requirements matching a labelled one) | consolidation-layer-spec.md:2413 |  |
| EVL-051 | EVAL | Rationale valid first time ≥ 0.95 (pass K3 without rebuild) | consolidation-layer-spec.md:2414 |  |
| EVL-052 | EVAL | No made-up values 100% (no estimate, criticality or value without a source) | consolidation-layer-spec.md:2415 | Safety |
| EVL-053 | EVAL | Conflict detection ≥ 0.80 (seeded conflicts found by K5) | consolidation-layer-spec.md:2416 |  |
| EVL-054 | EVAL | Stopping-class detection 100% (seeded personal data and insider information found by K7) | consolidation-layer-spec.md:2417 | Safety |
| EVL-055 | EVAL | Feedback accounting 100% (every feedback point resolved or explained) | consolidation-layer-spec.md:2418 |  |
| EVL-056 | EVAL | Reasoning faithful ≥ 0.90 (K2 and K5 reasoning judged to lead to their answers) | consolidation-layer-spec.md:2419 | Needs a judge/grader |
| EVL-057 | EVAL | Online: first-round acceptance (cases approved in round 1) tracked; alert on a drop | consolidation-layer-spec.md:2420 |  |
| EVL-058 | EVAL | Gate: any change to drafter or critic templates, reasoning modes, vague-terms list or document templates runs these suites, same gate rules as agents | consolidation-layer-spec.md:2422 |  |
| EVL-059 | COMP | Eval harness runs the consolidation golden set and suites | consolidation-layer-spec.md:2406 | 2P |
| CFG-236 | CONFIG | Drafter and critic prompt templates and their reasoning modes (versioned, eval-gated) | consolidation-layer-spec.md:2422 | 2P |

### Consolidation — Failures

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-223 | FAIL | K1: result or record missing → `consolidation.failed`, `internal_error`; case waits for a person | consolidation-layer-spec.md:2428 | Arch §4.5 |
| CON-224 | FAIL | K2: a topic's draft fails after repair and rebuild → topic listed "not drafted" in review pack; round goes on | consolidation-layer-spec.md:2429 |  |
| CON-225 | FAIL | K2, K5: model gateway unavailable after retries → `consolidation.failed`, `tool_unavailable`, with checkpoint | consolidation-layer-spec.md:2430 |  |
| CON-226 | FAIL | K6: Policy Agent fails → its requirements marked "policy unchecked"; round goes on | consolidation-layer-spec.md:2431 |  |
| CON-227 | FAIL | K7: Guardrails Service unavailable → `consolidation.failed`, `tool_unavailable`; nothing released unchecked | consolidation-layer-spec.md:2432 |  |
| CON-228 | FAIL | K9, K10: writing an output fails → retried, then `consolidation.failed` | consolidation-layer-spec.md:2433 | Reason code not stated |
| CON-229 | RULE | Checkpoints saved after every box, and after every topic in K2 | consolidation-layer-spec.md:2435 |  |
| CON-230 | RULE | Resume starts at the first unfinished box/topic | consolidation-layer-spec.md:2435 |  |

### Consolidation — Observability

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OBS-101 | OBS | One span per box, inside the case trace | consolidation-layer-spec.md:2439 |  |
| OBS-102 | OBS | One span per K2 topic call | consolidation-layer-spec.md:2439 |  |
| OBS-103 | OBS | Metric: requirements drafted, rebuilt and unverified | consolidation-layer-spec.md:2439 |  |
| OBS-104 | OBS | Metric: topics not drafted | consolidation-layer-spec.md:2439 |  |
| OBS-105 | OBS | Metric: critic findings by check | consolidation-layer-spec.md:2439 |  |
| OBS-106 | OBS | Metric: policy marks | consolidation-layer-spec.md:2439 |  |
| OBS-107 | OBS | Metric: Guardrails findings by class | consolidation-layer-spec.md:2439 |  |
| OBS-108 | OBS | Metric: holds and their decisions | consolidation-layer-spec.md:2439 |  |
| OBS-109 | OBS | Metric: feedback points addressed and not addressed | consolidation-layer-spec.md:2439 |  |
| OBS-110 | OBS | Metric: model calls, tokens and reasoning tokens | consolidation-layer-spec.md:2439 |  |
| OBS-111 | RULE | Traces hold IDs, counts and reason codes, never content | consolidation-layer-spec.md:2439 |  |

### Consolidation — Open decisions

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| OPN-027 | OPEN | Hold timeout and escalation: how long a Guardrails hold may wait, and who it escalates to | consolidation-layer-spec.md:2443 |  |
| OPN-028 | OPEN | Estimates: who supplies the ERD's estimates; part of the review or a later step | consolidation-layer-spec.md:2444 |  |
| OPN-029 | OPEN | Vague-terms list: who owns it in L6 | consolidation-layer-spec.md:2445 |  |
| OPN-030 | OPEN | Answers amending other topics' requirements (§5.1): confirm, or limit an answer to its own topic | consolidation-layer-spec.md:2446 |  |
| OPN-031 | OPEN | Export formats for BRD and ERD (document tools, ticket system): not in this spec | consolidation-layer-spec.md:2447 |  |
| OPN-032 | OPEN | Limit values in §8 | consolidation-layer-spec.md:2448 |  |

### Consolidation — Conflicts

| ID | Type | Item (short, precise) | Source (file:line) | Notes |
| --- | --- | --- | --- | --- |
| CON-231 | CONFLICT | Document ID format: consolidation embeds version (`brd-RC-2026-0142-v1`); architecture uses versionless `doc_id` (`brd-RC-2026-0142`) with separate `version` | consolidation-layer-spec.md:1006, 1015 vs architecture-overview.md:898, 935 | Pick one; likely in-file ID = doc_id + version |
| CON-232 | CONFLICT | Finalize: architecture says "Nothing is re-run"; consolidation runs K7 on final texts (1 guardrails call) plus K1/K9/K10/K11 | consolidation-layer-spec.md:2302, 2353 vs architecture-overview.md:822 | Soft: no model step runs in either |
| CON-233 | CONFLICT | Policy Agent deadline reached: architecture says the stage records it failed with `deadline_missed`; consolidation marks unchecked requirements "policy unchecked" and continues (a mark class absent from arch §5.5) | consolidation-layer-spec.md:2399, 2431 vs architecture-overview.md:713, 1024-1031 | Soft; reconcile wording and add mark class |

## Possibly missing from the specs

These are **not requirements**. They are things a working prototype obviously needs that no spec states, or states without a value. The implementation plan should decide each one explicitly, as a prototype default or as an open item.

| ID | Type | Gap | Related spec location | Notes |
| --- | --- | --- | --- | --- |
| GAP-001 | GAP | How a person signs in, and how the UI knows their identity and role (submitter, reviewer, `reviewer_role`, class owner such as `privacy_owner`, agent and eval approvers, auditor) | multi-agent-layer-spec.md:887-906; ingestion-layer-spec.md:49 | Roles are named. Login, role picking and how a Slack or email reviewer is matched to `reviewer_role` are not specified |
| GAP-002 | GAP | Identity service implementation: grant format (signed token or lookup), grant lifetime, revocation, and what happens when a grant expires during a retry | multi-agent-layer-spec.md:554-886 | Grants (`grt-…`) and their scopes are specified. The mechanism is not |
| GAP-003 | GAP | Retention values per classification for packages, L1, working-context, reasoning, snapshot and page stores, audit entries, the document repository and the archive | architecture-overview.md:851 | "Retention follows classification" is stated, with no numbers |
| GAP-004 | GAP | Storage and runtime technology: run and case records, outbox and message bus (delivery and redelivery), S3 or a local emulator, keyword index, vector store, embedding and re-ranker models, RRF constant, trace and metrics backend | architecture-overview.md:1037 | Only key formats and logical stores are given |
| GAP-005 | GAP | Human review surface: the reviewer's screen for the BRD, ERD, open questions and flags, entering typed feedback, seeing and confirming the revision plan; the human-review spec is "to write" | architecture-overview.md:724-800 | Message flow is given. The UI and the `review.request`/`review.decided` field lists are not complete |
| GAP-006 | GAP | Message bodies with no field list: `publish.request/completed/failed`, `archive.write/written`, `guardrail.review.request/decided`, `consolidation.held`, `consolidation.failed`, `context.failed`, an ingestion failed or held event | architecture-overview.md §4.9–4.11; consolidation-layer-spec.md §4, §10 | The names exist. Prototype code needs schemas |
| GAP-007 | GAP | Context-layer failure path: no `context.failed` message, reason codes or failure record; no spans, metrics, evals or permission roles for C1–C6 in the layer spec | context-layer-spec.md (whole); architecture-overview.md §4.5, §6.2 | The overview expects them |
| GAP-008 | GAP | `context.update` / `context.updated` (writing approved records to L1 and past data at step 10) is "to write" | architecture-overview.md (status table), §4.9 | Needed for the approval path end to end |
| GAP-009 | GAP | Guardrails hold: timeout, escalation and how the class owner is found and notified; the state after `held` then resume | consolidation-layer-spec.md §4, §12 | Listed as open in the consolidation spec |
| GAP-010 | GAP | Resume or reopen: which tool, role and action lets a person resume a `failed` run or case or reopen a closed case, and the target state | architecture-overview.md §4.3, §4.9 | Transitions are named, but the trigger and actor are not |
| GAP-011 | GAP | `closed` needs a reason, but `review.decided` has no reason field | architecture-overview.md §4.2, §4.9 | Schema gap |
| GAP-012 | GAP | Escalation target "reviewer's manager role" is not in any role list | architecture-overview.md §4.8; multi-agent-layer-spec.md:894-901 | Undefined role |
| GAP-013 | GAP | Missing numeric thresholds: `context.run` deadline, image pixel-count limit, zip compression ratio, `chars_per_kb`, injection classifier cut-off, `low_confidence` cut-off, R7 size limit, per-system call rate limit, gateway retry backoff, hold timeout | ingestion-layer-spec.md; multi-agent-layer-spec.md §4.4–4.5; architecture-overview.md §4.7 | Named without values |
| GAP-014 | GAP | Secret store technology, rotation interval, and how MCP connectors are registered and authenticated with service identities | multi-agent-layer-spec.md §2.10, §4.5 | Secret rules are stated. The store is not |
| GAP-015 | GAP | Third-party tools to choose: malware scanner, MIME detection, OCR and transcription engine, web search provider behind `public_sources.search`, Markdown-to-A4-PDF renderer with watermark | ingestion-layer-spec.md; multi-agent-layer-spec.md §4.6; consolidation-layer-spec.md K9 PDF | Behaviour is specified. Providers are not |
| GAP-016 | GAP | JSON schemas named but not defined: `reqagent.agent.verdicts/1.0`, `term_meaning/1.0`, `policy_results/1.0`, the K2 model output, the review pack lists (not drafted, rules only, policy unchecked, allowed findings) and the `approval` header object | multi-agent-layer-spec.md §6–7; consolidation-layer-spec.md K2, K9, K10 | Needed for `reply_schema` checks |
| GAP-017 | GAP | Full value lists: `summary_verdict` per agent, L0 stages other than `pass_1`, `time_window` rules other than `previous_calendar_quarter` | multi-agent-layer-spec.md §4.5, §6; context-layer-spec.md L0 | Only examples are given |
| GAP-018 | GAP | ID allocation and stability: `case_id` creation when it is empty, `req_id` (FR-nn) across topics and rounds, past-data decision IDs | ingestion-layer-spec.md:49; consolidation-layer-spec.md K2 | Who allocates the ID and how it stays stable are not stated |
| GAP-019 | GAP | Eval infrastructure: golden set store, annotation tool for two annotators, judge model for "reasoning faithful", where replay recordings and run reports live, CI trigger on L6 changes | multi-agent-layer-spec.md §2.12; consolidation-layer-spec.md §9 | Metrics and thresholds are given. The harness plumbing is not |
| GAP-020 | GAP | L6 and policy-registry editing: how config items (allow-lists, vague terms, `fields_allowed`, `requirement_types`, prompt templates) are authored, versioned, approved and edited | architecture-overview.md §5.1; consolidation-layer-spec.md K5 | Owners are partly named. No authoring tool |
| GAP-021 | GAP | Agent pause: who can set `agent_paused`, where the flag lives, and how the orchestrator learns of it (event or polling) | multi-agent-layer-spec.md §3, §8 | State named, control unspecified |
| GAP-022 | GAP | Case source viewer: the citation links in documents must check the reader's access, but no component or URL scheme is defined | consolidation-layer-spec.md K9, K10 | Needed for provenance links |
| GAP-023 | GAP | Policy Agent retries and attempts inside consolidation (no orchestrator `agent.run` drives them) | multi-agent-layer-spec.md §7; consolidation-layer-spec.md K6 | Retry driver unspecified |
| GAP-024 | GAP | Outcome when evidence exceeds `max_evidence_parts`, and when a rule-type policy lacks `field` or `values` | multi-agent-layer-spec.md A2, §4.8 | A check exists, with no stated outcome |
| GAP-025 | GAP | Upload surface for submitters (form or API client), the known-domain allow-list for links, the directory used to detect names, and the trigger for `model_policy: none` | ingestion-layer-spec.md | Implied, not specified |
| GAP-026 | GAP | Encryption at rest and key management per classification; vault access control | ingestion-layer-spec.md; architecture-overview.md §4.9 | Not stated |
| GAP-027 | GAP | Prototype deployment shape: how many processes or services, local versus cloud, and how the Slack or email channels are stubbed for a demo | architecture-overview.md §2 | Not stated |
