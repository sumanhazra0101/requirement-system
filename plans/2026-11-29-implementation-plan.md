# Implementation Plan: Enterprise Requirement Analysis Agent (prototype)

> **Supersedes** `plans/2026-11-29-prototype-plan.md` (the outline) and `plans/2026-11-27-prototype-plan.md` (the earlier architecture).
> **Traced against** [docs/prototype-requirements-inventory.md](../docs/prototype-requirements-inventory.md): 2,688 requirement rows in 134 sections, plus 27 gaps. Appendix A maps every inventory section to the tasks that implement it; Appendix B maps every component row; Appendix C checks the plan against the inventory.
> **Specs:** [architecture overview](../docs/architecture-overview.md), [ingestion](../docs/ingestion-layer-spec.md), [context](../docs/context-layer-spec.md), [multi-agent](../docs/multi-agent-layer-spec.md), [consolidation](../docs/consolidation-layer-spec.md). **Technology:** [prototype-technology-selection.md](../docs/prototype-technology-selection.md). Where this plan and a spec disagree, the spec wins, except where section 1 records a decision.
> **Format:** no code. Each task gives files, interfaces (names, fields, types), the tests to write first (name and what each asserts), the command to run, the expected result and the commit. Steps use checkboxes.

**Goal:** a working prototype of the whole architecture on one 8 GB M2. It runs the dataset case RC-2026-0142, and any new package, end to end: from upload to the approved BRD and ERD. A React UI shows every component of the flow diagram live, with its inputs, outputs, checks and traces.

**Architecture:**
- One Python backend holds everything server-side:
  - FastAPI;
  - the LangGraph orchestrator, with one thread per case and a Postgres checkpointer;
  - the four layers and all shared services.
- **PostgreSQL 18 with pgvector is the only persistence layer**: records, memories, both search indexes (full-text and vector), checkpoints, events, the registry, the inbox and the audit log. Large files stay on disk, named by SHA-256, with their metadata in Postgres. There is no SQLite.
- Every prompt is a DSPy module, and every component writes a step record and an OpenTelemetry span.
- A React app reads the backend over JSON and server-sent events.
- Two small helper processes run beside it: a mock MCP ticket system and a fixture web server. Postgres, the **OpenTelemetry Collector** and **Jaeger** run in Docker from one compose file. LangGraph is used as a **library only**: no LangGraph Server, Studio or LangSmith.
- The LLM is the Gemini API free tier, with Groq as the fallback. **OpenTelemetry collects every trace** (pipeline, LangGraph and DSPy spans) through the Collector into Jaeger; the UI shows them. The live flow diagram is driven by the orchestrator's events in Postgres.

**Tech stack:**
- Backend: Python 3.12, uv, LangGraph 1.2 with langgraph-checkpoint-postgres 3.2, DSPy 3.5, FastAPI 0.165.
- Storage: PostgreSQL 18.7 with pgvector 0.8.7 (HNSW) and built-in full-text search, through psycopg 3 and pgvector-python; files on disk. Ollama serves Qwen3-Embedding-0.6B.
- Containers: Docker Compose with Postgres (`pgvector/pgvector:0.8.7-pg18`) the OpenTelemetry Collector Contrib 0.166 and Jaeger 2.23 (Badger storage).
- Ingestion: whisper.cpp, sherpa-onnx, Tesseract, pypdf with pdfplumber, python-docx, openpyxl, python-pptx, oletools.
- Guardrails: Presidio and the deberta injection classifier.
- Services: the MCP Python SDK, cedarpy, PyJWT, keyring, cryptography.
- Observability: OpenTelemetry SDK 1.45, openinference-instrumentation-langchain (LangGraph) and openinference-instrumentation-dspy, OpenTelemetry Collector, Jaeger.
- Output: Jinja2, markdown-it-py and WeasyPrint.
- UI: React 19, Vite, React Router, TanStack Query, openapi-typescript (types generated from the backend's schemas), React Flow, react-markdown, react-json-view-lite, Recharts. Tests: pytest, Vitest and Playwright.

## Global constraints

- Runs on macOS 14, Apple M2, 8 GB. Peak memory stays below about 7.5 GB (technology selection §12). Local models load one at a time and unload after their step.
- Everything runs locally except the LLM API (Gemini free tier, with the Groq free plan as fallback).
- One persistence layer: PostgreSQL. No SQLite, and no other database.
- Every prompt is a DSPy module with a typed signature, and its template version lives in L6. No prompt text exists outside L6 and the DSPy signatures.
- **Schema first:** every component's input and output schema is defined from its spec file and checked against that spec's worked examples (174 in all) before the component is built.
- **Order:** the orchestrator first, proved against the master architecture (Gate G1). Then the `Agent` and `Capability` interfaces (Gate GA), which every agent and capability extends. Then each layer, stitched in behind the same port, with the conformance suite kept green.
- The orchestrator is code only: no node lets a model choose the next step. Graph state holds IDs, statuses, counters and keys, never content.
- Traces, metrics and logs carry IDs, counts, statuses, reason codes and durations, never content. Content lives only in step records, Postgres tables, files and documents.
- No secrets in git. Keys live in the macOS Keychain (keyring). `.env` holds settings that aren't secret, and `.env.example` lists every variable.
- Every rule a spec says is "checked by code" is a function with a test.
- The committed sample run must replay offline with `--replay`, with zero API calls.
- Only invented data goes through the free Gemini tier. The README says so.
- Python 3.12 is pinned. Node 24 and pnpm are used for the UI only.
- Assignment bound: the assignment suggests 4–6 hours. This plan is the full build, which is several days. Phases 0–11 and 13.1–13.6 make a complete end-to-end prototype; the remaining UI screens and the evals deepen it.

---

## 1. Decisions this plan makes (proposed; confirm before coding)

### 1.1 Spec conflicts found by the inventory

The inventory found 41 conflict rows, about 34 of them distinct. Each conflict gets one ruling here. When this plan is approved, the specs will be updated to match.

| # | Inventory rows | Conflict | Ruling for the prototype |
| --- | --- | --- | --- |
| D1 | ORC-173 | Run record per case or per run | One **run record per run** plus one **case record** (master §4.3) |
| D2 | ORC-174, CTX-247 | Open questions in `context.completed`: IDs or full objects | **IDs only** (`open_question_ids`); the questions stay in L1; consolidation reads them from L1 |
| D3 | ORC-175, CON-159 | Rationale check failure: mark directly or rebuild once | **K3's rule**: every failing requirement goes back to K2 once; then only passing steps are kept and the requirement is marked unverified |
| D4 | ORC-434 | Closed status spelling | Enum `closed_not_approved`; shown as "Closed, not approved" |
| D5 | OBS-067, AGT-304 | Span end statuses | One enum for all spans: `ok`, `not_found`, `failed`, `cancelled`, `skipped`, `repeated` |
| D6 | OBS-068, ING-362 | Who sets `package_id` | The **client** may set it (a resend is a retry); if it is empty, the **Gateway** allocates one |
| D7 | OBS-069, ING-363, CTX-254 | Who sets `case_id` | Optional on submission; if empty, the **Gateway** allocates `RC-YYYY-NNNN` before staging; C1 calls `get_case` to decide whether the case exists |
| D8 | ORC-435 | C5 once per case or per run | **Per run**, under the per-case organise lock (master §4.6) |
| D9 | ING-364 | Event for a fully rejected package | **No `package.ingested`**: rejection report and audit entry only; the orchestrator opens no run |
| D10 | CTX-248 | C4 coverage failure | Retry the window once; then the context step fails with `invalid_reply` and a checkpoint. No person is asked during the context layer |
| D11 | CTX-249 | When a waiting task is released | When every dependency is **settled**; a failed dependency makes the task `failed` with `dependency_failed` |
| D12 | CTX-250, CTX-251 | `attempt` and `deadline` on context commands | **Every command** carries `attempt` and `deadline`, including `context.run` and `context.revise` |
| D13 | CTX-252 | Who owns task attempts and `sent_at` | The **orchestrator**, in the run record; the L1 task holds its definition and status only |
| D14 | CTX-253, AGT-308 | `policies[]` on every task | Every `agent_task` has `policies[]` (it may be empty); T9 gets POL-SEC-017 when the policy index matches |
| D15 | AGT-127 | Reading another task's result | Allowed only for `result_key`s named in the task's `depends_on` or `related_to`; the grant lists those keys; read through `case_reader` |
| D16 | AGT-128, AGT-306 | Meaning of `invalid_reply` | "The reply failed the A7 checks after repair"; this includes the schema, quotes, coverage and reasoning checks |
| D17 | AGT-305 | `guardrail_blocked` on input checks | Raised for **any** Guardrails stop, on input (T6, W6) or output |
| D18 | AGT-307 | Who holds the Policy Agent's deadline | The **consolidation layer** (K6) |
| D19 | SEC-181 | Policy Agent grant scope | Case **and round**; task ID `policy-<case_id>-r<n>` |
| D20 | SEC-182 | A7 reads snapshots and pages | Add `read snapshots` to `role:live_system_reader` and `read pages` to `role:web_reader`, for the agent's own task only |
| D21 | SEC-183 | Binding of `live_system.read` | Bound to **T3 and T4** in the grant |
| D22 | AGT-169 | Where a `needs_human` question lives | In the **result document**; `agent.completed` carries the status only |
| D23 | AGT-170 | Who judges text policies | The **Policy Agent** only |
| D24 | CAP-182 | `policy_registry.read` record | Returns the full record, including `exception` and `effective_from` |
| D25 | AGT-309 | `policy_flags` fields | `req_id`, `policy_id`, `mark`, `reason` everywhere |
| D26 | CON-155 | Consolidation reading L6 | Consolidation has **read-only L6 access** for vague terms, templates and reasoning modes |
| D27 | CON-156 | Which draft K6 reads | K6 reads `case/<id>/work/draft_requirements_r<n>.json`, the K2–K5 output, before K9 builds documents; `draft_key` points to it |
| D28 | CON-157 | Requirements the Policy Agent checks | Every requirement that `policy_scope` puts in scope; the usage example will be corrected |
| D29 | CON-158 | Field names between K2 and the Policy Agent | `statement` → `text`; `product_area` comes from the topic; `evidence_part_ids` comes from the rationale's evidence steps |
| D30 | CON-231 | Document ID with or without version | `doc_id` has no version (`brd-RC-2026-0142`) plus a separate `version`; file names are `brd_v<n>.*` |
| D31 | CON-232 | Finalize re-runs | No model step runs at finalize; K7 runs on the final texts and K1, K9, K10, K11 rebuild |
| D32 | CON-233 | Policy Agent deadline reached | Usage records `deadline_missed`; requirements not checked get the new mark class `policy_unchecked`; consolidation continues |

### 1.2 Gaps: what the prototype does

| Gap | Prototype decision | Task |
| --- | --- | --- |
| GAP-001 sign-in and roles | Demo sign-in: pick a user from `config/people.yaml`. Each user has roles (submitter, `requirement_owner`, `privacy_owner`, `security_owner`, `agent_owner`, `l6_maintainer`, `access_admin`, `policy_owner`, `eval_annotator`, `platform_admin`, `auditor`) and gets a session cookie. A channel reviewer is matched by user ID. SSO is out of scope | 12.1, 13.1 |
| GAP-002 grant mechanism | PyJWT EdDSA token; `exp` = task deadline; `jti` stored in a `grants` table; a revocation table; a retry gets a new grant | 4.2 |
| GAP-003 retention | `config/l6/retention.yaml`, values per classification. Proposed: L0 deleted at run end; packages, snapshots and pages 180 days; audit log 1 year; repository and archive kept. `reqagent clean --expired` applies them | 0.3, 16.3 |
| GAP-004 storage and runtime | As in the technology selection | all |
| GAP-005 review surface | Review screen (13.6); full field lists for `review.request` and `review.decided` (1.2) | O.0, 11.0, 11.2, 13.6 |
| GAP-006 missing message bodies | Defined as models: `publish.*`, `archive.*`, `guardrail.review.*`, `consolidation.held`, `consolidation.failed`, `context.failed`, `package.rejected` | O.0 |
| GAP-007 context failures, spans, roles | `context.failed` with reason codes and checkpoint; spans and metrics per C box; service identity `svc:context` with its roles | 7.9 |
| GAP-008 `context.update` / `context.updated` | Writes the approved requirements, decisions and answers to L1 and past data, then re-indexes | 7.8 |
| GAP-009 hold timeout and owner | Owner role from `stopping_classes` in L6, notified in their inbox; timeout 24 h (L6); then escalate to `platform_admin`; after `allow` or `fix`, consolidation resumes at K7 | 10.7, 11.3 |
| GAP-010 resume and reopen | `platform_admin` can **resume** a failed run or case from its checkpoint (UI and CLI). A closed case can be **reopened** by a `requirement_owner`, as the master §4.9 says: it goes back to `collecting` as a new version | O.10, O.13, 13.2 |
| GAP-011 close reason | `review.decided` gains `close_reason` (required when the decision is `closed`) | O.0 |
| GAP-012 "reviewer's manager" | Replaced by `requirement_owner` | O.0 |
| GAP-013 thresholds without values | Proposed values in `config/l6/limits.yaml`: `context.run` deadline 15 min; image 40 megapixels; zip ratio 100:1; `chars_per_kb` per type (text 900, pdf 400); injection cut-off 0.90; `low_confidence` 0.60; R7 8 results or 6,000 tokens; 5 calls/s per system; backoff 1 s, 2 s, 4 s; hold 24 h | 0.3 |
| GAP-014 secret store, connectors | keyring for secrets; MCP servers registered in `config/l6/connectors.yaml` with a service identity each; no rotation in the prototype | 4.1, 4.5 |
| GAP-015 third-party tools | As in the technology selection. The malware scanner is optional; when it is off, each file is marked `not_scanned` | 6.2 |
| GAP-016 named but undefined schemas | Defined in `schemas/` as JSON Schema: `reqagent.agent.verdicts/1.0`, `term_meaning/1.0`, `policy_results/1.0`, K2 output, review-pack lists, the `approval` header | A.1, 10.0 |
| GAP-017 value lists | Defined: `summary_verdict` per agent, L0 stages (`plan`, `pass_1`, `pass_1_checked`, `pass_2`, `done`), and `time_window` rules (`previous_calendar_quarter`, `current_quarter`, `last_n_days`, `explicit_range`, `as_of_date`) | 1.3, A.1 |
| GAP-018 ID allocation | `case_id`: a Postgres sequence. `req_id` (`FR-nn`, `NFR-nn`): allocated by K2 in topic order and carried across rounds by a `req_map` keyed on `topic_id` and claim. Decision IDs: `DEC-<case>-nn` | 1.1, 10.2 |
| GAP-019 eval plumbing | Golden sets as JSONL in `evals/golden/`; an annotation screen for two annotators, stored in Postgres; judge model `gemini-3.8-flash`; recordings in `var/recordings/`; reports in `var/eval-reports/` and Postgres; `reqagent eval --changed` runs when L6 changes | 15.x |
| GAP-020 editing L6 and policies | Config screen: an `l6_maintainer` (or `policy_owner`) proposes a change, a second person with the same role approves, and the YAML is then written with a new version. Every approved change runs the affected eval suites | 0.3, 12.2, 13.11 |
| GAP-021 agent pause | `agent_paused` flag in the agent registry table. `agent_owner` or `platform_admin` sets it. The orchestrator checks it at send time and leaves the task `waiting` with reason `agent_paused` | A.4, O.14 |
| GAP-022 case source viewer | Route `/cases/{case_id}/parts/{part_id}`; the API checks the reader's role before returning content | 10.10, 12.2 |
| GAP-023 Policy Agent retries | Driven by K6 with attempts from L6 (3) | 9.6 |
| GAP-024 too much evidence; incomplete rule policy | C6 keeps the top `max_evidence_parts` by rank and records `evidence_truncated`. The registry loader rejects a rule-type policy without `field` or `values` | 7.6, 0.3 |
| GAP-025 upload surface, domains, name directory, `model_policy: none` | Upload screen and API; known domains and the name directory in L6; `model_policy: none` when classification is `restricted` | 6.1, 13.12 |
| GAP-026 encryption | Token vault encrypted with a Fernet key held in the Keychain; other stores rely on FileVault | 3.7 |
| GAP-027 deployment shape | Section 2 | 2 |

### 1.3 Earlier open decisions, with the default the prototype uses

| Decision | Default |
| --- | --- |
| B2: whose access reads tickets | Project allow-list in L6 (`connectors.yaml`): the Live System Verifier may read only projects listed for the case's account |
| B6: where review decisions are made | In the UI review screen, under the signed-in identity. Channel messages only notify and link to it |
| M8: may the submitter approve their own case | **No**: separation of duties, checked by the review service |
| M15: must the reviewer confirm the revision plan | **Yes**: the plan is shown and must be confirmed before it runs (setting in L6) |

---

## 2. Runtime shape (what runs where)

| Process | Started by | Port | Holds |
| --- | --- | --- | --- |
| Postgres | `docker compose up -d` | 5432 | Database `reqagent` (schemas `app` and `langgraph`) and `reqagent_test` |
| OpenTelemetry Collector | `docker compose up -d` | 4317, 4318 | Receives OTLP from the backend; memory limiter, batch, redaction; disk-backed queue to Jaeger |
| Jaeger | `docker compose up -d` | 16686 | Trace store (Badger on a volume) and trace UI; query API for our Observability screen |
| Backend | `uv run reqagent serve` | 8000 | FastAPI, the LangGraph runner (asyncio tasks in the same process), every layer and service |
| Mock ticket system | spawned by the backend over stdio (MCP) | — | `dataset/mock_systems/tickets.json`, read-only tools |
| Fixture web | spawned by the backend (`python -m http.server` on `dataset/fixture_web/`) | 8765 | Allow-listed public pages for the External Research Agent |
| Ollama | user (`ollama serve`) | 11434 | Qwen3-Embedding-0.6B (and `qwen3.5:2b` as the offline last resort) |
| UI | `pnpm --dir ui dev` | 5173 | React app; calls `/api` on 8000 through Vite's proxy |

**Files under `var/` (git-ignored):**

| File or folder | Contents |
| --- | --- |
| `var/objects/` | File store (metadata in Postgres): `staging/`, `packages/`, `quarantine/`, `security/`, `case/<case_id>/{work,snapshots,pages,outputs}/` |
| `var/repository/` | Document repository |
| `var/archive/` | Case archive |
| `var/recordings/` | Model call recordings for replay |
| `var/eval-reports/` | Eval reports |

---

## 3. Repository layout

```
pyproject.toml            Python 3.12, dependencies, console script `reqagent`, pytest config
docker-compose.yml        Postgres 18 + pgvector, OpenTelemetry Collector Contrib, Jaeger v2 (Badger); volumes; healthchecks
otel/collector.yaml       Collector pipeline: OTLP in, memory_limiter, redaction (attribute allow-list), batch, OTLP out to Jaeger with a file_storage queue
jaeger/config.yaml        Jaeger v2 with Badger storage and a retention TTL
.env.example              every setting; secrets named but empty (stored with `reqagent secrets set`)
.gitignore                .env, var/, venv/, .venv/, node_modules/, ui/dist/
README.md
config/
  people.yaml             demo users and their roles (GAP-001)
  l6/
    playbook.yaml         brief template, topics, requirement types
    needs.yaml            need catalogue: need -> agent
    glossary.yaml         known terms
    signals.yaml          signal and filler rules for C3
    windows.yaml          C3 window sizes
    templates/            one YAML per prompt template (name@version: signature, instructions, reasoning mode, budget)
    agents/               one YAML per agent definition and version
    limits.yaml           case, task, agent and tool-call limits, deadlines, thresholds (GAP-013)
    feedback_types.yaml   typed feedback -> revision plan action
    stopping_classes.yaml Guardrails classes -> owner role, timeout
    channels.yaml         review and notification channels
    allow_lists.yaml      web domains, file types, known link domains
    connectors.yaml       MCP servers, service identities, project allow-lists
    vague_terms.yaml      K5 vague-term list
    retention.yaml        retention per classification (GAP-003)
    models.yaml           model per step, provider order, model policy
  policies/               policy registry: one YAML per policy and version (POL-SEC-017, POL-COM-004, ...)
  cedar/                  permission policies (roles, bindings) for cedarpy
schemas/                  JSON Schemas named in the specs (GAP-016)
dataset/                  section 11.1 of this plan
evals/golden/             golden sets (JSONL)
src/reqagent/
  core/                   ids.py, keys.py, envelope.py, messages/ (one module per layer), enums.py, errors.py, settings.py, clock.py
  config/                 loaders and validation for L6, policies, people; versioning; change requests
  stores/                 db.py (pool, migrations), migrations/ (numbered SQL files), objects.py, l0.py, l1.py, past_data.py, indexes.py, vault.py,
                          records.py (cases, runs, tasks), step_io.py, events.py, registry.py (agents), inbox.py, audit.py
  observability/          tracing.py (SDK, OTLP exporter, instrumentors), masking.py, jaeger_read.py, signals.py
  identity/               grants.py, permissions.py, service_identities.py
  gateways/               model_gateway.py, recorder.py, tool_gateway.py, mcp_client.py
  guardrails/             service.py, pii.py, injection.py, hidden_content.py, classes.py
  orchestrator/           graph.py (master graph), nodes/ (one module per flow step group), state.py, limits.py,
                          revision.py, failures.py, locks.py, runner.py (thread per case)
  ingestion/              sources/ (upload, folder, email, crm, drive), gateway.py, staging.py, adapters/ (registry +
                          one module per adapter), to_buffer.py, llm_content.py, coverage.py, package_store.py, reject.py, layer.py
  context/                c1_loader.py, c2_warmup.py, c3_prepare.py, c4_extract.py, c5_organise.py, c6_tasks.py,
                          revise.py, update.py, brain/ (DSPy signatures and modules), layer.py
  capabilities/           model_step/ (m1..m5), rules/ (one module per op), retrieval/ (r1..r7), live_system/ (t1..t7),
                          web/ (w1..w7), policy_read.py, registry.py (capability call names -> implementations)
  agents/                 shell/ (a1..a9), definitions.py, plans.py, precedent.py, live_verifier.py, research.py, policy.py
  consolidation/          k1_intake.py ... k11_completion.py, finalize.py, render/ (json, md, pdf, templates/), layer.py
  review/                 service.py, channels.py, scripted.py, plan_preview.py
  publishing/             publisher.py, repository.py, archive.py
  evals/                  harness.py, suites.py, graders.py, golden.py, reports.py, annotations.py
  api/                    app.py, auth.py, sse.py, routes/ (one module per screen group)
  cli.py
mock_servers/
  tickets_mcp.py          MCP ticket server
ui/                       React app (section 13)
tests/                    mirrors src/; tests/e2e/ for the full case; ui tests live in ui/
outputs/                  committed sample run
docs/                     specs and notes
```

---

## 4. Shared conventions

| Convention | Rule |
| --- | --- |
| IDs | `case_id` `RC-YYYY-NNNN`; `package_id` `pkg-NNNN`; `run_id` `run-<case>-NN`; `task_id` `task-<case>-<agent>-NNNN`; `part_id` `part-NNNN`; `round` integer from 1; `trace_id` 32 hex characters, one per case; `grant_id` `grt-<uuid>`; `doc_id` `brd-<case>` or `erd-<case>` |
| Keys | Object keys as in the specs (`case/<case_id>/outputs/brd_v1.json`). `keys.py` builds every key; no key string is written anywhere else |
| Envelope | `message_id`, `type`, `case_id`, `run_id`, `trace_id`, `sent_at`, `sender`, `attempt`, `deadline` (commands), `body` |
| Step record | Every component call writes one row to `step_io`: `step_io_id`, `case_id`, `run_id`, `round`, `component` (node ID from section 5), `span_id`, `input_json`, `output_json`, `checks_json`, `reasoning_json` (structured mode only), `status`, `started_at`, `ended_at`. Local only; read through the API with a role check |
| Span | Name = node ID from section 5 (for example `ingestion.gateway`, `cap.retrieval.r3`). Attributes: `case_id`, `run_id`, `task_id`, `round`, `component`, `status` (D5 enum), `reason_code`, counts, `duration_ms`. A masking processor strips any attribute not on the allow-list |
| Idempotency | Every node's side effect uses the key `<case_id>:<run_id>:<task_id or step>:<attempt>`; writes are `INSERT ... ON CONFLICT DO NOTHING` |
| Time | One `clock.py`, so tests can freeze time |
| Errors | `ReasonCodeError(reason_code, detail, checkpoint)`; one reason-code enum (1.3) |
| Tests | pytest; one test module per source module; tests use the database `reqagent_test` on the compose Postgres, each test inside a transaction that is rolled back (LangGraph tests use a fresh schema per test); model calls in tests use the recorder in replay mode with committed recordings under `tests/recordings/`; no test calls a live API unless marked `live` |

---

## 5. Flow-diagram node catalogue (what the UI draws)

Every box in the specs' diagrams is a node. Its node ID is also its span name and its `step_io.component` value. The UI draws them with React Flow, coloured by status from the orchestrator's events and step records in Postgres. Group nodes expand to show their children.

| Group | Node IDs |
| --- | --- |
| Requirement Sources | `sources.upload`, `sources.folder`, `sources.email`, `sources.crm`, `sources.drive` |
| Ingestion | `ingestion.gateway`, `ingestion.staging`, `ingestion.adapter.text`, `.pdf`, `.office`, `.email`, `.chat`, `.audio`, `.video`, `.image`, `.zip`, `ingestion.to_buffer`, `ingestion.guardrails`, `ingestion.quarantine`, `ingestion.security_store`, `ingestion.vault`, `ingestion.package_store`, `ingestion.reject` |
| Orchestrator | `orchestrator` (children: `orchestrator.run_record`, `orchestrator.case_record`, `orchestrator.limits`, `orchestrator.revision_plan`, `orchestrator.organise_lock`) |
| Context | `context.c1` … `context.c6`, `memory.l0`, `memory.l1`, `memory.l6`, `memory.past_data`, `memory.policy_registry` |
| Agents | `agent.precedent` (children `agent.precedent.s1`–`s5` and shell `agent.precedent.a1`–`a9`), `agent.live_system_verifier` (`s1`–`s3`), `agent.external_research` (`s1`–`s7`) |
| Capabilities | `cap.model.m1`–`m5`, `cap.retrieval.r1`–`r7` (with `index.case` and `index.past_data`), `cap.live.t1`–`t7`, `cap.web.w1`–`w7`, `cap.policy_read`, `cap.rules.<op>` |
| Shared services | `svc.model_gateway`, `svc.tool_gateway`, `svc.identity`, `svc.guardrails`, `svc.secrets`, `ext.ticket_system`, `ext.public_web` |
| Consolidation | `consolidation.k1` … `consolidation.k11`, `agent.policy` (`s1`–`s6`) |
| Review and publishing | `review.channel`, `review.human`, `guardrail.owner`, `svc.publisher`, `store.repository`, `store.archive`, `case_source_viewer` |
| Observability | `obs.collector`, `obs.jaeger` (shown in the Observability screen, not on the diagram) |

---

## 6. Data model (PostgreSQL 18, database `reqagent`, schema `app`)

LangGraph's checkpoint tables live in schema `langgraph`. Traces are not in Postgres; they are in Jaeger.

| Table | Purpose |
| --- | --- |
| `cases`, `runs`, `tasks`, `rounds` | Case record, run records, task states and attempts, review rounds (D1, D13) |
| `events` | Every message, in the order it was emitted (`bigserial` sequence); an insert trigger sends `NOTIFY case_events`, which feeds the SSE stream |
| `step_io` | Input, output, checks and reasoning per component call (section 4) |
| `grants`, `revoked_grants` | Access grants (GAP-002) |
| `people`, `sessions` | Demo users and sessions (GAP-001) |
| `l0_windows`, `l0_items`, `l0_progress` | L0 working memory |
| `l1_parts` (with `tsv tsvector` generated column + GIN index, and `embedding vector(1024)` + HNSW index), `l1_brief`, `l1_topics`, `l1_tasks`, `l1_open_questions`, `l1_results`, `l1_feedback` | L1 case memory |
| `past_requirements`, `past_decisions`, `past_answers` | Past data (L2), each with `tsv` + GIN and `embedding vector(1024)` + HNSW |
| `chunks_case`, `chunks_past` | Splits of long records, each with `tsv` and `embedding`; these are the case index and the past data index |
| `vault_tokens` | Encrypted token vault |
| `agent_registry` | Agent definitions by version, status, `agent_paused` |
| `config_changes` | Proposed and approved L6 and policy changes |
| `inbox` | Notifications per person (review requests, holds, escalations) |
| `reviews`, `review_feedback`, `holds` | Review rounds, typed feedback items, Guardrails holds |
| `documents`, `document_versions` | Repository index |
| `archive_index` | Archived cases |
| `audit` | Audit log (who did what, when, on which ID) |
| `objects` | Metadata of every file on disk: key, SHA-256, size, type, area, write-once flag |
| `recordings` | Index of model-call recordings |
| `eval_runs`, `eval_items`, `annotations` | Evals and human annotation |

---

## 7. How every task is done

Each task below lists its **files**, its **interfaces** (what it produces for later tasks and what it uses), the **inventory sections it covers**, and its **tests**. Every task is **schema first** and test-driven (RED, GREEN, REFACTOR). Before any component is built, its input and output schemas exist: they are defined from its `*spec.md` file in that layer's schema task (O.0, A.1, 6.0, 7.0, 10.0, 11.0, 12.0) and checked against the spec's worked examples. Then the task follows the same five steps:

1. Write the listed tests.
2. Run them and see them fail: `uv run pytest <test path> -q` gives errors or failures.
3. Implement the smallest code that passes them, keeping to the interfaces given.
4. Run them again and see them pass: `uv run pytest <test path> -q` gives `N passed`, where N is the number of tests listed. Then run the full suite, `uv run pytest -q`, to check nothing else broke.
5. Commit with the message given.

UI tasks use the same steps with `pnpm --dir ui test` (Vitest) instead.

Every test that proves a spec item carries `@pytest.mark.spec("<master section or inventory ID>")`, so `reqagent conformance --report` can show which spec items are proved and which aren't.

## 8. Build order and gates

The orchestrator is built first and proved against the master architecture with fakes for every layer. Then each layer is built and **stitched in**, replacing its fake, and the same conformance suite must still pass.

| Stage | Tasks | Ends with |
| --- | --- | --- |
| 1. Foundations | 0.1–0.4, 1.1–1.3, 3.1, 3.3, 4.1 | Envelope and schema registry, Postgres records, tracing |
| 2. **Orchestrator** | **O.0 schemas**, then O.1–O.15 | **Gate G1 (O.16)**: every arrow of the master diagram, every state transition and every §4.4 rule proved with fakes |
| 3. **Agent interface** | **A.1 schemas**, then A.2–A.4 | **Gate GA (A.5)**: the `Agent` and `Capability` interfaces behind the orchestrator, G1 still green |
| 4. Shared pieces | 2.1–2.2, 3.2, 3.6, 3.7, 4.2–4.6 | Dataset, file store, registry, vault, identity, gateways, Guardrails |
| 5. Ingestion | **6.0 schemas**, then 6.1–6.8 | **Stitch S1 (6.9)** |
| 6. Context | **7.0 schemas**, then 3.4, 3.5, 7.1–7.9 | **Stitch S2 (7.10)** |
| 7. Capabilities and agents | 8.2–8.7 (implement `Capability`), 9.3–9.7 (extend `Agent`) | **Stitch S3 (9.8)** |
| 8. Consolidation | **10.0 schemas**, then 10.1–10.11 | **Stitch S4 (10.12)** |
| 9. Publishing and review | **11.0 schemas**, then 11.1–11.4 | **Stitch S5 (11.5)** |
| 10. API and UI | **12.0 schemas**, then 12.1–12.3, 13.1–13.12 | **Stitch S6 (13.13)** |
| 11. End to end, evals, submission | 14.1–14.3, 15.1–15.2, 16.1–16.3 | Full case with every layer real, in replay mode |

There is no Phase 5: its orchestrator tasks became Phase O. Tasks 1.4, 8.1, 9.1 and 9.2 moved into O.0, A.1, A.2, A.3 and A.4. A stage starts only when the gate before it passes. A red conformance suite stops the build until it is green again.

---

## Phase 0: Setup and configuration

### Task 0.1: Project skeleton

**Files:** `pyproject.toml`, `.gitignore`, `.env.example`, `README.md` (stub), `src/reqagent/__init__.py`, `src/reqagent/cli.py`, `tests/test_cli.py`
**Produces:** console script `reqagent` with sub-commands `setup`, `serve`, `run`, `review`, `eval`, `replay`, `secrets`, `clean`, `traces` (each prints "not implemented" until its task).
**Covers:** GAP-027.

- [ ] `git init`; Python 3.12 pinned with `uv python pin 3.12`; dependencies from the technology selection in `pyproject.toml`; dev group: pytest, pytest-asyncio, freezegun.
- [ ] Tests: `test_help_lists_commands` (every sub-command appears in `--help`); `test_gitignore_excludes_secrets` (`.env`, `var/`, `.venv/`, `venv/`, `node_modules/` are listed).
- [ ] Done check: `uv sync` succeeds; `uv run reqagent --help` prints the commands.
- [ ] Commit: `chore: project skeleton`

### Task 0.2: Settings and secrets

**Files:** `src/reqagent/core/settings.py`, `src/reqagent/cli.py` (the `secrets` command), `tests/core/test_settings.py`
**Produces:** `Settings` (Pydantic settings): `data_dir`, `replay`, `llm_primary`, `llm_fallback`, `llm_offline`, `otlp_endpoint` (default `http://localhost:4318`), `jaeger_url` (default `http://localhost:16686`), `trace_content` (`off` or `dataset_only`), `ollama_url`, `fixture_web_port`. Also `get_secret(name) -> str` (keyring service `reqagent`) and `reqagent secrets set <name>`.
**Covers:** SEC rows on secrets (Master §2, Multi-agent 2.10), GAP-014.

- [ ] Tests: `test_settings_from_env`; `test_secret_read_from_keyring` (fake keyring backend); `test_missing_llm_key_fails_unless_replay`; `test_secret_never_in_repr` (the settings object's repr hides values).
- [ ] Commit: `feat(core): settings and keychain secrets`

### Task 0.3: Configuration loaders (L6, policy registry, people)

**Files:** `src/reqagent/config/{models.py,loader.py,versions.py,changes.py}`, all files under `config/` (written with the dataset values), `tests/config/test_loader.py`, `tests/config/test_changes.py`
**Produces:** `load_l6(path) -> L6` with typed sections (`playbook`, `needs`, `glossary`, `signals`, `windows`, `templates`, `agents`, `limits`, `feedback_types`, `stopping_classes`, `channels`, `allow_lists`, `connectors`, `vague_terms`, `retention`, `models`); `load_policies(path) -> PolicyRegistry` with `get(policy_id, version)` and `active(on_date)`; `load_people(path) -> list[Person]`; `L6.version` = the hash of the files plus `config/l6/VERSION`; `propose_change(...)`, `approve_change(...)` (approval by a different person with the same role, then the file is written and the version bumped).
**Covers:** Context — L6 procedural and settings; Master — 5 Org policy (5.1, 5.2); Master — 4.7 Limits (values); Multi-agent — 3 Defining an agent (schema only); GAP-003, GAP-013, GAP-020, GAP-024 (policy validation).

- [ ] Tests:
  - `test_load_dataset_l6` (every section loads; counts match the files);
  - `test_policy_check_types` (`numeric_limit`, `allowed_values`, `forbidden_values` and `text` accepted; anything else rejected);
  - `test_rule_policy_without_field_rejected` (GAP-024);
  - `test_policy_versions_kept` (two versions of POL-COM-004 both readable; `active` picks by `effective_from`);
  - `test_limits_have_every_named_threshold` (every limit named in the master spec §4.7 and GAP-013 has a value);
  - `test_change_needs_second_approver` (the proposer can't approve their own change);
  - `test_approved_change_bumps_version`.
- [ ] Commit: `feat(config): L6, policy registry and people loaders with change approval`

### Task 0.4: Docker Compose: Postgres, OpenTelemetry Collector, Jaeger

**Files:** `docker-compose.yml`, `docker/postgres/init.sql` (creates databases `reqagent` and `reqagent_test`; extension `vector`), `otel/collector.yaml`, `jaeger/config.yaml`, `.env.example` (compose variables), `tests/test_compose.py`
**Produces:**

| Service | Image | Set-up |
| --- | --- | --- |
| Postgres | `pgvector/pgvector:0.8.7-pg18` | Port 5432; a named volume; a healthcheck |
| OpenTelemetry Collector | `otel/opentelemetry-collector-contrib:0.166.0` | Ports 4317 (gRPC) and 4318 (HTTP); `memory_limiter`; `redaction` with the attribute allow-list from section 4; `batch`; OTLP exporter to Jaeger with a `file_storage` sending queue on a volume |
| Jaeger | `jaegertracing/jaeger:2.23.0` | Badger storage on a volume, retention TTL from `retention.yaml`; UI and query API on 16686; OTLP in on 4317, internal network only |

Every service has a memory limit. `reqagent setup` waits for the healthchecks, applies the migrations and seeds past data.
**Covers:** GAP-004, GAP-027; the technology selection §1, §9, §12.

- [ ] Tests:
  - `test_compose_services_and_limits` (parses the YAML: every service has a memory limit; Jaeger uses Badger; the Collector has redaction and a file queue);
  - `test_collector_redaction_allow_list_matches_app` (the Collector's allow-list equals `ALLOWED_ATTRIBUTES` from 4.1);
  - `test_init_creates_databases_and_vector` (marked `docker`: runs against the started stack).
- [ ] Done check: `docker compose up -d` gives all services healthy; http://localhost:16686 shows Jaeger; `psql -h localhost -U reqagent -c "select extversion from pg_extension where extname='vector'"` gives `0.8.7`.
- [ ] Commit: `chore: docker compose for postgres, otel collector and jaeger`

---

## Phase 1: Contracts

### Task 1.1: IDs and keys

**Files:** `src/reqagent/core/ids.py`, `src/reqagent/core/keys.py`, `tests/core/test_ids_keys.py`
**Produces:** `new_case_id()`, `new_package_id()`, `new_run_id(case_id)`, `new_task_id(case_id, agent)`, `new_trace_id()`, `doc_id(kind, case_id)`, `req_id_for(...)` (reads a `req_map`). Key builders: `package_key`, `manifest_key`, `part_key`, `staging_key`, `quarantine_key`, `snapshot_key`, `page_key`, `result_key`, `draft_requirements_key`, `output_key(case, kind, version, fmt)`, `review_pack_key`, `provenance_key`, `archive_key`.
**Covers:** GAP-018, D6, D7, D27, D30; the key formats in Ingestion — Output and Consolidation — K9.

- [ ] Tests: `test_case_id_format_and_sequence`; `test_trace_id_is_32_hex`; `test_output_key_matches_spec_example` (`case/RC-2026-0142/outputs/brd_v1.json`); `test_doc_id_has_no_version`; `test_req_id_stable_across_rounds` (the same topic and claim keep the same `FR-nn`).
- [ ] Commit: `feat(core): ids and object keys`

### Task 1.2: Envelope, schema registry and the spec examples

**Files:** `src/reqagent/core/{envelope.py,schema_registry.py}`, `tools/extract_spec_examples.py`, `tests/spec_examples/` (generated), `tests/spec_examples/claims.yaml`, `tests/core/test_schema_registry.py`
**Produces:**
- `Envelope`, with master §3's fields: `schema`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at`, `body`, plus `attempt` and `deadline` on commands (D12).
- `@spec_schema(name, version, spec_ref)`, a decorator that registers a Pydantic model (`extra="forbid"`) with the spec section it comes from, and exports its JSON Schema to `schemas/<name>-<version>.json`. The exported schemas are committed.
- `extract_spec_examples` copies every worked JSON example from the five spec files into `tests/spec_examples/<file>/<line>.json`, with its heading. There are 174 examples, all valid JSON:

| Spec file | Examples |
| --- | --- |
| `architecture-overview.md` | 25 |
| `ingestion-layer-spec.md` | 17 |
| `context-layer-spec.md` | 34 |
| `multi-agent-layer-spec.md` | 71 |
| `consolidation-layer-spec.md` | 27 |

- `claims.yaml` maps each example to the schema that must accept it. Each schema task fills in the claims for its spec file.
- `reqagent schemas --check <spec file>` validates every claimed example and lists any that are unclaimed.

- [ ] RED/GREEN `test_envelope_round_trip`
- [ ] RED/GREEN `test_commands_carry_attempt_and_deadline`
- [ ] RED/GREEN `test_extractor_finds_174_valid_examples`
- [ ] RED/GREEN `test_registered_model_exports_json_schema`
- [ ] RED/GREEN `test_unknown_field_rejected`
- [ ] RED/GREEN `test_examples_claimed[<spec file>]`: one parametrised test per spec file. It stays red until that spec's schema task (O.0, A.1, 6.0, 7.0, 10.0) is done; each of those tasks turns its own case green.
- [ ] Commit: `feat(core): envelope, schema registry, spec examples`

### Task 1.3: Enums: states, statuses, reason codes, value lists

**Files:** `src/reqagent/core/enums.py`, `tests/core/test_enums.py`
**Produces:**
- `RunState`, exactly as in master §4.3: `context_running`, `agents_running`, `tasks_closed`, `failed`;
- `CaseState`, exactly as in master §4.3: `collecting`, `consolidating`, `held`, `publishing_draft`, `awaiting_review`, `revising`, `closing`, `updating_context`, `publishing_final`, `archiving`, `done`, `closed`, `failed`;
- `TaskState` (`ready`, `waiting`, `sent`, `answered`, `not_found`, `needs_human`, `failed`), with `is_settled()` and `is_closed(retries_left)`;
- `ReasonCode` (`deadline_missed`, `tool_unavailable`, `tool_error`, `invalid_reply`, `guardrail_blocked`, `dependency_failed`, `limit_reached`, `internal_error`, plus `agent_paused` and `evidence_truncated` as non-failure notes);
- `SpanStatus` (D5);
- `PolicyResult` (`matches_policy`, `does_not_match_policy`, `not_applicable`);
- `MarkClass` (`does_not_match_policy`, `unverified`, `policy_unchecked`, D32);
- `StoppingClass` (`personal_data`, `insider_information`, `secret`, `injected_content`);
- `SummaryVerdict` per agent, `L0Stage`, `TimeWindowRule` (GAP-017);
- `DocStatus` (`draft`, `approved`, `closed_not_approved`, `superseded`; D4);
- `ReasoningMode` (`structured`, `internal`, `off`).

**Covers:** every STATE and FAIL row in the inventory; GAP-017; D4, D5, D16, D17, D32.

- [ ] Tests: `test_settled_states`; `test_closed_means_settled_or_failed_without_retries`; `test_reason_codes_complete` (equals the master §4.5 list plus the two notes); `test_transitions_table_matches_spec` (`ALLOWED_TRANSITIONS` contains every transition in master §4.3; no others).
- [ ] Commit: `feat(core): states, reason codes and value lists`

---

## Phase O: Orchestrator first, verified against the master architecture

The orchestrator is built and proved **before any layer exists**. Every layer is replaced by a **fake** behind its port, and the fakes are driven by scenario files. The orchestrator is checked item by item against the master document:
- the sequence diagram `docs/img/architecture-orchestrator.mmd`, with 32 arrows;
- the flow table in §3, steps 1–17 including 7a–7f, 11a–11b and 15a–15b;
- the run, case and task states in §4.3;
- the rules in §4.4;
- failures (§4.5), several packages (§4.6), limits (§4.7), revision (§4.8), closing (§4.9), the hold (§4.10), publishing (§4.11) and tracing (§6).

Phase O ends at **Gate G1**. No layer is built until G1 passes.

**Before Phase O:** Tasks 0.1–0.4, 1.1–1.3, 3.1 (database), 3.3 (records, events, step records) and 4.1 (tracing). The orchestrator's memory is the run and case records, and its traces are checked in O.15.

**TDD for every checklist item:**
- **RED:** write the named test, run it, and see it fail for the expected reason (not an import error).
- **GREEN:** write the least code that passes it.
- **REFACTOR:** tidy up with all tests green.

Each test carries `@pytest.mark.spec("<master section or inventory ID>")`. `reqagent conformance --report` lists every spec item with its tests and whether they pass; an item without a passing test fails G1.

### Task O.0: Orchestrator schemas (from `architecture-overview.md`)

Schema first: every message and record the orchestrator sends, receives or keeps is defined here, from the master document, before any orchestrator code.

**Files:** `src/reqagent/core/messages/{flow.py,records.py}`, `tests/core/test_orchestrator_schemas.py`
**Produces:** the models below, with the master's exact field names.

| Group | Models (spec section) |
| --- | --- |
| Flow messages (§3, §4.2) | `PackageIngested`, `PackageRejected` (audit only, D9), `ContextRun`, `ContextCompleted` (`open_question_ids`, D2), `ContextRevise`, `ContextUpdate`, `ContextUpdated`, `ContextFailed` (GAP-007), `AgentTask` (as carried in the dispatch; `policies[]` always, D14), `AgentRun` (`limits`, `access_grant`), `AgentCompleted` (`usage`), `ConsolidationRun`, `ConsolidationCompleted` (`renditions`, `review_pack_key`, `provenance_key`, `usage`), `ConsolidationFinalize`, `ConsolidationFailed` |
| Hold (§4.10) | `ConsolidationHeld` (`findings[]`: `finding_id`, `class`, `req_id`, `location`), `GuardrailReviewRequest`, `GuardrailReviewDecided` (`fix` with a comment, or `allow` with a reason, per finding), `ConsolidationResume` |
| Publishing (§4.11) | `PublishRequest` (`mode`: `draft`, `approved` or `closed`; keys and hashes only), `PublishCompleted`, `PublishFailed`, `RepositoryRecord` (versions with status, `current`) |
| Review (§4.8) | `ReviewRequest` (IDs, keys and links only; `failed_tasks`, `rounds_left`, `changes_since_last_round`), `ReviewDecided` (`approved`, `rejected` with `feedback[]`, or `closed` with `close_reason`, GAP-011), `FeedbackItem` (the seven types), `RevisionPlan` (`actions[]`: `action_id`, `action`, `feedback_ids`, scope) |
| Closing (§4.9) | `ArchiveWrite`, `ArchiveWritten` |
| Records (§4.3, §4.5, §4.7) | `RunRecord` (steps, tasks), `CaseRecord` (runs, rounds, `organise_lock`), `TaskEntry`, `FailureRecord` with `Checkpoint` (`key`, `after_step`, `next_step`), `Limits`, `Usage` |

**Covers:** every MSG row in Master — §3, §4.1, §4.2, 4.8–4.11; Master — 4.3; GAP-006, GAP-011, GAP-012.

- [ ] RED/GREEN `test_examples_claimed[architecture-overview.md]`: all 25 master examples are claimed and validate.
- [ ] RED/GREEN `test_review_request_has_no_content_fields`
- [ ] RED/GREEN `test_closed_requires_reason`
- [ ] RED/GREEN `test_feedback_types_enum_matches_l6`
- [ ] RED/GREEN `test_every_flow_message_has_a_model` (each message in the flow table and the sequence diagram has a model; this is also the first check of O.1)
- [ ] Done check: `uv run reqagent schemas --check architecture-overview.md` gives `25/25 claimed and valid`.
- [ ] Commit: `feat(core): orchestrator schemas from the master document`

### Task O.1: The master architecture as test data

**Files:** `tests/conformance/spec/{arrows.py,flow.yaml,states.yaml,rules.yaml}`, `tests/conformance/test_spec_model.py`
**Produces:**
- `parse_sequence(path) -> list[Arrow(n, from, to, message, note)]`, a small parser for the master `.mmd`. It reads the `participant` aliases, the `->>` lines and the `loop`, `par`, `opt` and `alt` blocks.
- The flow table, as YAML: step, from, to, message, kind (event or command), next.
- The run, case and task state tables, as YAML: state, entered on, left on.
- The rules table in §4.4, as YAML: an ID per row, the rule, and the scenario that shows it.

- [ ] RED/GREEN `test_parser_finds_32_arrows` (the numbered list in Appendix E matches)
- [ ] RED/GREEN `test_every_flow_step_has_an_arrow` (each message in steps 1–17 appears in the diagram)
- [ ] RED/GREEN `test_every_message_has_a_model` (each message name has a model from Task O.0)
- [ ] RED/GREEN `test_every_state_in_enums` (states.yaml equals `RunState`, `CaseState` and `TaskState` from 1.3)
- [ ] RED/GREEN `test_every_rule_row_has_an_id`
- [ ] Commit: `test(conformance): master architecture as test data`

### Task O.2: Layer ports, fakes and scenarios

**Files:** `src/reqagent/orchestrator/ports.py`, `tests/conformance/fakes.py`, `tests/conformance/scenarios/*.yaml`, `tests/conformance/test_ports.py`
**Produces:**
- One port per participant in the diagram. Each port takes one command type and returns one event type:

| Port | Takes | Returns |
| --- | --- | --- |
| `ContextPort` | `context.run`, `context.revise`, `context.update` | `context.completed`, `context.updated`, `context.failed` |
| `AgentsPort` | `agent.run` | `agent.completed` |
| `ConsolidationPort` | `consolidation.run`, `consolidation.resume`, `consolidation.finalize` | `consolidation.completed`, `consolidation.held`, `consolidation.failed` |
| `PublisherPort` | `publish.request` | `publish.completed`, `publish.failed` |
| `ReviewChannelPort` | `review.request`, `revision.plan` | — (posts only) |
| `GuardrailOwnerPort` | `guardrail.review.request` | — (posts only) |
| `ArchivePort` | `archive.write` | `archive.written` |

  Ingestion reaches the orchestrator through `Runner.submit(package.ingested)`.
- Fakes implement each port from a scenario file: what each layer answers, per round, per task. They record every message they receive.
- Port contract tests, written once and run against the fakes now and against each real layer when it is stitched in (S1–S6).
- Scenarios:

| Scenario | What it covers |
| --- | --- |
| `approve_round1` | Approval in the first round |
| `rc_2026_0142` | Three rounds: a hold in round 1, `recheck` in round 2, `missing_or_wrong` in round 3, then approval |
| `close_round2` | The case is closed at the round 2 review |
| `hold_fix` | A Guardrails hold decided with `fix` |
| `hold_allow` | A Guardrails hold decided with `allow` |
| `hold_repeat` | The same finding comes back twice after `fix` |
| `package_during_review` | A new package supersedes the open review |
| `two_packages_parallel` | Two runs of one case in parallel |
| `depends_on_loop` | A `depends_on` loop, refused at step 3 |
| `failures/<reason_code>.yaml` | One per reason code |
| `limits/*.yaml` | One per case, round and task limit |
| `publish_fails` | Publishing fails past its retries |
| `reopen_closed` | A closed case is reopened |
| `new_package_after_done` | A package arrives for a `done` case |

- [ ] RED/GREEN `test_each_port_contract_on_fake` (a command gives an event of the declared type with the same `case_id`, `trace_id`, `attempt`)
- [ ] RED/GREEN `test_fakes_record_messages`
- [ ] RED/GREEN `test_scenarios_validate` (every scenario file loads against its schema)
- [ ] Commit: `test(conformance): ports, fakes and scenarios`

### Task O.3: Graph state, runner and checkpoints

**Files:** `src/reqagent/orchestrator/{state.py,runner.py}`, `tests/orchestrator/test_runner.py`
**Produces:**
- `CaseState` holds IDs, statuses, counters and keys only.
- `Runner` uses `PostgresSaver` with `durability="sync"` and `thread_id = case_id`, one asyncio task per case.

- [ ] RED/GREEN `test_state_rejects_content_keys` (§4.4 "never reads or changes content")
- [ ] RED/GREEN `test_thread_per_case`
- [ ] RED/GREEN `test_crash_after_step_5_resumes_at_step_6_without_repeating_side_effects` (§4.3 "work can resume from them after a crash")
- [ ] RED/GREEN `test_repeated_message_id_ignored` (§4.4)
- [ ] Commit: `feat(orchestrator): state, runner, postgres checkpoints`

### Task O.4: Main path, arrows 1–9 and 14–18, then approval (arrows 23–26, 31–32)

**Files:** `src/reqagent/orchestrator/{graph.py,nodes/*.py}`, `tests/orchestrator/test_main_path.py`
**Produces:** the master graph's nodes and code edges for the approval path. Each node:
- sends its command through the port;
- writes the event and the run or case record in one transaction;
- uses its idempotency key.

Arrow numbers are the diagram's own `autonumber` numbers (Appendix E). Scenario: `approve_round1`.

| Arrow | Test | Asserts |
| --- | --- | --- |
| 1 | `test_a01_package_ingested_opens_run` | A run is created in `context_running`; the case is `collecting` |
| 2 | `test_a02_context_run_sent` | `context.run` carries `attempt` and `deadline` |
| 3 | `test_a03_context_completed_records_tasks` | Every task and its `depends_on` are recorded; `open_question_ids` are kept as IDs only (D2); the run becomes `agents_running` |
| 4–6 | `test_a04_06_independent_tasks_sent_together` | One `agent.run` per task with empty `depends_on`, each with `limits` and `access_grant` |
| 7 | `test_a07_agent_completed_records_result_and_usage` | Task settled; usage subtracted from the case budget |
| 9 | `test_a09_consolidation_run_when_every_task_closed` | Sent only when every task of every run is closed; the case becomes `consolidating` |
| 14 | `test_a14_consolidation_completed_records_outputs` | Renditions, review pack and provenance keys recorded; the case becomes `publishing_draft` |
| 15–16 | `test_a15_16_draft_published_before_review` | Draft `publish.request` carries keys and hashes only; `publish.completed` gives the URLs |
| 17 | `test_a17_review_request_links_only` | Carries IDs, keys and published links; `failed_tasks`, `rounds_left`; the case becomes `awaiting_review` |
| 18 | `test_a18_review_decided_routes_by_decision` | `approved` goes to arrow 23, `rejected` to arrow 19, `closed` to arrow 27 |
| 23–24 | `test_a23_24_context_update_only_after_approval_by_reviewer_role` | The case is `updating_context`; refused if the decider lacks the role |
| 25–26 | `test_a25_26_approved_version_published_and_current` | The case is `publishing_final` |
| 31–32 | `test_a31_32_archive_then_done` | The case is `archiving`, then `done` |
| — | `test_flow_table_next_steps` | For each step in flow.yaml, the next message is the one the table names |

- [ ] One RED/GREEN cycle per row above.
- [ ] Commit: `feat(orchestrator): main path and approval`

### Task O.5: Dependencies and fan-out (arrows 4–8, §4.4)

**Files:** `src/reqagent/orchestrator/nodes/agents.py`, `tests/orchestrator/test_dependencies.py`

- [ ] RED/GREEN `test_a08_waiting_task_released_when_dependency_settles` (T7-n2 after T7-n1)
- [ ] RED/GREEN `test_failed_dependency_marks_dependent_failed_dependency_failed` (§4.4)
- [ ] RED/GREEN `test_missing_dependency_refused_at_step_3_run_failed` (§4.4)
- [ ] RED/GREEN `test_dependency_loop_refused_at_step_3_run_failed` (scenario `depends_on_loop`)
- [ ] RED/GREEN `test_not_found_is_settled_not_failed` (§4.4)
- [ ] RED/GREEN `test_needs_human_adds_open_question_id` (§4.3)
- [ ] RED/GREEN `test_context_completed_with_no_tasks_goes_to_tasks_closed` (§4.3 run states)
- [ ] Commit: `feat(orchestrator): dependencies and fan-out`

### Task O.6: Guardrails hold (arrows 10–13, §4.10)

**Files:** `src/reqagent/orchestrator/nodes/hold.py`, `tests/orchestrator/test_hold.py`

- [ ] RED/GREEN `test_a10_held_puts_case_in_held` (findings recorded by ID and class only)
- [ ] RED/GREEN `test_a11_request_goes_to_class_owner_role_from_l6`
- [ ] RED/GREEN `test_a12_each_finding_decided_once` (fix or allow, with comment or reason)
- [ ] RED/GREEN `test_a13_resume_only_when_every_finding_decided`
- [ ] RED/GREEN `test_finding_back_twice_after_fix_goes_to_review_marked` (scenario `hold_repeat`)
- [ ] RED/GREEN `test_hold_counts_against_case_limits`
- [ ] RED/GREEN `test_hold_timeout_escalates` (GAP-009)
- [ ] RED/GREEN `test_only_person_asked_before_review_is_class_owner` (§4.4)
- [ ] Commit: `feat(orchestrator): guardrails hold`

### Task O.7: Publishing and versions (arrows 15–16, 25–26, 29–30, §4.11)

**Files:** `src/reqagent/orchestrator/nodes/publish.py`, `tests/orchestrator/test_publishing.py`

- [ ] RED/GREEN `test_every_round_publishes_a_new_draft_version`
- [ ] RED/GREEN `test_publish_idempotent_per_document_version_destination` (a retry never creates a duplicate)
- [ ] RED/GREEN `test_publish_modes_draft_approved_closed`
- [ ] RED/GREEN `test_publish_fails_after_retries_review_still_sent_with_case_store_link` (scenario `publish_fails`)
- [ ] RED/GREEN `test_publishing_is_not_a_context_update` (no `context.update` follows a draft publish)
- [ ] Commit: `feat(orchestrator): publishing`

### Task O.8: Review (arrows 17–18, §4.4, §4.7)

**Files:** `src/reqagent/orchestrator/nodes/review.py`, `tests/orchestrator/test_review.py`

- [ ] RED/GREEN `test_review_interrupt_and_resume_with_decision`
- [ ] RED/GREEN `test_first_decision_counts_from_any_channel`
- [ ] RED/GREEN `test_rejected_needs_typed_feedback`
- [ ] RED/GREEN `test_closed_needs_reason` (GAP-011)
- [ ] RED/GREEN `test_rounds_left_zero_offers_only_approve_or_close`
- [ ] RED/GREEN `test_reminder_after_1_day_escalation_after_3_days` (frozen clock; values from L6)
- [ ] RED/GREEN `test_new_package_supersedes_open_review` (scenario `package_during_review`)
- [ ] RED/GREEN `test_failed_tasks_listed_in_review_request`
- [ ] Commit: `feat(orchestrator): review`

### Task O.9: Revision rounds (arrows 19–22, then 9 again, §4.8)

**Files:** `src/reqagent/orchestrator/revision.py`, `tests/orchestrator/test_revision.py`

- [ ] RED/GREEN `test_plan_by_rule_for_each_feedback_type` (table-driven: `answer`, `edit`, `remove`, `accept_flag` → `consolidate_only`; `recheck` → `rerun_task`; `missing_or_wrong`, `add` → `revise_context`)
- [ ] RED/GREEN `test_plan_never_reads_comment_text` (the fake comment contains instructions; the plan doesn't change)
- [ ] RED/GREEN `test_a19_plan_posted_before_it_runs`
- [ ] RED/GREEN `test_plan_confirmed_before_running` (M15)
- [ ] RED/GREEN `test_a20_rerun_carries_rerun_of_and_feedback_ids`
- [ ] RED/GREEN `test_a21_context_revise_scoped_to_topics_only_for_missing_or_wrong_and_add`
- [ ] RED/GREEN `test_a22_new_tasks_in_scope_only`
- [ ] RED/GREEN `test_reruns_and_scoped_runs_in_parallel_then_one_consolidation`
- [ ] RED/GREEN `test_new_round_is_a_new_run_record` (§4.3)
- [ ] RED/GREEN `test_every_feedback_point_accounted_for` (a consolidation result missing one point fails the round)
- [ ] RED/GREEN `test_three_round_limit`
- [ ] Commit: `feat(orchestrator): revision rounds`

### Task O.10: Closing, archive and reopening (arrows 27–32, §4.9)

**Files:** `src/reqagent/orchestrator/nodes/{finalize.py,archive.py}`, `tests/orchestrator/test_closing.py`

- [ ] RED/GREEN `test_a27_finalize_after_closed` (the case is `closing`)
- [ ] RED/GREEN `test_a28_final_completed_marks_closed_not_approved`
- [ ] RED/GREEN `test_a29_30_closed_version_published`
- [ ] RED/GREEN `test_a31_32_archive_then_closed`
- [ ] RED/GREEN `test_closed_case_writes_no_past_data` (no `context.update`)
- [ ] RED/GREEN `test_archive_written_once`
- [ ] RED/GREEN `test_reopen_closed_case_starts_new_version` (scenario `reopen_closed`; GAP-010, aligned with §4.9)
- [ ] RED/GREEN `test_new_package_after_done_starts_new_version` (scenario `new_package_after_done`)
- [ ] Commit: `feat(orchestrator): closing, archive, reopening`

### Task O.11: Several packages for one case (§4.6)

**Files:** `src/reqagent/orchestrator/locks.py`, `tests/orchestrator/test_packages.py`

- [ ] RED/GREEN `test_runs_of_one_case_in_parallel` (scenario `two_packages_parallel`)
- [ ] RED/GREEN `test_organise_lock_one_run_at_a_time_shown_in_case_record` (a Postgres advisory lock)
- [ ] RED/GREEN `test_lock_released_when_holder_crashes`
- [ ] RED/GREEN `test_evidence_joins_unsent_task_same_need_and_inputs`
- [ ] RED/GREEN `test_sent_task_gets_related_task`
- [ ] RED/GREEN `test_consolidation_once_per_round_after_every_run_closed`
- [ ] RED/GREEN `test_parallel_runs_capped_at_5_further_packages_wait`
- [ ] Commit: `feat(orchestrator): several packages per case`

### Task O.12: Limits and budgets (§4.7)

**Files:** `src/reqagent/orchestrator/limits.py`, `tests/orchestrator/test_limits.py`
One test per orchestrator-held limit, each with its "when reached" outcome from §4.7. Values come from L6.

- [ ] RED/GREEN `test_case_model_call_budget_no_new_tasks_running_finish_review_lists_unchecked` (400)
- [ ] RED/GREEN `test_case_tool_call_budget_same_outcome` (600)
- [ ] RED/GREEN `test_tasks_per_round_over_limit_not_sent_limit_reached` (30)
- [ ] RED/GREEN `test_task_attempts_then_failed` (3)
- [ ] RED/GREEN `test_task_deadline_per_agent_deadline_missed` (5 / 5 / 15 min)
- [ ] RED/GREEN `test_limits_passed_in_agent_run_never_larger_than_outer`
- [ ] RED/GREEN `test_usage_subtracted_from_case_budget`
- [ ] RED/GREEN `test_policy_agent_deadline_not_held_by_orchestrator` (D18)
- [ ] Commit: `feat(orchestrator): limits and budgets`

### Task O.13: Failures, checkpoints, retries, resume (§4.5)

**Files:** `src/reqagent/orchestrator/failures.py`, `tests/orchestrator/test_failures.py`

- [ ] RED/GREEN `test_failure_record_for_each_reason_code` (table-driven over the eight codes; scenario per code)
- [ ] RED/GREEN `test_retry_starts_from_checkpoint_next`
- [ ] RED/GREEN `test_failed_task_stays_failed_dependants_dependency_failed`
- [ ] RED/GREEN `test_consolidation_runs_with_failed_tasks_requirements_unverified`
- [ ] RED/GREEN `test_next_round_resends_failed_tasks_from_checkpoint`
- [ ] RED/GREEN `test_failed_context_stops_run_in_failed`
- [ ] RED/GREEN `test_failed_consolidation_or_update_stops_case_in_failed`
- [ ] RED/GREEN `test_person_resumes_failed_from_checkpoint` (`platform_admin` only)
- [ ] RED/GREEN `test_failure_emitted_as_span_event` (§4.5, §6)
- [ ] Commit: `feat(orchestrator): failures and resume`

### Task O.14: Agent pause

**Files:** `src/reqagent/orchestrator/nodes/agents.py`, `tests/orchestrator/test_pause.py`

- [ ] RED/GREEN `test_paused_agent_tasks_wait_with_note`
- [ ] RED/GREEN `test_resume_releases_tasks`
- [ ] Commit: `feat(orchestrator): agent pause`

### Task O.15: Orchestrator traces (§6.1, §6.2)

**Files:** `tests/orchestrator/test_traces.py`

- [ ] RED/GREEN `test_one_trace_per_case_across_runs_and_rounds`
- [ ] RED/GREEN `test_span_per_flow_step_named_by_message`
- [ ] RED/GREEN `test_step_span_attributes_match_section_6_2` (one table-driven test over the §6.2 rows)
- [ ] RED/GREEN `test_no_content_in_any_orchestrator_span`
- [ ] RED/GREEN `test_waiting_on_people_measured` (review and hold spans)
- [ ] Commit: `feat(orchestrator): traces`

### Task O.16: Gate G1, conformance with the master architecture

**Files:** `tests/conformance/test_gate_g1.py`, `tests/conformance/golden/*.events.yaml`, `src/reqagent/cli.py` (`conformance` command), `docs/img/orchestrator-as-built.mmd` (generated)
**Produces:** `reqagent conformance [--render] [--report]`. It runs every scenario against the fakes, then:
1. compares each recorded message sequence with its golden file;
2. renders the recorded runs as a Mermaid sequence diagram (`orchestrator-as-built.mmd`);
3. compares the as-built arrows with the master diagram's arrows;
4. reports coverage of every spec item.

- [ ] RED/GREEN `test_golden_sequences` (each scenario's messages, in order, equal its golden file)
- [ ] RED/GREEN `test_as_built_arrows_equal_master_arrows` (the set of (from, to, message) in the as-built diagram equals the master's, so no arrow is missing or invented)
- [ ] RED/GREEN `test_every_master_arrow_exercised` (each of the 32 arrows appears in at least one scenario)
- [ ] RED/GREEN `test_every_state_transition_exercised` (each entered-on and left-on pair in states.yaml happens in some scenario)
- [ ] RED/GREEN `test_every_rule_has_passing_test` (every §4.4 rule ID and every orchestrator row of the inventory, ORC and the orchestrator parts of OBS, has a test marked with it)
- [ ] Done check: `uv run reqagent conformance --report` prints `G1 passed: 32/32 arrows, all transitions, all rules`.
- [ ] Commit: `test(conformance): gate G1`

---

## Phase A: Agent schemas and the agent interface

After the orchestrator, and before any real agent: the **schemas** of everything an agent takes in, uses and returns, then one **`Agent` interface** that every agent extends. The shell, A1–A9, lives in the interface, so an agent only supplies its definition, its reply mapping and any checks of its own. Capabilities get the same treatment: a `Capability` interface that each capability implements.

**The shape:**

| Type | What it is | Extended by |
| --- | --- | --- |
| `Agent` (abstract base class) | The shell A1–A9 as a fixed template method `run(agent_run) -> AgentCompleted`. Hooks: `definition()`, `build_reply(step_results, ctx)` (A6), `extra_checks(draft, ctx)` (A7, optional), `summary_verdict(result)` | `PrecedentAgent`, `LiveSystemVerifierAgent`, `ExternalResearchAgent`, `PolicyAgent` (Phase 9); `DefinitionAgent` |
| `DefinitionAgent` | An `Agent` driven only by its YAML definition and its reply mapping, with no code of its own | Agents registered from the UI that only combine existing capabilities |
| `Capability` (abstract base class) | `call_name`, `input_model`, `output_model`, `binding` (role and component), `run(inputs, ctx)` | Model step, retrieval, live system call, web research, policy registry read, rule engine (Phase 8) |

### Task A.1: Agent and capability schemas (from `multi-agent-layer-spec.md`)

**Files:** `src/reqagent/agents/schemas/{definition.py,shell.py,grant.py,results.py}`, `src/reqagent/capabilities/schemas/{call.py,model_step.py,retrieval.py,live_system.py,web.py,policy_read.py,rules.py}`, `tests/agents/test_agent_schemas.py`
**Produces:**

| Group | Models (spec section) |
| --- | --- |
| Definition (§3) | `AgentDefinition`: identity, owner, status, needs, roles, bindings, capabilities, tools, limits, eval suite, and `plan` with `Step` (`id`, `uses`, `inputs`, `skip_if`, `repeat_if`, `reasoning`: mode and budget, `outputs`) and `reply_mapping` |
| Shell I/O (§2.1–§2.9) | `IntakeRecord`, `Refusal` (reason), `WorkingContext`, `StepResult`, `SpendRequest`, `SpendDecision`, `AgentCheckpoint`, `DraftResult`, `ReplyCheckResult` (each check and why it failed), `StoredResult` |
| Access (§2.10–§2.11.4) | `AccessGrant` with `roles` and component `bindings` |
| Messages (§5.1–§5.4) | `AgentRun` and `AgentCompleted` (from O.0), `ResultDocument` |
| Per-agent results (§6, §7; GAP-016) | `reqagent.agent.verdicts/1.0` (Precedent, Live System Verifier), `reqagent.agent.term_meaning/1.0` (External Research), `reqagent.agent.policy_results/1.0` (Policy Agent); `SummaryVerdict` per agent |
| Capability call (§4.2) | `CapabilityCall`, `CapabilityResult`, `CapabilityError` (reason code) |
| Model step (§4.3) | `PromptSpec` (M1), `ModelRequest` and `ModelResponse` (M2), `ParsedOutput` (M3), `ValidationResult` (M4), `RepairRequest` (M5), `Reasoning` (structured thoughts with refs) |
| Retrieval (§4.4) | `RetrievalRequest`, `Queries` (R1), `Candidates` (R2, R3), `Merged` (R4), `Filtered` with drop reasons (R5), `Reranked` (R6), `Packed` (R7) |
| Live system call (§4.5) | `ToolResolution` (T1), `ToolArgs` (T2), `ToolGatewayCall` and `ToolGatewayResult` (T3), `ConnectorResponse` (T4), `NormalisedRecord` (T5), `ContentCheck` (T6), `Snapshot` (T7) |
| Web research (§4.6) | `SearchRequest` (W1), `SearchResults` (W2), `AllowedResults` (W3), `FetchedPage` (W4), `ExtractedContent` (W5), `PageCheck` (W6), `StoredPage` (W7) |
| Policy read and rules (§4.7, §4.8) | `PolicyReadRequest`, `PolicyRecord` (full, D24); one input and output model per rule operation |

**Covers:** Multi-agent — 2 Agent anatomy (schemas); 2.1–2.11.4; 3 Defining an agent; §4.1–§4.8; §5.1–§5.4; §6.1, §6.3 and §7 result documents; GAP-016, GAP-017.

- [ ] RED/GREEN `test_examples_claimed[multi-agent-layer-spec.md]`: all 71 examples are claimed and validate.
- [ ] RED/GREEN `test_four_spec_agent_definitions_validate` (Precedent, Live System Verifier, External Research and Policy definitions from §6 and §7)
- [ ] RED/GREEN `test_reasoning_mode_enum` (`structured`, `internal`, `off`)
- [ ] RED/GREEN `test_every_capability_call_name_has_input_and_output_model`
- [ ] Done check: `uv run reqagent schemas --check multi-agent-layer-spec.md` gives `71/71 claimed and valid`.
- [ ] Commit: `feat(agents): agent and capability schemas from the multi-agent spec`

### Task A.2: The `Capability` interface and its registry

**Files:** `src/reqagent/capabilities/{base.py,registry.py}`, `tests/capabilities/fakes.py`, `tests/capabilities/test_capability_interface.py`
**Produces:**
- `Capability`, an abstract base class.
- `CapabilityRegistry.call(call_name, inputs, *, grant, component, budget)`. Every call:
  1. validates its input against `input_model`;
  2. checks the permission for the component;
  3. charges the budget;
  4. creates a span;
  5. writes a step record;
  6. validates its output against `output_model`.
- Fake capabilities for the tests.

**Covers:** Multi-agent — §4.1 What a capability is; §4.2 How a step calls a capability; CAP-001–CAP-018.

- [ ] RED/GREEN `test_capability_must_declare_models_and_binding` (a subclass missing one can't be registered)
- [ ] RED/GREEN `test_input_and_output_validated_at_boundary`
- [ ] RED/GREEN `test_unknown_call_name_refused`
- [ ] RED/GREEN `test_call_without_binding_refused`
- [ ] RED/GREEN `test_every_call_writes_span_and_step_io`
- [ ] RED/GREEN `test_failures_map_to_reason_codes` (the §4.2 failure table)
- [ ] Commit: `feat(capabilities): capability interface and registry`

### Task A.3: The `Agent` interface (shell A1–A9) and its contract suite

**Files:** `src/reqagent/agents/base.py`, `src/reqagent/agents/shell/{a1_intake.py,a2_context.py,a3_runner.py,a4_budget.py,a5_checkpoint.py,a6_reply.py,a7_check.py,a8_writer.py,a9_trace.py}`, `tests/agents/contract.py`, `tests/agents/echo_agent.py`, `tests/agents/test_agent_interface.py`
**Produces:**
- `Agent`, an abstract base class. `run()` is final and fixes the order A1 → A2 → A3 (steps, each through `CapabilityRegistry`) → A6 → A7 → A8, with A4, A5 and A9 throughout. Subclasses implement only the hooks.

| Component | What the base class does |
| --- | --- |
| A1 | Checks the grant, agent, case, task, deadline and status, and refuses with the spec's reasons |
| A2 | Builds the working context: the task, the case facts, the reviewer's feedback and the policies in view |
| A3 | Runs the fixed plan from the definition, including `skip_if` and `repeat_if` |
| A4 | The budget meter: loops, model calls and tool calls per agent |
| A5 | Writes a checkpoint after each step; on resume it continues from there |
| A6 | Calls the `build_reply` hook |
| A7 | The common checks: schema, quotes, coverage, reasoning, rule-type policies. Then the `extra_checks` hook; one repair, then `invalid_reply` (D16) |
| A8 | Writes the result document and `agent.completed` (status only, D22) |
| A9 | Spans for every component |

- `AgentContract`, a suite of parametrised tests that **every** `Agent` subclass must pass. The test `test_every_agent_passes_contract` collects all registered subclasses automatically.
- `EchoTestAgent`, a minimal subclass used to prove the interface with fake capabilities.

**Covers:** AGT-036, AGT-040–AGT-048; Multi-agent — 1.2 Rules every agent follows; 2 Agent anatomy; 2.1–2.9; §5.1–§5.4.

- [ ] RED/GREEN `test_run_is_final_and_order_fixed` (a subclass can't override `run`; the A-component spans come in the spec's order)
- [ ] RED/GREEN `test_model_never_chooses_step` (the plan order is fixed even when the model output names another step)
- [ ] RED/GREEN `test_a1_refusals` (table-driven from §2.1)
- [ ] RED/GREEN `test_a4_budget_refusal_limit_reached`
- [ ] RED/GREEN `test_a5_resume_after_step_3`
- [ ] RED/GREEN `test_a7_common_checks_then_extra_checks_then_one_repair`
- [ ] RED/GREEN `test_a8_completed_status_only`
- [ ] RED/GREEN `test_a9_spans_per_component`
- [ ] RED/GREEN `test_every_agent_passes_contract` (with `EchoTestAgent` only, for now)
- [ ] Commit: `feat(agents): agent interface with shell A1–A9 and contract suite`

### Task A.4: Agent definitions, registry, registration and `DefinitionAgent`

**Files:** `src/reqagent/agents/{definitions.py,registry_service.py,definition_agent.py}`, `config/l6/agents/*.yaml`, `tests/agents/test_definitions.py`
**Produces:**
- `validate_definition(d)`. Beyond the schema, it checks that capabilities exist in the registry, that the roles match the bindings, that there are no write roles, and that the eval suite exists.
- `register(agent_class or DefinitionAgent, definition, by)`, which writes a new registry version. The agent becomes active only after its eval suite passes and a second `agent_owner` approves it.
- `DefinitionAgent`, which runs any valid definition.
- Pause and resume.

**Covers:** Multi-agent — 3 Defining an agent; 1.1 Agents and the needs they handle; 2.11.5 (approvals, pausing); 2.12 (eval gate); GAP-021.

- [ ] RED/GREEN `test_unknown_capability_refused`
- [ ] RED/GREEN `test_write_role_refused`
- [ ] RED/GREEN `test_activation_requires_passing_eval_and_second_approver`
- [ ] RED/GREEN `test_new_version_does_not_change_running_tasks`
- [ ] RED/GREEN `test_definition_agent_runs_a_yaml_only_agent_and_passes_contract`
- [ ] Commit: `feat(agents): definitions, registration and DefinitionAgent`

### Task A.5: Gate GA, the agent interface behind the orchestrator

**Files:** `src/reqagent/agents/layer.py`, `tests/conformance/test_gate_ga.py`
**Produces:** `AgentsLayer`, which implements `AgentsPort`. It finds the agent class and its definition in the registry and runs it under the agent's identity. For now it runs `EchoTestAgent` and `DefinitionAgent`s with fake capabilities.

- [ ] RED/GREEN `test_agents_port_contract_on_agents_layer` (the O.2 contract tests)
- [ ] RED/GREEN `test_g1_still_passes_with_agents_layer` (the agents fake is replaced by `AgentsLayer` with test agents)
- [ ] Done check: `uv run reqagent conformance --real agents-interface --report` passes.
- [ ] Commit: `test(conformance): gate GA`

---

## Phase 2: Dataset

The dataset comes before the layers, because every layer's tests use it.

### Task 2.1: Case RC-2026-0142, package 1

**Files:** `dataset/cases/RC-2026-0142/package-1/` (`package.json`; `call_kickoff.wav` generated from `call_kickoff.script.md`; `prd_genai_dlp.docx`; `compliance_controls.pdf`; `slack_export.json` with the injected message; `mockup_dashboard.png`; `pricing_calc.xlsm` with a macro; `email_thread.eml`), `dataset/tools/make_dataset.py`, `tests/dataset/test_dataset.py`
**Covers:** Ingestion — Worked example hops (RC-2026-0142); the requirements document §4; part 0042 at 00:14:41.200–00:14:49.900 ("For us blocking is a must, logging is not enough.").

- [ ] Tests: `test_package_header_valid` (validates as `PackageSubmission`); `test_every_planted_challenge_present` (injection in the Slack export; macro in the xlsm; hidden white text in the PDF; a personal-data string; vague terms; the conflict between call and PRD); `test_audio_contains_part_0042_quote` (from the script's timing table).
- [ ] Commit: `feat(dataset): RC-2026-0142 package 1`

### Task 2.2: Package 2, the earlier case, mock systems, fixture pages, reviews, answer key, unseen input

**Files:**

| Location | Contents |
| --- | --- |
| `dataset/cases/RC-2026-0142/package-2/` | A follow-up email with a new requirement |
| `dataset/cases/RC-2026-0098/` | Approved earlier case, seeds past data |
| `dataset/mock_systems/tickets.json` | DLP-482; DLP-517, open, then done |
| `dataset/fixture_web/` | Allow-listed pages, one with hidden injected text |
| `dataset/reviews/RC-2026-0142/round-{1,2,3}.json` | Typed feedback; approval in round 3 |
| `dataset/answer_key/RC-2026-0142.yaml` | Expected results |
| `dataset/unseen/pkg-new/` | A new package for the unseen-input run |
| `tests/dataset/test_answer_key.py` | Tests |

**Covers:** the dataset list and answer key in the requirements document §4.

- [ ] Tests: `test_answer_key_quotes_exist_in_dataset` (every quote occurs word for word in some file's text or script); `test_answer_key_covers_each_challenge`; `test_reviews_use_valid_feedback_types`.
- [ ] Commit: `feat(dataset): second package, earlier case, mock systems, reviews, answer key`

---

## Phase 3: Stores

### Task 3.1: Database and migrations

**Files:** `src/reqagent/stores/db.py`, `src/reqagent/stores/migrations/{001_init.sql,002_search.sql,003_notify.sql}`, `tests/stores/test_db.py`
**Produces:**
- `pool() -> psycopg_pool.ConnectionPool`, with the pgvector type registered;
- `transaction()`, a context manager;
- `migrate()`, which applies the numbered SQL files once each, recorded in `app.schema_migrations`.

Every table in section 6, the GIN and HNSW indexes, the `case_events` notify trigger, and the sequences for IDs.
**Covers:** GAP-004; Master — 4.3 (record tables).

- [ ] Tests: `test_all_tables_created`; `test_vector_extension_and_hnsw_index` (a 3-row nearest-neighbour query returns the nearest); `test_fulltext_index_used` (`EXPLAIN` shows the GIN index); `test_migrate_is_idempotent`; `test_notify_on_event_insert`.
- [ ] Commit: `feat(stores): postgres schema and migrations`

### Task 3.2: Object store

**Files:** `src/reqagent/stores/objects.py`, `tests/stores/test_objects.py`
**Produces:**

| Function | Behaviour |
| --- | --- |
| `put(key, data, *, write_once=True) -> sha256` | A second write of the same key raises `AlreadyExists` |
| `get(key)`, `exists(key)`, `list(prefix)` | Read and list |
| `move(src, dst)` | Moves an object (staging to package store or quarantine) |
| `make_read_only(prefix)` | Locks a prefix (used by the archive) |

Areas: staging, packages, quarantine, security, case work, snapshots, pages, outputs.
**Covers:** Ingestion — Output: S3 layout (ING-095, ING-235, ING-354); Ingestion — 8.6; Multi-agent T7 and W7 stores.

- [ ] Tests: `test_write_once`; `test_sha256_returned_and_stored`; `test_manifest_written_last` (a helper writes the parts first and the manifest last; a partial package has no manifest); `test_read_only_prefix_rejects_write`.
- [ ] Commit: `feat(stores): local object store`

### Task 3.3: Run, case and task records; events; step records

**Files:** `src/reqagent/stores/{records.py,events.py,step_io.py}`, `tests/stores/test_records.py`
**Produces:**
- `CaseRecords`: `create_case`, `get_case`, `set_case_state`, `add_run`, `get_run`, `set_run_state` (raises on a transition not in `ALLOWED_TRANSITIONS`), `upsert_task`, `set_task_state`, `record_attempt`, `checkpoint(run_id, after_step, next_step, key)`;
- `Events.append(envelope)` (the trigger sends `NOTIFY`), `Events.since(case_id, after_seq)` and `Events.listen()` (`LISTEN case_events`);
- `StepIO.record(...)`, `StepIO.for_case(case_id)` and `StepIO.get(step_io_id)`.

**Covers:** Master — 4.3 Run record and case record; Master — 4.5 Failures (checkpoint fields); D1, D13.

- [ ] Tests: `test_illegal_transition_raises`; `test_attempts_recorded_on_run_not_l1` (D13); `test_checkpoint_has_key_after_next`; `test_events_ordered_and_resumable`; `test_step_io_holds_content_spans_do_not` (paired with the 4.x masking test).
- [ ] Commit: `feat(stores): run, case, task records, events and step records`

### Task 3.4: L0 and L1 memory

**Files:** `src/reqagent/stores/{l0.py,l1.py}`, `tests/stores/test_l0_l1.py`
**Produces:**
- L1 operations: `put_parts`, `get_parts`, `get_case`, `put_brief`, `get_brief`, `put_topics`, `get_topics`, `put_task`, `get_tasks`, `put_open_questions`, `get_open_questions`, `put_result_ref`, `put_feedback`, `get_feedback`, `write_approved` (used by step 10).
- L0 operations: `put_window_plan`, `put_items`, `get_items`, `set_progress` (with the L0 stages), and `clear(run_id)` at run end.

**Covers:** Context — L1 case memory; Context — L0 working memory; Context — Boxes and memories (CTX-015, CTX-016); CTX-254.

- [ ] Tests: `test_l1_ops_match_spec_list` (every operation named in the context spec exists); `test_l0_cleared_at_run_end`; `test_l1_task_has_no_attempts_column` (D13); `test_open_questions_stay_in_l1` (D2).
- [ ] Commit: `feat(stores): L0 and L1`

### Task 3.5: Past data and the two indexes

**Files:** `src/reqagent/stores/{past_data.py,indexes.py}`, `src/reqagent/stores/embeddings.py`, `tests/stores/test_indexes.py`
**Produces:**
- `PastData`: `add_requirement`, `add_decision`, `add_answer`, `get`, plus `seed_from_case(path)` for RC-2026-0098;
- `CaseIndex` and `PastDataIndex`, each with `index(records)`, `keyword(query, filters, k)` (Postgres full-text search: `websearch_to_tsquery`, ranked with `ts_rank_cd`) and `vector(query, filters, k)` (pgvector cosine distance on the HNSW index, `hnsw.iterative_scan = relaxed_order` so filters still return k rows);
- `Embedder.embed(texts)` through Ollama `/v1/embeddings`. A fake embedder is used in tests.

Long records are split with `langchain-text-splitters` before embedding.
**Covers:** CAP-079, CAP-080; Context — Past data (L2) read only; Multi-agent — §4.4 (index side).

- [ ] Tests: `test_keyword_finds_exact_term`; `test_vector_finds_paraphrase` (fake embedder with fixed vectors); `test_filters_by_account_and_status`; `test_past_data_read_only_for_agents` (an agent's connection has no write method); `test_case_and_past_indexes_are_separate`; `test_filtered_vector_search_returns_k` (iterative scan).
- [ ] Commit: `feat(stores): past data, case index and past data index`

### Task 3.6: Agent registry, inbox and audit

**Files:** `src/reqagent/stores/{registry.py,inbox.py,audit.py}`, `tests/stores/test_registry_inbox_audit.py`
**Produces:**
- `AgentRegistry`: `register(definition, by)`, which writes a new version; `get(agent_id, version=None)`; `list()`; `pause(agent_id, by, reason)`; `resume(agent_id, by)`; `is_paused`.
- `Inbox`: `notify(person_or_role, kind, ref, link)`, `for_person(person_id)`, `mark_read`.
- `Audit.write(actor, action, target, detail)`, append-only.

**Covers:** Multi-agent — 3 Defining an agent (registration); Multi-agent — 2.11.5 Roles for people (pause, approvals); GAP-021; GAP-009 (notifications).

- [ ] Tests: `test_register_creates_new_version_not_overwrite`; `test_pause_requires_agent_owner_or_platform_admin`; `test_inbox_by_role_reaches_every_holder`; `test_audit_append_only` (no update or delete method exists).
- [ ] Commit: `feat(stores): agent registry, inbox, audit`

### Task 3.7: Token vault

**Files:** `src/reqagent/stores/vault.py`, `tests/stores/test_vault.py`
**Produces:** `Vault.put(value, kind) -> token`, `Vault.resolve(token, actor) -> value` (only `privacy_owner` or `svc:ingestion` may resolve), and keyed participant IDs. Values are encrypted with Fernet, using the key `vault_key` from the Keychain.
**Covers:** ING-258; Ingestion — Gateway (tokens, participant IDs); GAP-026.

- [ ] Tests: `test_value_not_stored_in_clear`; `test_same_value_same_token_per_case`; `test_resolve_denied_for_agent`.
- [ ] Commit: `feat(stores): encrypted token vault`

---

## Phase 4: Observability, identity, gateways, Guardrails

### Task 4.1: OpenTelemetry tracing, masking, watched signals

**Files:** `src/reqagent/observability/{tracing.py,masking.py,jaeger_read.py,signals.py}`, `tests/observability/test_tracing.py`
**Produces:**
- `setup_tracing(settings)`, which sets the tracer provider with resource `service.name=reqagent` and a batch span processor with the OTLP HTTP exporter to the Collector. It also sets `LangChainInstrumentor` (LangGraph nodes) and `DSPyInstrumentor` (DSPy modules and model calls), with `OPENINFERENCE_HIDE_INPUTS` and `OPENINFERENCE_HIDE_OUTPUTS` true.
- `span(component, **attrs)`, a context manager that ends with a D5 status. Model-call spans carry the model, provider, template ID and version, token counts, repairs and latency.
- `ALLOWED_ATTRIBUTES` and a masking span processor that drops anything else; the Collector applies the same list again.
- One trace per case: the case's `trace_id` becomes the root span context of every run, so all runs and rounds of a case form one trace.
- `JaegerRead.trace(trace_id)` and `JaegerRead.search(case_id)` through Jaeger's query API, used by the API's trace routes.
- `Signals`: stuck runs, deadline misses, failures by reason code, quarantine and Brain-check drop rates, time waiting on people, and load, computed from the Postgres records and events.

**Covers:** Master — 6 Observability (every OBS row); Multi-agent — 2.9 A9 Trace emitter, §9; Consolidation — Observability; D5.

- [ ] Tests:
  - `test_one_trace_per_case` (two runs of one case share the `trace_id`; in-memory exporter);
  - `test_span_attributes_allow_list` (an attribute named `text` is dropped);
  - `test_every_span_has_required_attributes`;
  - `test_openinference_hides_inputs_outputs` (a DSPy call's span has no input or output value);
  - `test_dspy_span_nested_under_langgraph_node`;
  - `test_signals_from_records` (each watched signal from a fixture case's records);
  - `test_trace_reaches_jaeger` (marked `docker`: a span sent through the Collector can be read back from Jaeger's API).
- [ ] Commit: `feat(obs): opentelemetry tracing to collector and jaeger, masking, watched signals`

### Task 4.2: Identity service and grants

**Files:** `src/reqagent/identity/{grants.py,service_identities.py}`, `tests/identity/test_grants.py`
**Produces:** `issue_grant(agent_id, case_id, task_id, roles, bindings, deadline) -> AccessGrant`, a PyJWT EdDSA token with `jti`; `verify(grant, agent_id, case_id, task_id) -> Claims`; `revoke(jti)`. Service identities: `svc:gateway`, `svc:ingestion`, `svc:context`, `svc:orchestrator`, `svc:consolidation`, `svc:publisher`, `svc:review`, and one per agent.
**Covers:** Multi-agent — 2.10 Identity and access; 2.11.4 The access grant; SEC-005, SEC-056, CON-211; D19; GAP-002.

- [ ] Tests:
  - `test_grant_expires_at_deadline`;
  - `test_grant_for_other_task_refused`;
  - `test_revoked_grant_refused`;
  - `test_retry_gets_new_grant`;
  - `test_policy_agent_grant_scoped_to_round` (D19);
  - `test_grant_failure_reason_codes` (each refusal in 2.11.4 maps to its reason).
- [ ] Commit: `feat(identity): grants`

### Task 4.3: Permission check

**Files:** `src/reqagent/identity/permissions.py`, `config/cedar/{schema.json,agents.cedar,people.cedar}`, `tests/identity/test_permissions.py`
**Produces:** `check(principal, action, resource, component) -> Decision(allowed, reason)` through cedarpy. Policies come from the 2.11 tables:
- agent roles: `role:task_runner`, `case_reader`, `feedback_reader`, `past_data_reader`, `live_system_reader`, `web_reader`, `policy_reader`, `model_user`, `safety_check_user`;
- human roles from 2.11.5;
- component bindings from 2.11.3.

**Covers:** Multi-agent — 2.11.1–2.11.3, 2.11.5; Consolidation — Identity and permissions; Master — 4.11 (publisher permissions); D15, D20, D21.

- [ ] Tests:
  - `test_every_binding_row_allowed` (a table-driven test over every row of 2.11.3: the bound component is allowed);
  - `test_wrong_component_refused_with_reason` (`wrong_component`);
  - `test_agents_have_no_write_to_past_data`;
  - `test_read_other_result_only_if_dependency` (D15);
  - `test_snapshot_read_own_task_only` (D20);
  - `test_live_read_bound_to_t3_and_t4` (D21);
  - `test_separation_of_duties` (the author of an agent definition can't approve it; the submitter can't approve their own case, per M8);
  - `test_auditor_read_only`.
- [ ] Commit: `feat(identity): permission policies and check`

### Task 4.4: Model gateway, recorder and replay

**Files:** `src/reqagent/gateways/{model_gateway.py,recorder.py}`, `tests/gateways/test_model_gateway.py`
**Produces:** `ModelGateway.run(module, inputs, *, step, case_id, run_id, part_policies, budget) -> Prediction`. It:
- sets up DSPy (`dspy.LM` for `gemini/…`, `groq/…`, `ollama_chat/…`; `JSONAdapter`; cache on);
- picks the model per step from `models.yaml`;
- applies model policy: a `local_only` part never reaches the gateway, and `model_policy: none` blocks the call;
- reserves and counts the token budget;
- retries on rate-limit with backoff, then falls back to the next provider;
- records each call to `var/recordings/` (request hash → response);
- in replay mode, answers from the recording, or fails with `internal_error: no_recording`.

**Covers:** ORC-037, ING-017, CAP-052, SEC-071, CON-212; Ingestion — Model calls and enforcement; Multi-agent — §4.3 model step (gateway side); the technology selection §2.

- [ ] Tests:
  - `test_local_only_part_never_sent`;
  - `test_budget_exceeded_raises_limit_reached`;
  - `test_rate_limit_falls_back_to_groq` (fake LM raising a rate-limit error);
  - `test_replay_returns_recorded_answer_with_zero_calls`;
  - `test_replay_missing_recording_fails_clearly`;
  - `test_usage_counted_per_step`.
- [ ] Commit: `feat(gateways): model gateway with policy, budgets, fallback, record and replay`

### Task 4.5: Tool gateway and MCP client

**Files:** `src/reqagent/gateways/{tool_gateway.py,mcp_client.py}`, `mock_servers/tickets_mcp.py`, `tests/gateways/test_tool_gateway.py`
**Produces:**
- `ToolGateway.call(tool_name, args, *, grant, component, limits) -> ToolResult`. It enforces the allow-list from `connectors.yaml`, read-only tools, the pinned tool-definition hash, the per-call timeout (20 s), retries (2) with backoff, the per-system rate limit, and the project allow-list (B2).
- `McpClient`, an MCP Python SDK stdio client for the mock server.
- The mock ticket server, `MCPServer`, with the tools `get_issue` and `search_issues` over `tickets.json`.

**Covers:** ORC-038, SEC-070, CAP-116, CAP-117; Multi-agent — §4.5 tool gateway rows; Master — 4.7 (per tool call limits); B2; GAP-014.

- [ ] Tests:
  - `test_get_issue_returns_record` (DLP-482);
  - `test_no_write_tool_exposed`;
  - `test_changed_tool_definition_refused`;
  - `test_timeout_then_retry_then_tool_unavailable`;
  - `test_project_not_allowed_refused`;
  - `test_call_without_grant_refused`.
- [ ] Commit: `feat(gateways): tool gateway, MCP client and mock ticket server`

### Task 4.6: Guardrails Service

**Files:** `src/reqagent/guardrails/{service.py,pii.py,injection.py,hidden_content.py,classes.py}`, `tests/guardrails/test_service.py`
**Produces:**
- `Guardrails.check_buffer(file_record) -> GuardedRecord` (ingestion);
- `Guardrails.check_content(text, context) -> Findings` (T6, W6, C1 `review_comment` parts);
- `Guardrails.check_output(texts) -> StopFindings` (K7).

The checks are personal data (Presidio; tokenised through the vault), injection and jailbreak (the deberta classifier plus rules, cut-off from L6), hidden content (white text, tiny fonts, hidden sheets, speaker notes) and secrets (regex set). Findings are classified into `StoppingClass` plus their owner role from `stopping_classes.yaml`. Models load lazily and unload after use.
**Covers:** ORC-020, ING-014, SEC-073, CON-042, CON-213, CTX-231; Ingestion — 8.5 Guardrails Service; Master — 5.5 (guardrails versus policy marks).

- [ ] Tests:
  - `test_injected_slack_message_quarantined`;
  - `test_hidden_white_text_found`;
  - `test_email_tokenised_not_dropped`;
  - `test_injection_cutoff_from_l6`;
  - `test_output_check_classes_and_owners`;
  - `test_policy_mismatch_is_not_a_stopping_class`.
- [ ] Commit: `feat(guardrails): buffer, content and output checks`

---

## Phase 6: Ingestion layer

### Task 6.0: Ingestion schemas (from `ingestion-layer-spec.md`)

Schema first for the layer: every box's input and output, before any ingestion code.

**Files:** `src/reqagent/ingestion/schemas.py`, `tests/ingestion/test_ingestion_schemas.py`
**Produces:**

| Box (spec section) | Models |
| --- | --- |
| Requirement Sources, Gateway input (§3, §8.1) | `PackageSubmission`, `PackageHeader`, `Metadata`, `FileEntry` |
| Gateway (§8.2) | `RegisteredPackage`, `WorkItem`, `StagedObject`, `VaultToken`, `GatewayCheck` |
| Adapters (§3, §8.3) | `AdapterResult`, `FileRejection`, `AdapterLimits` |
| To-buffer (§4, §8.4) | `FileRecord` (unguarded), `Part`, `PartKind`, `Locator` (one variant per part kind), `LlmContent`, `Coverage` |
| Guardrails Service (§8.5) | `GuardedFileRecord`, `PartState`, `GuardrailFinding` |
| Package store and reject (§4, §8.6, §8.7) | `Manifest`, `StoredPart`, `RejectionReport`, `AuditEntry` |

`PackageIngested` comes from O.0.
**Covers:** Ingestion — Input; Output; Per-file record, parts, part kinds, locators; LLM format of a part; Message envelope, event to orchestrator, rejection report; Worked example hops; 8.1–8.7 (schemas).

- [ ] RED/GREEN `test_examples_claimed[ingestion-layer-spec.md]`: all 17 examples are claimed and validate (hops 0–8 of the worked example).
- [ ] RED/GREEN `test_locator_variant_matches_part_kind`
- [ ] RED/GREEN `test_llm_content_rendering_fields`
- [ ] Done check: `uv run reqagent schemas --check ingestion-layer-spec.md` gives `17/17 claimed and valid`.
- [ ] Commit: `feat(ingestion): schemas from the ingestion spec`

### Task 6.1: Requirement Sources connectors

**Files:** `src/reqagent/ingestion/sources/{upload.py,folder.py,email.py,crm.py,drive.py}`, `tests/ingestion/test_sources.py`
**Produces:** each connector returns a `PackageSubmission`:

| Connector | Input |
| --- | --- |
| `upload` | The API's multipart form |
| `folder` | A folder with `package.json`, used by the CLI and the dataset |
| `email` | An `.eml` file with headers, body and attachments |
| `crm` | A JSON record with notes and attachments |
| `drive` | A JSON list of file IDs mapped to local files |

**Covers:** ORC-015, ING-010, ING-266–ING-274 (8.1 Requirement Sources); GAP-025.

- [ ] Tests: `test_each_connector_produces_valid_submission`; `test_email_attachments_become_files`; `test_upload_requires_submitter_role`.
- [ ] Commit: `feat(ingestion): requirement source connectors`

### Task 6.2: Gateway and staging

**Files:** `src/reqagent/ingestion/{gateway.py,staging.py}`, `tests/ingestion/test_gateway.py`
**Produces:** `Gateway.register(submission) -> RegisteredPackage, list[WorkItem]`. It:
- allocates the IDs (D6, D7) and sets the `trace_id` once per case;
- detects the file type from the bytes;
- checks size, count, pixel and zip-ratio limits;
- optionally runs the malware scan (`not_scanned` when it is off);
- applies model policy by classification (`restricted` gives `none`);
- assigns participant IDs and tokens through the vault;
- detects duplicates by SHA-256;
- stages each file.

**Covers:** ING-011, ORC-017; Ingestion — 8.2 Gateway; Ingestion — Input; Ingestion — Flow and check points; Ingestion — Adapters and limits (limits); GAP-015, GAP-025.

- [ ] Tests:
  - `test_type_from_bytes_not_name` (a `.pdf` that is really a zip is detected);
  - `test_limits_reject_with_reason`;
  - `test_duplicate_file_skipped`;
  - `test_resend_same_package_id_is_retry`;
  - `test_empty_case_id_allocated`;
  - `test_trace_id_reused_for_existing_case`;
  - `test_restricted_sets_model_policy_none`.
- [ ] Commit: `feat(ingestion): gateway and staging`

### Task 6.3: Adapter registry; text, PDF and Office adapters

**Files:** `src/reqagent/ingestion/adapters/{registry.py,text.py,pdf.py,office.py}`, `tests/ingestion/adapters/test_text_pdf_office.py`
**Produces:**
- `AdapterRegistry.for_type(mime) -> Adapter`; each adapter has `Adapter.run(work_item) -> AdapterResult | FileRejection`.
- Parts come with the spec's locators: page and bbox for PDF; sheet and cell range, slide and paragraph for Office.
- The PDF adapter flags hidden text.
- The Office adapter runs `olevba`: a macro gives a `FileRejection` with `unsafe_content`, and the macro is never run.

**Covers:** ING-012, ING-052, ING-055, ING-060; Ingestion — 8.3 Adapters; Ingestion — Per-file record, parts, part kinds, locators.

- [ ] Tests: `test_prd_docx_parts_and_locators`; `test_pdf_tables_extracted`; `test_pdf_hidden_text_flagged`; `test_xlsm_rejected_unsafe_content`; `test_part_kinds_valid`.
- [ ] Commit: `feat(ingestion): adapter registry, text, pdf, office`

### Task 6.4: Email, chat, image and zip adapters

**Files:** `src/reqagent/ingestion/adapters/{email.py,chat.py,image.py,zip.py}`, `tests/ingestion/adapters/test_email_chat_image_zip.py`
**Produces:**

| Adapter | Behaviour |
| --- | --- |
| Email | Removes quoted replies and signatures; inline images become `image` parts |
| Chat | Reads a Slack or Teams JSON export; one part per message with author, time and thread |
| Image | Tesseract OCR text joins the `image` part |
| Zip | Checks paths and size, then sends each file back to the Gateway; produces no parts itself |

**Covers:** ING-066, ING-069, ING-079, ING-083.

- [ ] Tests: `test_email_quoted_reply_removed`; `test_chat_one_part_per_message_with_locator`; `test_image_ocr_text_present`; `test_zip_path_traversal_rejected`; `test_zip_files_reenter_gateway`.
- [ ] Commit: `feat(ingestion): email, chat, image, zip adapters`

### Task 6.5: Audio and video adapters

**Files:** `src/reqagent/ingestion/adapters/{audio.py,video.py}`, `tests/ingestion/adapters/test_audio_video.py`
**Produces:**
- **Audio:** whisper.cpp (model `small`) plus sherpa-onnx diarization give `audio_clip` parts. Each part has a speaker, the participant ID and the start and end time in milliseconds. Transcripts are cached by the file's SHA-256, and the models unload after the step.
- **Video:** ffmpeg extracts the audio for the audio adapter; key frames become `image` parts.

**Covers:** ING-073, ING-076.

- [ ] Tests: `test_kickoff_call_part_0042_quote_and_times` (the quote is within ±0.5 s of 00:14:41.200–00:14:49.900); `test_speakers_mapped_to_participants`; `test_transcript_cached`; `test_video_produces_audio_and_frames`. Mark these `slow`: they run in the full suite and are skipped with `-m "not slow"`.
- [ ] Commit: `feat(ingestion): audio and video adapters`

### Task 6.6: To-buffer, `llm_content` and coverage

**Files:** `src/reqagent/ingestion/{to_buffer.py,llm_content.py,coverage.py}`, `tests/ingestion/test_to_buffer.py`
**Produces:** `ToBuffer.build(adapter_results) -> list[FileRecord]`. It renders `llm_content` per part from the L6 format, then checks coverage per adapter, using the `chars_per_kb` value for each type, and cross-checks the results. When coverage is incomplete, it follows the spec.
**Covers:** ING-013, ORC-019; Ingestion — 8.4 To-buffer; Ingestion — LLM format of a part; Ingestion — Completeness rules and coverage.

- [ ] Tests: `test_llm_content_format_matches_spec_example`; `test_coverage_complete_for_dataset`; `test_incomplete_coverage_flagged`; `test_cross_check_part_counts`.
- [ ] Commit: `feat(ingestion): to-buffer, llm_content and coverage`

### Task 6.7: Buffer check and quarantine

**Files:** `src/reqagent/ingestion/layer.py`, `tests/ingestion/test_buffer_check.py`
**Produces:** each `FileRecord` goes through `Guardrails.check_buffer`. Parts that fail are moved to quarantine with their state, and personal data is tokenised. Files flagged as malware go to the security store.
**Covers:** Ingestion — 8.5 Guardrails Service; ING-354.

- [ ] Tests: `test_injected_message_quarantined_rest_kept`; `test_part_states_after_check`; `test_quarantined_parts_never_reach_model_gateway`.
- [ ] Commit: `feat(ingestion): buffer check and quarantine`

### Task 6.8: Package store, manifest, event and reject

**Files:** `src/reqagent/ingestion/{package_store.py,reject.py}`, `tests/ingestion/test_package_store.py`
**Produces:**
- `PackageStore.upload(records) -> Manifest`: parts are written first and the manifest last.
- It then emits `package.ingested`.
- `Reject.report(rejections) -> RejectionReport` goes to the submitter's inbox and the audit log. A package that is fully rejected emits no event (D9).
- `IngestionLayer.ingest(submission)` joins everything from 6.2 to 6.8.

**Covers:** ING-015, ING-016, ORC-021; Ingestion — Output; Ingestion — 8.6 and 8.7; Ingestion — Message envelope, event to orchestrator, rejection report; Ingestion — Purpose, scope and guarantees; Ingestion — 9; D9.

- [ ] Tests:
  - `test_dataset_package_1_ingests_end_to_end` (the manifest matches the answer key's ingestion section);
  - `test_manifest_last`;
  - `test_event_fields_match_spec`;
  - `test_rejection_report_lists_xlsm`;
  - `test_fully_rejected_package_emits_no_event`.
- [ ] Commit: `feat(ingestion): package store, manifest, event, reject`

### Task 6.9: Stitch S1: Ingestion layer replaces its fake

**Files:** `tests/conformance/test_stitch_s1.py`
**Produces:** `reqagent conformance --real ingestion` runs the conformance scenarios with the real ingestion layer and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s1` (the same contract tests as O.2, now run against the real ingestion layer)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s1` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `test_dataset_packages_give_the_scenario_events` (real ingestion of packages 1 and 2 emits the `package.ingested` events the scenario expects; the rejected `.xlsm` emits nothing)
- [ ] Done check: `uv run reqagent conformance --real ingestion --report` passes.
- [ ] Commit: `test(conformance): stitch S1 ingestion layer`

**Covers:** Master — §3 step 1; Master — 7 Hand-offs (ingestion).

---

## Phase 7: Context layer

### Task 7.0: Context and memory schemas (from `context-layer-spec.md`)

**Files:** `src/reqagent/context/schemas.py`, `src/reqagent/stores/schemas.py`, `tests/context/test_context_schemas.py`
**Produces:**

| Box (spec section) | Models |
| --- | --- |
| C1 Case loader | `LoadedCase` |
| C2 Warm-up | `WarmUp`, `CaseBrief`, `KnownTerms` (`from_glossary`, `from_history`), `PastDataHit`, `PolicyIndex` |
| C3 Prepare | `WindowPlan`, `Window`, `SignalTag`, `FillerMark` |
| C4 Brain pass 1 | `C4Input`, `PassOneItem` (with `structured` reasoning), `C4Check` |
| C5 Brain pass 2 | `C5Input`, `Topic`, `Conflict`, `Need`, `OpenQuestion`, `C5Check` |
| C6 Task builder | `Dispatch` (tasks, `open_question_ids`), using `AgentTask` from O.0 |
| L0 and L1 | One model per record and one typed signature per operation (`put_parts`, `get_case`, `put_brief`, `put_topics`, `put_task`, `put_open_questions`, `put_feedback`, `write_approved` and the rest) |
| Past data (L2) | `PastRequirement`, `PastDecision`, `PastAnswer` |
| Revision and update | `RevisionScope` for `context.revise`; `ApprovedRecords` for `context.update` |

**Covers:** Context — every section (schemas): C1–C6, agent_task format, L1, L0, L6, Past data, First run, Revision round.

- [ ] RED/GREEN `test_examples_claimed[context-layer-spec.md]`: all 34 examples are claimed and validate.
- [ ] RED/GREEN `test_l1_operation_signatures_match_spec_list`
- [ ] RED/GREEN `test_brain_signatures_use_these_models` (the C4 and C5 DSPy signatures take and return exactly these types)
- [ ] Done check: `uv run reqagent schemas --check context-layer-spec.md` gives `34/34 claimed and valid`.
- [ ] Commit: `feat(context): schemas from the context spec`

### Task 7.1: C1 Case loader

**Files:** `src/reqagent/context/c1_loader.py`, `tests/context/test_c1.py`
**Produces:** `load(context_run) -> LoadedCase`.
- It checks whether the case exists with `get_case` (CTX-254).
- It loads the parts into L1.
- `review_comment` parts go through `Guardrails.check_content` first (CTX-231).

**Covers:** Context — C1 Case loader; CTX-009.

- [ ] Tests: `test_new_case_created`; `test_existing_case_parts_appended`; `test_review_comment_checked_by_guardrails`.
- [ ] Commit: `feat(context): C1 case loader`

### Task 7.2: C2 Warm-up

**Files:** `src/reqagent/context/c2_warmup.py`, `tests/context/test_c2.py`
**Produces:** `warm_up(case) -> WarmUp`:
- the case brief from the playbook;
- the glossary, with `known_terms.from_glossary` and `known_terms.from_history`;
- a past data lookup for the account;
- the policy index: the policies that apply by product area and kind.

**Covers:** Context — C2 Warm-up; Master — 5.3 (where policy enters: C2).

- [ ] Tests: `test_brief_from_playbook`; `test_known_terms_two_sources`; `test_policy_index_has_pol_sec_017_and_pol_com_004`; `test_past_data_lookup_finds_rc_2026_0098`.
- [ ] Commit: `feat(context): C2 warm-up`

### Task 7.3: C3 Prepare

**Files:** `src/reqagent/context/c3_prepare.py`, `tests/context/test_c3.py`
**Produces:** `prepare(parts, l6) -> WindowPlan`. It removes duplicates, marks filler, tags signals and builds windows by the sizes in L6. The plan goes into L0.
**Covers:** Context — C3 Prepare.

- [ ] Tests: `test_duplicates_removed`; `test_filler_marked_not_dropped`; `test_windows_cover_every_part_once`.
- [ ] Commit: `feat(context): C3 prepare`

### Task 7.4: C4 Brain pass 1 (DSPy)

**Files:** `src/reqagent/context/brain/{signatures.py,extract.py}`, `src/reqagent/context/c4_extract.py`, `tests/context/test_c4.py`, `tests/recordings/c4/`
**Produces:** `C4Extract` is a DSPy module run once per window through the model step capability. Its reasoning is `structured` (300 tokens, only for items that raise a need), and its output is a list of `PassOneItem`. Code checks then run, with one repair:
- quotes word for word;
- part IDs exist;
- need types are in the catalogue;
- every window is covered.

A coverage failure is retried once and then fails the step (D10).
**Covers:** Context — C4 Brain pass 1 extract; Master — §3.1 Reasoning inside model steps (C4).

- [ ] Tests (replay recordings):
  - `test_items_found_for_dataset` (matches the answer key's items, including `w01-i02` from part 0042);
  - `test_non_verbatim_quote_dropped`;
  - `test_reasoning_only_for_need_items`;
  - `test_coverage_failure_retry_then_fail`.
- [ ] Commit: `feat(context): C4 Brain pass 1`

### Task 7.5: C5 Brain pass 2 (DSPy) under the organise lock

**Files:** `src/reqagent/context/brain/organise.py`, `src/reqagent/context/c5_organise.py`, `tests/context/test_c5.py`
**Produces:** `C5Organise` is a DSPy module with `structured` reasoning (1,500 tokens). It builds topics, conflicts, needs and open questions; confirmation items become `open_questions` (T11-n1). It runs under `OrganiseLock`, and code checks follow.
**Covers:** Context — C5 Brain pass 2 organise; Master — §3.1 (C5).

- [ ] Tests: `test_topics_match_answer_key`; `test_call_vs_prd_conflict_found`; `test_confirmation_becomes_open_question`; `test_lock_held_during_c5_c6`.
- [ ] Commit: `feat(context): C5 Brain pass 2`

### Task 7.6: C6 Task builder and dispatch

**Files:** `src/reqagent/context/c6_tasks.py`, `tests/context/test_c6.py`
**Produces:** `build_tasks(topics, needs, l6) -> list[AgentTask], list[OpenQuestion]`.
- Each need is routed to an agent by the need catalogue; `confirmation` goes to no agent.
- Evidence is selected up to `max_evidence_parts`; beyond that the task records `evidence_truncated` (GAP-024).
- `policies[]` is attached to every task (D14).
- `depends_on` is set.

It returns `context.completed` with task IDs and `open_question_ids` (D2).
**Covers:** Context — C6 Task builder and dispatch; Context — agent_task format; Context — Layer as a whole; Context — First run.

- [ ] Tests:
  - `test_tasks_match_answer_key` (T4, T7, T9 and the rest);
  - `test_confirmation_never_a_task`;
  - `test_every_task_has_policies_list`;
  - `test_evidence_truncated_recorded`;
  - `test_context_completed_ids_only`.
- [ ] Commit: `feat(context): C6 task builder`

### Task 7.7: `context.revise` (scoped)

**Files:** `src/reqagent/context/revise.py`, `tests/context/test_revise.py`
**Produces:** `revise(context_revise) -> ContextCompleted`.
- The Brain runs only for the named topics.
- The feedback parts (`fb-r2-01`) are loaded as `review_comment` parts.
- New tasks are created, for example `task-RC-2026-0142-live-0004` in round 3.

**Covers:** Context — Revision round.

- [ ] Tests: `test_only_named_topics_rerun`; `test_feedback_part_loaded_and_checked`; `test_round3_live_task_created`.
- [ ] Commit: `feat(context): scoped revision`

### Task 7.8: `context.update` and `context.updated` (step 10)

**Files:** `src/reqagent/context/update.py`, `tests/context/test_update.py`
**Produces:** `update(context_update) -> ContextUpdated`.
- It writes the approved requirements, decisions and answers to L1 and to past data.
- It re-indexes the past data index.
- It runs only on approval (GAP-008).

**Covers:** Master — §3 step 10–11; Context — Past data (writer side); GAP-008.

- [ ] Tests: `test_approved_records_in_past_data`; `test_index_finds_new_decision`; `test_not_called_on_close`.
- [ ] Commit: `feat(context): context update on approval`

### Task 7.9: Context layer wrapper, failures, spans, identity

**Files:** `src/reqagent/context/layer.py`, `tests/context/test_layer.py`
**Produces:** `ContextLayer.run`, `.revise` and `.update`. Each:
- runs as the service identity `svc:context` with roles `case_reader`, `case_writer`, `past_data_reader`, `policy_reader`, `model_user` and `safety_check_user`;
- creates spans for C1–C6;
- emits `context.failed` with a reason code and checkpoint on failure (GAP-007).

**Covers:** Context — Layer as a whole; Context — Boxes and memories; GAP-007.

- [ ] Tests: `test_spans_for_each_c_box`; `test_failure_emits_context_failed_with_checkpoint`; `test_context_identity_cannot_write_l6`.
- [ ] Commit: `feat(context): layer wrapper, failures and identity`

### Task 7.10: Stitch S2: Context layer replaces its fake

**Files:** `tests/conformance/test_stitch_s2.py`
**Produces:** `reqagent conformance --real ingestion,context` runs the conformance scenarios with the real context layer and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s2` (the same contract tests as O.2, now run against the real context layer)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s2` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `test_real_tasks_match_scenario_tasks` (C6 builds T4, T7-n1, T7-n2 and T9 with the scenario's `depends_on`; T11 is an open question)
- [ ] RED/GREEN `test_context_revise_and_update_on_real_layer` (arrows 21–24)
- [ ] Done check: `uv run reqagent conformance --real ingestion,context --report` passes.
- [ ] Commit: `test(conformance): stitch S2 context layer`

**Covers:** Master — §3 steps 2–3, 10–11, 13; Master — 7 Hand-offs (context).

---

## Phase 8: Capabilities

Every task here **implements the `Capability` interface** (A.2), with the input and output models defined in A.1. Each adds `test_<name>_meets_capability_interface`: its models are registered, its binding is declared, and the registry validates its inputs and outputs.

### Task 8.2: Model step M1–M5 and reasoning modes

**Files:** `src/reqagent/capabilities/model_step/{m1_prompt.py,m2_call.py,m3_parse.py,m4_validate.py,m5_repair.py,reasoning.py}`, `tests/capabilities/test_model_step.py`
**Produces:** `model.run(template_id@version, inputs)`:

| Component | What it does |
| --- | --- |
| M1 | Builds a DSPy signature from the L6 template, with the reasoning field when the mode is `structured` |
| M2 | Calls the model gateway |
| M3 | Parses the output with the `JSONAdapter` |
| M4 | Validates against the output schema, the quotes and the allowed values |
| M5 | Makes one repair attempt, then fails with `invalid_reply` |

Reasoning modes:
- `structured`: numbered thoughts with refs; they are checked and stored in `reasoning_json`, never used as evidence.
- `internal`: not stored.
- `off`: no reasoning.

Token budgets per step come from L6.
**Covers:** Multi-agent — §4.3 Model step (reasoning modes); §4.3 components M1–M5; Master — §3.1 Reasoning inside model steps; CAP-042–CAP-046.

- [ ] Tests:
  - `test_structured_reasoning_stored_and_checked` (a thought citing a part that doesn't exist fails);
  - `test_internal_reasoning_not_stored`;
  - `test_one_repair_then_invalid_reply`;
  - `test_budget_per_step_from_l6`;
  - `test_template_version_recorded_on_span`.
- [ ] Commit: `feat(capabilities): model step with reasoning modes`

### Task 8.3: Rule engine

**Files:** `src/reqagent/capabilities/rules/{quote_verbatim.py,value_verbatim.py,enum_valid.py,schema_valid.py,coverage.py,time_window.py,policy_rules.py,policy_scope.py,skip_if.py,repeat_if.py,collect.py}`, `tests/capabilities/test_rules.py`
**Produces:** `rules.check(op, inputs)` for each operation, with the inputs and outputs given in §4.8. `policy_rules` runs the `numeric_limit`, `allowed_values` and `forbidden_values` checks; these are final. Text policies are never judged here.
**Covers:** Multi-agent — §4.8 Rule engine; CAP-166–CAP-176, CAP-183, CAP-193, CAP-194; Master — 5.4 (rule-type policies by code).

- [ ] Tests:
  - one test per operation using the spec's example;
  - `test_discount_over_20_does_not_match_pol_com_004`;
  - `test_time_window_previous_calendar_quarter` (case date 2026-11-29 gives 2026-07-01 to 2026-09-30);
  - `test_policy_scope_by_product_area_and_kind`.
- [ ] Commit: `feat(capabilities): rule engine`

### Task 8.4: Retrieval pipeline R1–R7 (case search and past data RAG)

**Files:** `src/reqagent/capabilities/retrieval/{r1_query.py,r2_keyword.py,r3_vector.py,r4_merge.py,r5_filter.py,r6_rerank.py,r7_pack.py,pipeline.py}`, `tests/capabilities/test_retrieval.py`
**Produces:** `case.search` and `past_data.search` run the same pipeline over different indexes:

| Component | What it does |
| --- | --- |
| R1 | Builds a keyword query and a vector query from the request |
| R2 | Searches the Postgres full-text index |
| R3 | Searches the pgvector HNSW index |
| R4 | Merges with reciprocal rank fusion, k = 60 |
| R5 | Filters by account, status, date and access; each dropped item is recorded with its reason |
| R6 | Re-ranks with the bge cross-encoder when enabled; otherwise passes results through and records `skipped` |
| R7 | Packs results up to 8 or 6,000 tokens |

Every stage's candidates and scores are written to `step_io`. This is what the RAG explorer shows.
**Covers:** Multi-agent — §4.4 Retrieval pipeline R1–R7; CAP-002, CAP-003, CAP-012, CAP-013, CAP-091–CAP-097, CAP-190.

- [ ] Tests:
  - `test_t9_finds_rc_2026_0098_decision`;
  - `test_rrf_merge_order`;
  - `test_filter_drops_other_account_with_reason`;
  - `test_rerank_off_by_default_marked_skipped`;
  - `test_pack_limit`;
  - `test_each_stage_recorded_for_explorer`.
- [ ] Commit: `feat(capabilities): retrieval pipeline`

### Task 8.5: Live system call T1–T7

**Files:** `src/reqagent/capabilities/live_system/{t1_resolve.py,t2_args.py,t3_gateway.py,t4_connector.py,t5_normalise.py,t6_check.py,t7_snapshot.py}`, `tests/capabilities/test_live_system.py`
**Produces:** `live_system.read(system, record_ref)`:

| Component | What it does |
| --- | --- |
| T1 | Resolves the tool from `connectors.yaml` |
| T2 | Builds the arguments |
| T3 | Calls through the tool gateway (4.5) |
| T4 | Uses the MCP client |
| T5 | Normalises the response to the fields in `fields_allowed` |
| T6 | Runs the Guardrails content check |
| T7 | Writes a snapshot, keyed by case and task |

**Covers:** Multi-agent — §4.5 Live system call T1–T7 and tool gateway; CAP-004, CAP-014, CAP-114–CAP-120.

- [ ] Tests: `test_dlp_482_read_and_snapshot`; `test_fields_outside_allow_list_dropped`; `test_injected_field_blocked_guardrail_blocked`; `test_snapshot_readable_by_own_task_only`.
- [ ] Commit: `feat(capabilities): live system call`

### Task 8.6: Web research W1–W7

**Files:** `src/reqagent/capabilities/web/{w1_request.py,w2_search.py,w3_allow.py,w4_fetch.py,w5_extract.py,w6_check.py,w7_store.py}`, `src/reqagent/capabilities/web/fixture_search.py`, `tests/capabilities/test_web.py`
**Produces:**
- `public_sources.search` (W1–W3) searches a local index of the fixture site through the tool gateway; SearXNG can be used instead.
- `public_sources.fetch` (W4–W7):

| Component | What it does |
| --- | --- |
| W4 | Fetches the page with httpx, with a timeout |
| W5 | Extracts the content with trafilatura |
| W6 | Runs the Guardrails page check |
| W7 | Writes the page to the page store |

Only allow-listed domains are used.
**Covers:** Multi-agent — §4.6 Web research W1–W7; CAP-005, CAP-015, CAP-141–CAP-147, CAP-192.

- [ ] Tests: `test_search_returns_allow_listed_only`; `test_hidden_injection_page_dropped`; `test_fetched_page_stored_with_hash`; `test_off_list_domain_refused`.
- [ ] Commit: `feat(capabilities): web research`

### Task 8.7: Policy registry read

**Files:** `src/reqagent/capabilities/policy_read.py`, `tests/capabilities/test_policy_read.py`
**Produces:** `policy_registry.read(ids, versions)` returns the full records, including `exception` and `effective_from` (D24). It is read-only.
**Covers:** Multi-agent — §4.7 Policy registry read; CAP-006, CAP-016, CAP-195; Master — 5.1.

- [ ] Tests: `test_full_record_returned`; `test_unknown_policy_fails_reason`; `test_no_write_path`.
- [ ] Commit: `feat(capabilities): policy registry read`

---

## Phase 9: Agents

Every agent **extends `Agent`** (A.3). It supplies only its definition (YAML in L6), `build_reply` and any `extra_checks`; the shell A1–A9 is inherited. `test_every_agent_passes_contract` picks each new subclass up automatically, so no agent is done until it passes `AgentContract`.

### Task 9.3: Precedent Agent (extends `Agent`)

**Files:** `src/reqagent/agents/precedent.py`, `tests/agents/test_precedent.py`
**Produces:** the plan S1–S5:

| Step | What it does |
| --- | --- |
| S1 | `time_window` |
| S2 | `past_data.search` |
| S3 | `case.search` |
| S4 | Model step `precedent_match@1.0.0`, `structured`, 600 tokens |
| S5 | `policy_rules` |

The result is `reqagent.agent.verdicts/1.0`.
**Covers:** Multi-agent — §6.1 (definition, plan and steps, result document); AGT-008, AGT-172–AGT-207.

- [ ] Tests: `test_t9_not_found_without_past_data`; `test_t9_match_after_seed`; `test_result_document_matches_spec_example`.
- [ ] Commit: `feat(agents): precedent agent`

### Task 9.4: Live System Verifier (extends `Agent`)

**Files:** `src/reqagent/agents/live_verifier.py`, `tests/agents/test_live_verifier.py`
**Produces:** the plan S1–S3:

| Step | What it does |
| --- | --- |
| S1 | `live_system.read` |
| S2 | Model step `live_statement_check`, `structured`, 400 tokens |
| S3 | `policy_rules` |

**Covers:** Multi-agent — §6.2; AGT-009, AGT-208–AGT-224.

- [ ] Tests: `test_t4_dlp_482_statement_verdicts`; `test_t7_open_then_done_across_rounds`; `test_unreadable_record_tool_error`.
- [ ] Commit: `feat(agents): live system verifier`

### Task 9.5: External Research Agent (extends `Agent`)

**Files:** `src/reqagent/agents/research.py`, `tests/agents/test_research.py`
**Produces:** the plan S1–S7:

| Step | What it does |
| --- | --- |
| S1 | `case.search` |
| S2 | Model step `research_query_plan@1.0.0`, reasoning `off` |
| S3 | Search |
| S4 | Fetch |
| S5 | Model step `research_draft@1.0.0`, `internal`, 600 tokens |
| S6 | `quote_verbatim` |
| S7 | `policy_rules` |

The result is `term_meaning/1.0`. The agent finishes early when the case itself defines the term.
**Covers:** Multi-agent — §6.3 (definition, plan and steps, result document); AGT-010, AGT-225–AGT-259.

- [ ] Tests: `test_term_defined_in_case_skips_web`; `test_unknown_term_researched_with_citations`; `test_uncited_claim_removed`.
- [ ] Commit: `feat(agents): external research agent`

### Task 9.6: Policy Agent (extends `Agent`)

**Files:** `src/reqagent/agents/policy.py`, `tests/agents/test_policy_agent.py`
**Produces:** the plan S1–S6:

| Step | What it does |
| --- | --- |
| S1 | `policy_registry.read` |
| S2 | `policy_scope` |
| S3 | `policy_rules` |
| S4 | Model step `policy_judge@1.0.0`, `structured`, 400 tokens per requirement |
| S5 | `quote_verbatim` |
| S6 | `collect` marks |

It is called by K6 with a grant scoped to the case and round (D19). Attempts and the deadline are held by K6 (D18, GAP-023). If the deadline is reached, requirements that weren't checked are marked `policy_unchecked` (D32).
**Covers:** Multi-agent — §7 Policy Agent; AGT-011, AGT-260–AGT-291; Master — 5.3, 5.4; D23, D28, D29.

- [ ] Tests:
  - `test_fr07_does_not_match_pol_com_004`;
  - `test_text_policy_judged_with_quotes`;
  - `test_deadline_marks_policy_unchecked`;
  - `test_marks_are_flags_not_blocks`;
  - `test_field_mapping_statement_to_text` (D29).
- [ ] Commit: `feat(agents): policy agent`

### Task 9.7: Register the four agents

**Files:** `config/l6/agents/*.yaml` (final versions), `tests/agents/test_registered_agents.py`
**Produces:** the four agents registered through A.4, each with its eval suite. `AgentsLayer` (A.5) now dispatches to the real classes.

- [ ] RED/GREEN `test_every_agent_passes_contract` (now run over all four, plus `EchoTestAgent` and one `DefinitionAgent`)
- [ ] RED/GREEN `test_dispatch_by_agent_id`
- [ ] RED/GREEN `test_paused_agent_refused` (backs up O.14)
- [ ] Commit: `feat(agents): register the four agents`

### Task 9.8: Stitch S3: Multi-agent layer replaces its fake

**Files:** `tests/conformance/test_stitch_s3.py`
**Produces:** `reqagent conformance --real ingestion,context,agents` runs the conformance scenarios with the real multi-agent layer and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s3` (the same contract tests as O.2, now run against the real multi-agent layer)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s3` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `test_real_agents_settle_each_scenario_task` (answered, not_found or needs_human as the answer key says; usage reported)
- [ ] RED/GREEN `test_failure_scenarios_on_real_agents` (a stopped mock ticket server gives `tool_unavailable` with a checkpoint)
- [ ] Done check: `uv run reqagent conformance --real ingestion,context,agents --report` passes.
- [ ] Commit: `test(conformance): stitch S3 multi-agent layer`

**Covers:** Master — §3 steps 4–5; Master — 4.5; Master — 4.7 (agent and tool limits).

---

## Phase 10: Consolidation layer

### Task 10.0: Consolidation schemas (from `consolidation-layer-spec.md`)

**Files:** `src/reqagent/consolidation/schemas.py`, `tests/consolidation/test_consolidation_schemas.py`
**Produces:**

| Box (spec section) | Models |
| --- | --- |
| K1 Intake | `Intake` |
| K2 Drafter | `K2Input`, `K2Output` (`reqagent.consolidation.k2_output/1.0`), `Requirement`, `Rationale`, `RationaleStep` (`evidence`, `finding`, `policy`, `decision`, `inference`) |
| K3 Checks | `RationaleCheckResult`, `ValueCheckResult` |
| K4 Feedback accounting | `FeedbackResolution` (`addressed` and how, or `not_addressed` and why) |
| K5 Critics | `CriticFinding` |
| K6 Policy Agent stage | `PolicyStageInput` (D27, D29), `PolicyMark` |
| K7, K8 | `GuardrailStop`, `HoldRecord` |
| K9 Document builder | `BRD` and `ERD` canonical JSON (`reqagent.brd/1.0`, `reqagent.erd/1.0`), `DocumentHeader` with `approval`, `Rendition` |
| K10 | `Provenance` (`reqagent.provenance/1.0`), `ReviewPack` (`reqagent.consolidation.review_pack/1.0`: `not_drafted`, `rules_only`, `policy_unchecked`, `allowed_findings`) |
| K11 | uses `ConsolidationCompleted` from O.0 |

**Covers:** Consolidation — every K section (schemas); Requirement and rationale fields; K9 canonical JSON (BRD, ERD); K10; GAP-016.

- [ ] RED/GREEN `test_examples_claimed[consolidation-layer-spec.md]`: all 27 examples are claimed and validate.
- [ ] RED/GREEN `test_requirement_without_why_invalid`
- [ ] RED/GREEN `test_rationale_step_types_enum`
- [ ] Done check: `uv run reqagent schemas --check consolidation-layer-spec.md` gives `27/27 claimed and valid`.
- [ ] Commit: `feat(consolidation): schemas from the consolidation spec`

### Task 10.1: K1 Intake

**Files:** `src/reqagent/consolidation/k1_intake.py`, `tests/consolidation/test_k1.py`
**Produces:** `intake(consolidation_run) -> Intake`. It reads the topics, the agent results, the open questions (from L1; D2), the feedback and the earlier round's requirements. It checks that every task is closed and every result exists.
**Covers:** Consolidation — K1 Intake; Consolidation — §1 The layer as a whole.

- [ ] Tests: `test_intake_round_1_dataset`; `test_missing_result_fails_dependency_failed`; `test_open_questions_read_from_l1`.
- [ ] Commit: `feat(consolidation): K1 intake`

### Task 10.2: K2 Requirement drafter

**Files:** `src/reqagent/consolidation/k2_drafter.py`, `src/reqagent/consolidation/brain/drafter.py`, `tests/consolidation/test_k2.py`
**Produces:** a DSPy module, one call per topic, `structured`. It writes the requirements with:
- `statement`;
- `kind` (FR or NFR);
- `priority`;
- `acceptance_criteria`;
- a rationale whose steps are typed `evidence`, `finding`, `policy`, `decision` or `inference`, each with refs.

`req_id` comes from `req_map` (GAP-018). The output is `reqagent.consolidation.k2_output/1.0`, written to `draft_requirements_r<n>.json` (D27). Estimates are never filled.
**Covers:** Consolidation — K2 Requirement drafter; Consolidation — Requirement and rationale fields; Master — §3.1 Requirement rationale.

- [ ] Tests:
  - `test_fr04_rationale_matches_spec_example_shape`;
  - `test_every_requirement_has_why`;
  - `test_no_estimates`;
  - `test_req_ids_stable_round_2`;
  - `test_one_call_per_topic`.
- [ ] Commit: `feat(consolidation): K2 drafter`

### Task 10.3: K3 Rationale and value checks

**Files:** `src/reqagent/consolidation/k3_checks.py`, `tests/consolidation/test_k3.py`
**Produces:** code checks on each requirement:
- evidence quotes word for word;
- refs exist;
- `rests_on_evidence_or_decision`;
- inference steps cite earlier steps;
- values word for word.

A requirement that fails goes back to K2 once. After that, only the steps that pass are kept and the requirement is marked `unverified` (D3).
**Covers:** Consolidation — K3 Rationale and value checks; Master — §3.1 Requirement rationale (checks).

- [ ] Tests: `test_fabricated_quote_removed`; `test_rebuild_once_then_unverified`; `test_value_not_in_source_fails`.
- [ ] Commit: `feat(consolidation): K3 rationale checks`

### Task 10.4: K4 Feedback accounting

**Files:** `src/reqagent/consolidation/k4_feedback.py`, `tests/consolidation/test_k4.py`
**Produces:** in rounds 2 and later, every feedback item is accounted for as `applied`, `answered` or `not_applied` with a reason. Nothing is dropped silently.
**Covers:** Consolidation — K4 Feedback accounting; CON-197.

- [ ] Tests: `test_every_feedback_item_accounted`; `test_unapplied_has_reason`.
- [ ] Commit: `feat(consolidation): K4 feedback accounting`

### Task 10.5: K5 Critics

**Files:** `src/reqagent/consolidation/k5_critics.py`, `src/reqagent/consolidation/brain/critic.py`, `tests/consolidation/test_k5.py`
**Produces:** rule checks first: vague terms from L6 (D26), testable acceptance criteria, duplicates and conflicts. Then a `structured` model critic. Findings attach to the requirements.
**Covers:** Consolidation — K5 Critics.

- [ ] Tests: `test_vague_term_flagged`; `test_duplicate_requirements_flagged`; `test_critic_findings_have_refs`.
- [ ] Commit: `feat(consolidation): K5 critics`

### Task 10.6: K6 Policy Agent stage

**Files:** `src/reqagent/consolidation/k6_policy.py`, `tests/consolidation/test_k6.py`
**Produces:** K6 calls the Policy Agent (9.6) on the K2–K5 draft, holding its deadline and attempts, and attaches the marks.
**Covers:** Consolidation — K6 Policy Agent; CON-031, CON-211; D18, D27, D32.

- [ ] Tests: `test_marks_attached_to_fr07`; `test_retries_by_k6`; `test_deadline_continues_with_policy_unchecked`.
- [ ] Commit: `feat(consolidation): K6 policy stage`

### Task 10.7: K7 Guardrails check and K8 Hold

**Files:** `src/reqagent/consolidation/{k7_guardrails.py,k8_hold.py}`, `tests/consolidation/test_k7_k8.py`
**Produces:**
- **K7:** `Guardrails.check_output` runs on every text to be published, together with the insider-information terms from L6.
- **K8:** for a stopping class, it emits `consolidation.held`, naming the class and its owner role; the orchestrator's hold (O.6) takes over. Policy mismatch and `unverified` remain marks only.
- **Resume:** after `allow` the run continues at K9. After `fix` the owner's corrected text goes through K7 again.

**Covers:** Consolidation — K7 Guardrails check; Consolidation — Guardrails hold (K8); Master — 4.10; Master — 5.5.

- [ ] Tests: `test_seeded_personal_data_causes_hold`; `test_policy_mark_does_not_hold`; `test_fix_rechecked`; `test_allow_continues`.
- [ ] Commit: `feat(consolidation): K7 guardrails and K8 hold`

### Task 10.8: K9 Canonical JSON

**Files:** `src/reqagent/consolidation/render/json_doc.py`, `tests/consolidation/test_k9_json.py`
**Produces:** `build_brd(...)` and `build_erd(...)` give the canonical JSON in the spec's section order. Each document has:
- the header (`doc_id` without a version, `version`, `status`, `round`, `approval`, D30);
- the requirements, each with its *Why*, evidence, checks and marks;
- open questions, decisions made in review, and a content hash (SHA-256).

**Covers:** Consolidation — K9 Document builder; K9 Canonical JSON (BRD); K9 Canonical JSON (ERD); K9 After approval.

- [ ] Tests: `test_brd_valid_against_schema`; `test_section_order`; `test_hash_stable_for_same_content`; `test_decisions_made_in_review_after_approval`.
- [ ] Commit: `feat(consolidation): K9 canonical json`

### Task 10.9: K9 Markdown and PDF

**Files:** `src/reqagent/consolidation/render/{markdown.py,pdf.py}`, `src/reqagent/consolidation/render/templates/{brd.md.j2,erd.md.j2,doc.css}`, `tests/consolidation/test_k9_render.py`
**Produces:**
- **Markdown:** built with Jinja2 from the canonical JSON only.
- **PDF:** markdown-it-py renders to HTML, then WeasyPrint to an A4 PDF. A draft carries a watermark, and every page shows the document ID, version, status and hash.

**Covers:** K9 Markdown BRD; K9 Markdown ERD; K9 PDF and output.

- [ ] Tests: `test_markdown_matches_spec_rendering_of_brd_v1` (golden file); `test_markdown_built_from_json_only`; `test_pdf_has_watermark_on_draft`; `test_pdf_footer_has_hash`.
- [ ] Commit: `feat(consolidation): K9 markdown and pdf`

### Task 10.10: K10 Provenance, review pack and case source viewer

**Files:** `src/reqagent/consolidation/k10_provenance.py`, `tests/consolidation/test_k10.py`
**Produces:**
- The provenance file: for every requirement, its parts, results, snapshots, pages, prompts with versions, model calls and checks.
- The review pack (`reqagent.consolidation.review_pack/1.0`): the requirements not drafted, the requirements resting on rules only, `policy_unchecked`, the allowed findings, the open questions and the marks.
- Citation links of the form `/cases/{case_id}/parts/{part_id}`, which open the case source viewer (GAP-022).

**Covers:** Consolidation — K10 Provenance and review pack; PUB-091; GAP-022.

- [ ] Tests: `test_every_requirement_traceable_to_parts`; `test_review_pack_lists`; `test_citation_links_well_formed`.
- [ ] Commit: `feat(consolidation): K10 provenance and review pack`

### Task 10.11: K11 Completion, finalize and the layer wrapper

**Files:** `src/reqagent/consolidation/{k11_completion.py,finalize.py,layer.py}`, `tests/consolidation/test_k11_finalize.py`
**Produces:**
- **K11:** emits `consolidation.completed` with `review_pack_key`, `provenance_key`, the renditions and the usage.
- **Finalize:** no model step runs. K7 checks the final texts, and K1, K9, K10 and K11 run to build the closed version (D31).
- **The layer:** runs under `svc:consolidation` with read-only L6 access (D26), emits `consolidation.failed` on failure, and creates spans per K box.

**Covers:** Consolidation — K11 Completion; Closing (`consolidation.finalize`); Identity and permissions; Failures; Observability; Limits; §2 Boxes and flow.

- [ ] Tests:
  - `test_completed_fields`;
  - `test_finalize_makes_no_model_call`;
  - `test_closed_version_status_closed_not_approved`;
  - `test_spans_per_k_box`;
  - `test_consolidation_cannot_write_l6`.
- [ ] Commit: `feat(consolidation): K11, finalize and layer`

### Task 10.12: Stitch S4: Consolidation layer replaces its fake

**Files:** `tests/conformance/test_stitch_s4.py`
**Produces:** `reqagent conformance --real ingestion,context,agents,consolidation` runs the conformance scenarios with the real consolidation layer and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s4` (the same contract tests as O.2, now run against the real consolidation layer)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s4` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `test_real_hold_on_seeded_personal_data` (arrows 10–13 with the real K7 and K8)
- [ ] RED/GREEN `test_real_finalize_for_close_scenario` (arrows 27–28)
- [ ] Done check: `uv run reqagent conformance --real ingestion,context,agents,consolidation --report` passes.
- [ ] Commit: `test(conformance): stitch S4 consolidation layer`

**Covers:** Master — §3 steps 6–7, 7a–7d, 14–15; Master — 4.10.

---

## Phase 11: Publishing, review service, channels

### Task 11.0: Publishing, review and channel schemas

**Files:** `src/reqagent/publishing/schemas.py`, `src/reqagent/review/schemas.py`, `tests/publishing/test_publishing_schemas.py`
**Produces:**
- `VersionEntry`, `ArchiveManifest` (master §4.9 contents), `InboxItem`, `ChannelMessage` (links only, B6), `ReviewSession`, `HoldDecisionForm`, `PlanPreview`.
- `RepositoryRecord` and the publish messages come from O.0.

**Covers:** Master — 4.9, 4.11 (schemas); GAP-005.

- [ ] RED/GREEN `test_channel_message_has_no_document_text_field`
- [ ] RED/GREEN `test_archive_manifest_lists_master_contents`
- [ ] Commit: `feat(publishing): publishing, review and channel schemas`

### Task 11.1: Publisher, document repository and archive

**Files:** `src/reqagent/publishing/{publisher.py,repository.py,archive.py}`, `tests/publishing/test_publishing.py`
**Produces:**
- `Publisher.publish(publish_request) -> PublishCompleted` runs as `svc:publisher` and publishes every version: the draft before review, the approved version and the closed version.
- `Repository` keeps each document's versions with their status and the links to the JSON, Markdown and PDF. It never overwrites a version; a newer one marks the older one `superseded`.
- `Archive.write(case_id)` copies the final record, the documents, the provenance, the reviews, the audit entries and the usage. It writes once and leaves the archive read-only.

Publishing is not a memory update.
**Covers:** Master — 4.11 Publishing and versions; Master — 4.9 (archive contents); PUB-002, PUB-005, PUB-006, PUB-023, PUB-036, PUB-044.

- [ ] Tests:
  - `test_three_versions_kept_for_dataset`;
  - `test_never_overwrite`;
  - `test_superseded_marked`;
  - `test_archive_once_read_only`;
  - `test_publisher_cannot_write_l1_or_past_data`.
- [ ] Commit: `feat(publishing): publisher, repository, archive`

### Task 11.2: Review service

**Files:** `src/reqagent/review/{service.py,plan_preview.py}`, `tests/review/test_service.py`
**Produces:**
- `ReviewService.open(review_request)`.
- `ReviewService.preview_plan(review_id, feedback) -> RevisionPlan`, which uses the rules from O.9.
- `ReviewService.decide(review_id, by, decision, feedback, confirm_plan, close_reason)`, which resumes the graph. It checks the following:
  - the reviewer has `requirement_owner` for the case's area;
  - the reviewer isn't the submitter (M8);
  - each feedback item has a valid type and target;
  - the plan has been confirmed (M15);
  - a `closed` decision has a reason.
- A package arriving during review supersedes it (O.8, O.11).

**Covers:** UI rows in Master — 4.8; UI-004; Master — §1 (human decides); B6, M8, M15; GAP-005, GAP-011.

- [ ] Tests:
  - `test_submitter_cannot_approve_own_case`;
  - `test_invalid_feedback_target_refused`;
  - `test_plan_preview_equals_executed_plan`;
  - `test_decision_resumes_graph`;
  - `test_superseded_review_refuses_decision`.
- [ ] Commit: `feat(review): review service`

### Task 11.3: Channels and inbox

**Files:** `src/reqagent/review/channels.py`, `tests/review/test_channels.py`
**Produces:**
- `Channels.send(kind, to_role_or_person, link)` uses the channels in `channels.yaml`.
- `inbox` (the UI) is always on.
- `email` writes an `.eml` file to `var/outbox/` (there is no SMTP in the prototype).
- `slack` is a stub that writes JSON to `var/outbox/`.
- Every message carries links only, never document text (B6).

**Covers:** Master — §3 steps 8, 7b (channel); GAP-009 (notify owner).

- [ ] Tests: `test_review_request_reaches_inbox_and_outbox`; `test_channel_message_has_no_content`; `test_hold_notifies_class_owner_role`.
- [ ] Commit: `feat(review): channels and inbox`

### Task 11.4: Scripted reviewer

**Files:** `src/reqagent/review/scripted.py`, `tests/review/test_scripted.py`
**Produces:** `ScriptedReviewer(path)` reads `dataset/reviews/<case>/round-n.json` and calls `ReviewService.decide` as the named demo user. It is used by `--review scripted` and by the end-to-end test.
**Covers:** the reproducible sample run (requirements document).

- [ ] Tests: `test_rounds_applied_in_order`; `test_scripted_user_has_reviewer_role`.
- [ ] Commit: `feat(review): scripted reviewer`

### Task 11.5: Stitch S5: the Publisher, archive and review service replace their fakes

**Files:** `tests/conformance/test_stitch_s5.py`
**Produces:** `reqagent conformance --real ingestion,context,agents,consolidation,publishing,review` runs the conformance scenarios with the real publisher, archive and review service and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s5` (the same contract tests as O.2, now run against the real publisher, archive and review service)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s5` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `test_three_versions_and_archive_on_real_publisher` (arrows 15–16, 25–26, 31–32)
- [ ] RED/GREEN `test_scripted_reviewer_drives_rounds` (arrows 17–19 through the real review service)
- [ ] Done check: `uv run reqagent conformance --real ingestion,context,agents,consolidation,publishing,review --report` passes.
- [ ] Commit: `test(conformance): stitch S5 publisher, archive and review service`

**Covers:** Master — §3 steps 7e–7f, 8–9, 11a–11b, 12, 15a–15b, 16–17; Master — 4.8, 4.9, 4.11.

---

## Phase 12: Backend API

### Task 12.0: API schemas and UI types

**Files:** `src/reqagent/api/schemas.py`, `ui/src/api/types.gen.ts` (generated), `tests/api/test_openapi.py`
**Produces:**
- The request and response model of every route in 12.2, built from the registered schemas. No route returns an untyped dictionary.
- `reqagent schemas --openapi` writes `openapi.json`.
- `openapi-typescript` (MIT) generates the UI's TypeScript types from it, so the UI uses the same schemas as the backend.

- [ ] RED/GREEN `test_every_route_has_request_and_response_models`
- [ ] RED/GREEN `test_openapi_generated_and_committed_types_up_to_date`
- [ ] Done check: `pnpm --dir ui exec tsc --noEmit` passes with the generated types.
- [ ] Commit: `feat(api): api schemas and generated ui types`

### Task 12.1: App, sign-in and roles

**Files:** `src/reqagent/api/{app.py,auth.py}`, `tests/api/test_auth.py`
**Produces:**
- A FastAPI app with the endpoints `POST /api/session` (sign in as a demo user from `people.yaml`), `GET /api/me` and `DELETE /api/session`.
- The session is a signed, `HttpOnly` cookie with `SameSite=Strict`.
- `require_role(...)` is a dependency used by every route.
- Every write is recorded in the audit log.

**Covers:** GAP-001; Multi-agent — 2.11.5 Roles for people around an agent.

- [ ] Tests: `test_sign_in_sets_cookie`; `test_route_without_role_403`; `test_audit_on_write`.
- [ ] Commit: `feat(api): app, sign-in and roles`

### Task 12.2: Routes per screen

**Files:** `src/reqagent/api/routes/{cases.py,graph.py,steps.py,retrieval.py,agents.py,reviews.py,holds.py,documents.py,traces.py,evals.py,config.py,parts.py,audit.py,runs.py}`, `tests/api/test_routes.py`
**Produces:**

| Method and path | Role | Returns |
| --- | --- | --- |
| `POST /api/packages` | submitter | Starts ingestion (multipart upload or dataset folder); `{case_id, package_id}` |
| `GET /api/cases`, `GET /api/cases/{id}` | any signed-in | Case records with runs, rounds, state |
| `GET /api/cases/{id}/graph` | any | Section 5 nodes with status, counts, last span per node |
| `GET /api/cases/{id}/steps?component=` | any (content needs `requirement_owner` or `auditor`) | Step records for a node |
| `GET /api/steps/{step_io_id}` | as above | Input, output, checks, reasoning |
| `GET /api/cases/{id}/retrievals` | as above | Each retrieval with R1–R7 stages |
| `GET/POST /api/agents`, `PUT /api/agents/{id}`, `POST /api/agents/{id}/pause`, `.../resume`, `.../approve` | `agent_owner`; pause also `platform_admin` | Registry |
| `GET /api/inbox` | any | Notifications for the signed-in person |
| `GET /api/reviews/{id}`, `POST /api/reviews/{id}/plan-preview`, `POST /api/reviews/{id}/decision` | `requirement_owner` | Review pack, plan preview, decision |
| `GET /api/holds/{id}`, `POST /api/holds/{id}/decision` | class owner role | Hold and decision |
| `GET /api/documents`, `GET /api/documents/{doc_id}/versions`, `GET /api/documents/{doc_id}/versions/{v}.{json,md,pdf}`, `GET /api/documents/{doc_id}/diff?a=&b=` | any | Repository |
| `GET /api/cases/{id}/trace`, `GET /api/signals` | any | The case's trace read from Jaeger's API, with token and call totals per agent and layer from span attributes; watched signals from Postgres; a link to the trace in Jaeger |
| `GET /api/evals`, `POST /api/evals/run`, `GET/POST /api/annotations` | `agent_owner`, `l6_maintainer`, `eval_annotator` | Eval runs, items and annotations |
| `GET /api/config`, `POST /api/config/changes`, `POST /api/config/changes/{id}/approve` | read: any; change: `l6_maintainer`, `policy_owner` | L6, policies, change requests |
| `GET /api/cases/{case_id}/parts/{part_id}` | role check per classification | Case source viewer (GAP-022) |
| `POST /api/runs/{id}/resume` | `platform_admin` | Resume a failed run (GAP-010) |
| `GET /api/audit` | `auditor` | Audit log |

**Covers:** the UI rows of every inventory section; GAP-005, GAP-010, GAP-020, GAP-022.

- [ ] Tests:
  - one happy-path test and one wrong-role test per row of the table (table-driven);
  - `test_graph_has_every_catalogue_node`;
  - `test_part_content_denied_without_role`.
- [ ] Commit: `feat(api): routes for every screen`

### Task 12.3: Live updates over server-sent events

**Files:** `src/reqagent/api/sse.py`, `tests/api/test_sse.py`
**Produces:** `GET /api/cases/{id}/events` sends a server-sent event for each orchestrator event and step record, as `{seq, type, component, status, at}`. It wakes on Postgres `NOTIFY case_events` and resumes from `Last-Event-ID`.
**Covers:** the UI's live flow; Master — 6 (watching where each case is).

- [ ] Tests: `test_stream_sends_events_in_order`; `test_resume_from_last_event_id`; `test_no_content_in_stream`.
- [ ] Commit: `feat(api): live event stream`

---

## Phase 13: React UI

The UI is simple and plain: one layout, a left navigation bar, one route per screen, CSS modules and no design system. It is tested with Vitest and React Testing Library, plus one Playwright smoke test (14.2).

**`ui/` layout:**

| Path | Contents |
| --- | --- |
| `package.json` | React 19, Vite 8 (pinned), React Router, TanStack Query, `@xyflow/react`, react-markdown, react-json-view-lite, Recharts. Dev: Vitest, Testing Library, Playwright |
| `vite.config.ts` | `/api` proxied to `localhost:8000` |
| `src/api/` | `client.ts` (fetch with credentials) and `hooks.ts` (one TanStack Query hook per endpoint) |
| `src/live/useCaseEvents.ts` | `EventSource` with reconnect |
| `src/flow/` | `nodes.ts` (section 5 catalogue: positions and groups), `StatusNode.tsx`, `GroupNode.tsx`, `FlowCanvas.tsx` |
| `src/screens/` | One folder per screen below |
| `src/components/` | `JsonView`, `StatusBadge`, `RoleGate`, `MarkdownDoc`, `Table` |

### Task 13.1: Scaffold, layout, sign-in and role switch

**Files:** `ui/` scaffold, `ui/src/App.tsx`, `ui/src/screens/SignIn/`, `ui/src/components/RoleGate.tsx`, tests under `ui/src/**/__tests__/`
**Produces:**
- a sign-in screen that picks a demo user;
- a header showing the user and their roles;
- `RoleGate`, which hides any action the user's role can't take;
- the left navigation bar with every screen.

- [ ] Tests: `signs in and shows roles`; `role gate hides approve for submitter`.
- [ ] Commit: `feat(ui): scaffold, sign-in, layout`

### Task 13.2: Cases and the live flow diagram

**Files:** `ui/src/screens/Cases/`, `ui/src/screens/Flow/`, `ui/src/flow/*`
**Produces:**
- **Cases list:** state, round, last update and a Resume button for failed runs, shown to `platform_admin` only.
- **Flow screen:** draws every node in section 5 with React Flow.
  - Node colours: waiting grey, running blue, done green, held amber, failed red, skipped dashed.
  - Each node shows its counts: calls, tokens, retries.
  - An edge is animated while a message is in flight.
  - Group nodes expand into their children: an agent into S-steps and A1–A9, and a capability into M, R, T or W boxes.
  - The orchestrator panel shows the run records, the case record, the organise lock and the limits in use.
- Clicking a node opens the component explorer.

**Covers:** the request that every component be visualised; Master — §2, §3; GAP-010.

- [ ] Tests: `renders a node for every catalogue entry`; `node colour follows status events`; `group expands to children`; `clicking a node navigates to the explorer`.
- [ ] Commit: `feat(ui): cases and live flow diagram`

### Task 13.3: Component explorer

**Files:** `ui/src/screens/Explorer/`
**Produces:** for the selected node and run:
- every step record, with a JSON view of its input and output;
- its checks, passed or failed with the reason;
- its reasoning, for `structured` steps;
- its timing, attempt and reason code;
- links to the parts it cites (the case source viewer) and to its span in Jaeger.

Content is shown only to roles allowed to see it.
**Covers:** the input and output of every component, as the specs require.

- [ ] Tests: `shows input and output json`; `shows failed check with reason`; `hides content without role`.
- [ ] Commit: `feat(ui): component explorer`

### Task 13.4: RAG pipeline explorer

**Files:** `ui/src/screens/Retrieval/`
**Produces:** one table per retrieval call:
- the R1 queries;
- the R2 and R3 candidates with their scores;
- the R4 merged rank;
- the items R5 dropped, with the reason;
- the R6 re-rank, or `skipped`;
- the R7 packed results;
- the index used (case or past data).

**Covers:** Multi-agent — §4.4.

- [ ] Tests: `shows each stage`; `shows dropped reasons`.
- [ ] Commit: `feat(ui): rag pipeline explorer`

### Task 13.5: Agent registry

**Files:** `ui/src/screens/Agents/`
**Produces:**
- **List:** each agent's identity, needs, status, version and whether it is paused.
- **Detail:** roles and bindings, capabilities, tools, limits, the reasoning mode per step, the eval suite, the latest eval score and the version history.
- **Register or edit:** a form validated by `POST /api/agents`, which returns the validation errors field by field. It creates a new version.
- **Approve:** for a second `agent_owner`.
- **Pause and resume.**

**Covers:** Multi-agent — 3 Defining an agent; 2.11.5; 2.12 (eval gate); GAP-021.

- [ ] Tests: `register shows field errors for write role`; `approve hidden for author`; `pause toggles status`.
- [ ] Commit: `feat(ui): agent registry`

### Task 13.6: Inbox and review screen

**Files:** `ui/src/screens/Inbox/`, `ui/src/screens/Review/`
**Produces:**
- **Inbox:** review requests, holds and escalations.
- **Review screen:**
  - the published draft as Markdown, with each requirement's *Why* expanded and its marks (`does_not_match_policy`, `unverified`, `policy_unchecked`);
  - the open questions;
  - the review pack lists;
  - citations that open the case source viewer.
- **Typed feedback form:** one row per item, with its type, its target (requirement, open question or topic) and a comment.
- **Revision plan preview:** the plan must be confirmed.
- **Actions:** approve, reject with feedback, or close with a reason.

**Covers:** Master — 4.8; Master — 4.9; UI-004; GAP-005, GAP-011; M8, M15.

- [ ] Tests: `feedback row requires type and target`; `plan preview shown before submit`; `close requires reason`; `submitter cannot approve`.
- [ ] Commit: `feat(ui): inbox and review`

### Task 13.7: Guardrails hold screen

**Files:** `ui/src/screens/Hold/`
**Produces:** a hold shows its class, the finding with the text around it (only the role that owns the class may see this), and the time left before escalation. The class owner chooses `fix` (with edited text) or `allow`, with a reason.
**Covers:** Master — 4.10; Consolidation — Guardrails hold (K8); GAP-009.

- [ ] Tests: `only class owner sees finding`; `fix requires edited text`.
- [ ] Commit: `feat(ui): guardrails hold`

### Task 13.8: Documents and versions

**Files:** `ui/src/screens/Documents/`
**Produces:**
- each document's version history with status (draft, approved, closed, superseded);
- a Markdown view;
- downloads of the JSON, Markdown and PDF;
- a comparison of two versions, line by line on the Markdown.

**Covers:** Master — 4.11; Consolidation — K9.

- [ ] Tests: `lists versions with status`; `diff shows changed requirement`.
- [ ] Commit: `feat(ui): documents`

### Task 13.9: Observability

**Files:** `ui/src/screens/Observability/`
**Produces:**
- the case trace as a span timeline grouped by layer, read from Jaeger through the API;
- calls and tokens against the limits, per agent and per layer (Recharts);
- failures by reason code;
- retries and resumes;
- time spent waiting on people;
- quarantine and Brain-check drop rates;
- stuck runs;
- a link to the trace in Jaeger.

**Covers:** Master — 6 Observability; Multi-agent — §9; Consolidation — Observability.

- [ ] Tests: `timeline renders spans by layer`; `limit bars show used of total`.
- [ ] Commit: `feat(ui): observability`

### Task 13.10: Evals and annotation

**Files:** `ui/src/screens/Evals/`
**Produces:**
- run a suite;
- scores against thresholds;
- the items that differ, with expected and actual output;
- a history of runs;
- the annotation queue: two annotators per item, with their agreement shown.

**Covers:** Multi-agent — 2.12; Consolidation — Evaluation; GAP-019.

- [ ] Tests: `shows failed threshold`; `annotation needs two annotators`.
- [ ] Commit: `feat(ui): evals and annotation`

### Task 13.11: Config and policies

**Files:** `ui/src/screens/Config/`
**Produces:**
- a read-only view of each L6 section, the policy registry, the mock tickets and the fixture pages, with versions;
- a proposed change, shown as a diff;
- approval by a second person;
- the list of eval suites the change will run.

**Covers:** Context — L6; Master — 5; GAP-020.

- [ ] Tests: `proposer cannot approve`; `shows affected suites`.
- [ ] Commit: `feat(ui): config and policies`

### Task 13.12: Submit a package, case source viewer and audit

**Files:** `ui/src/screens/Submit/`, `ui/src/screens/Source/`, `ui/src/screens/Audit/`
**Produces:**
- **Submit:** an upload form for the package header, the metadata and the files, or a choice of a dataset folder. Rejections are shown when the report arrives.
- **Case source viewer:** a part's content with its locator (page, time or cell), after the role check.
- **Audit:** the audit log, filterable, for `auditor`.

**Covers:** Ingestion — 8.1 (upload form), GAP-022, GAP-025; SEC rows on auditing.

- [ ] Tests: `upload posts multipart`; `source viewer denied shows reason`; `audit hidden for non-auditor`.
- [ ] Commit: `feat(ui): submit, source viewer, audit`

### Task 13.13: Stitch S6: the API and UI on the stitched system

**Files:** `tests/conformance/test_stitch_s6.py`
**Produces:** `reqagent conformance --real all` runs the conformance scenarios with the real api and ui and fakes for everything not yet built.

- [ ] RED/GREEN `test_port_contract_on_real_s6` (the same contract tests as O.2, now run against the real api and ui)
- [ ] RED/GREEN `test_g1_still_passes_with_real_s6` (golden sequences, master arrows, state transitions and rules, all still green)
- [ ] RED/GREEN `flow screen shows every arrow of a conformance run` (Vitest with a recorded event stream: each of the 32 arrows lights its edge)
- [ ] RED/GREEN `test_review_and_hold_decided_through_api` (arrows 12 and 18 through the HTTP routes)
- [ ] Done check: `uv run reqagent conformance --real all --report` passes.
- [ ] Commit: `test(conformance): stitch S6 api and ui`

**Covers:** Master — §2, §3 (as shown to people); Master — 6.

---

## Phase 14: End to end

### Task 14.1: Full case, backend

**Files:** `tests/e2e/test_rc_2026_0142.py`
**Produces:** in replay mode with the scripted reviewer, the run:
- ingests package 1;
- holds, then a scripted class owner allows;
- goes through round 1 rejected, round 2 rejected, round 3 approved;
- updates context and past data;
- publishes v1, v2 and v3 and the approved version;
- archives.

Package 2 arrives during round 2 and supersedes that review.

- [ ] Tests:
  - `test_full_case_events_in_spec_order`;
  - `test_answer_key_score_meets_threshold`;
  - `test_three_rounds_and_versions`;
  - `test_past_data_has_approved_records`;
  - `test_archive_read_only`;
  - `test_zero_api_calls_in_replay`;
  - `test_no_content_in_any_span`.
- [ ] Commit: `test(e2e): full RC-2026-0142 case`

### Task 14.2: UI smoke test

**Files:** `ui/e2e/smoke.spec.ts` (Playwright)
**Produces:** with the backend in replay mode, the test signs in, submits the dataset package, watches the flow reach `awaiting_review`, approves as the reviewer, and sees the case reach `done`.

- [ ] Done check: `pnpm --dir ui exec playwright test` gives `1 passed`.
- [ ] Commit: `test(ui): smoke`

### Task 14.3: Unseen input

**Files:** `tests/e2e/test_unseen.py`
**Produces:** `dataset/unseen/pkg-new` runs end to end in live mode, using the API key, with `--review interactive`. It is marked `live` and isn't run in the default suite. Its recording is committed so that it can replay afterwards.

- [ ] Commit: `test(e2e): unseen input`

---

## Phase 15: Evals

### Task 15.1: Golden sets and graders

**Files:** `src/reqagent/evals/{golden.py,graders.py}`, `evals/golden/{c4,c5,precedent,live_system_verifier,external_research,policy,k2,k5}.jsonl`, `tests/evals/test_graders.py`
**Produces:**
- **Code graders:** exact match, set F1, quote verbatim and schema.
- **Model grader:** "reasoning faithful", judged by `gemini-3.8-flash` and recorded.
- **Human grader:** from annotations in Postgres (two annotators per item).
- Golden items are built from the dataset and the answer key.

**Covers:** Multi-agent — 2.12 Evaluation; Consolidation — Evaluation; Master — 8 (eval rows).

- [ ] Tests: `test_set_f1`; `test_quote_grader`; `test_golden_items_valid`.
- [ ] Commit: `feat(evals): golden sets and graders`

### Task 15.2: Harness, suites and reports

**Files:** `src/reqagent/evals/{harness.py,suites.py,reports.py}`, `tests/evals/test_harness.py`
**Produces:**
- `reqagent eval [--suite ...] [--changed]` runs the same agent shell in replay mode (EVL-004).
- The suites are regression, safety, consistency (the same input run three times) and capability, with the thresholds from the specs.
- Reports are written to `var/eval-reports/` and to `eval_runs` and `eval_items` in Postgres.
- `--changed` picks the suites affected by changes to L6 or the agents.

**Covers:** EVL rows; EVL-004, EVL-059; GAP-019.

- [ ] Tests: `test_broken_prompt_fails_regression` (a template with its instructions removed fails); `test_changed_selects_affected_suites`; `test_report_written`.
- [ ] Commit: `feat(evals): harness, suites, reports`

---

## Phase 16: Sample run and submission

### Task 16.1: Record the sample run

**Produces:**
- `uv run reqagent run dataset/cases/RC-2026-0142 --review scripted --record` runs once live.
- `outputs/RC-2026-0142/` holds the BRD and ERD v1, v2, v3 and the approved version (JSON, Markdown and PDF), the provenance, the review packs, the rejection report, `usage.json` and `RUN_SUMMARY.md`.
- The recordings are committed.

- [ ] Done check: `uv run reqagent replay dataset/cases/RC-2026-0142` reproduces `outputs/` with identical hashes.
- [ ] Commit: `chore: sample run outputs and recordings`

### Task 16.2: README and the AI as Digital Labour note

**Files:** `README.md`; `docs/ai-as-digital-labour.md`, rewritten for the current architecture.
**Produces:**
- the README: prerequisites (Docker, uv, Node 24, pnpm, Ollama, Tesseract, ffmpeg, Pango), setup, secrets, the exact commands for the dataset and for new input, the UI, replay, evals, traces in Jaeger, clean, and the data note on the free tier;
- the 1–2 page note.

- [ ] Done check: a fresh clone following the README reaches a replayed `done` case and the UI.
- [ ] Commit: `docs: readme and digital labour note`

### Task 16.3: Clean-up, secret scan and zip

**Produces:**
- `reqagent clean --expired` applies retention.
- A secret scan with `git grep` for the patterns of the key formats finds nothing.
- The zip `FirstName_LastName_PANW_Assignment.zip` is made without `venv/`, `.venv/`, `.env`, `var/` or `node_modules/`.

- [ ] Done check: `unzip -l` shows none of the excluded paths.
- [ ] Commit: `chore: submission package`

---

## Commands

| Command | Does |
| --- | --- |
| `docker compose up -d` | Start Postgres, the OpenTelemetry Collector and Jaeger |
| `uv sync` and `pnpm --dir ui install` | Install |
| `uv run reqagent setup` | Wait for the containers, apply the migrations, pull the embedding model, check Tesseract, ffmpeg and Pango, seed past data from RC-2026-0098 |
| `uv run reqagent secrets set gemini_api_key` (and `groq_api_key`, `vault_key`) | Store secrets in the Keychain |
| `uv run reqagent serve` | Backend, mock ticket system and fixture web |
| `pnpm --dir ui dev` | UI at http://localhost:5173 |
| `uv run reqagent run dataset/cases/RC-2026-0142 --review scripted` | Full run on the dataset |
| `uv run reqagent run <folder> --review interactive` | New input; review in the UI |
| `uv run reqagent replay <case folder>` | Re-run from recordings, no API calls |
| `uv run reqagent eval [--suite <name>] [--changed]` | Evals |
| `uv run reqagent clean [--expired]` | Remove generated state, or apply retention |
| `uv run pytest -q -m "not live and not slow and not docker"` | Fast test suite (needs Postgres) |

## Risks

| Risk | Plan |
| --- | --- |
| Free-tier rate limits mid-run | Limits from AI Studio written into L6; the DSPy cache; backoff; Groq fallback (about one case a day); replay mode for demos |
| Gemini free tier may use prompts for training | Invented data only; tokens in place of personal data; the README says so |
| LangGraph re-runs an interrupted node from its start | Idempotency keys on every side effect (section 4); test O.3 (`test_crash_after_step_5_resumes_at_step_6_without_repeating_side_effects`) |
| LangGraph and DSPy spans may not nest in one trace | Tested in 4.1 (`test_dspy_span_nested_under_langgraph_node`). If they don't nest, the pipeline's own span is set as the current context before each DSPy call |
| Memory on 8 GB during audio | Whisper `small`; one model at a time; transcripts cached; the containers together use about 0.6 GB |
| Jaeger has no LLM-specific views (prompt versions, token cost) | Built in our UI from span attributes and step records (13.9) |
| psycopg is LGPL-3.0 | Used unmodified as a library; no issue for this prototype |
| `langchain.mcp` is beta and `langchain-community` was sunset | Not used; the MCP Python SDK client is used directly |
| Scope against the 4–6 hour bound | The order of phases gives a working end-to-end case at phase 14.1. The UI screens after 13.6 and phase 15 add depth |





---

## Appendix A: Inventory sections to tasks

Every section of the inventory, with its row count and the tasks that implement it. A row is covered when its section is covered; the tasks' tests are written from the section's rows.

| Inventory section | Rows | Tasks |
| --- | --- | --- |
| Master — §1 The rule | 19 | O.3, O.4 |
| Master — §2 Architecture components | 44 | O.4, 13.2, 13.3 (all components: Appendix B), O.2, 13.13 |
| Master — §3 Flow of one case (steps 1–17) | 29 | O.0, O.4, 11.3, 14.1, O.1, O.16, 6.9, 7.10, 9.8, 10.12, 11.5 |
| Master — §3 Message conventions and flow rules | 10 | O.0, O.4, 4.1 |
| Master — §3.1 Reasoning inside model steps | 16 | O.0, 8.2, 7.4, 7.5, 10.2 |
| Master — §3.1 Requirement rationale | 22 | O.0, 10.2, 10.3 |
| Master — §4.1 Orchestrator input and output | 10 | O.0, O.3, O.4, O.2 |
| Master — §4.2 Messages step by step (steps 1–11) | 84 | O.0, O.4 |
| Master — Conflicts | 8 | 1.1 (D1–D8, D4) |
| Master — 4.3 Run record and case record | 81 | O.0, 1.3, 3.1, 3.3, O.3, O.1 |
| Master — 4.4 Rules | 28 | O.0, O.4, O.5, O.11, O.16 |
| Master — 4.5 Failures | 30 | O.0, 1.3, O.13 |
| Master — 4.6 Several packages for one case | 11 | O.0, O.5, O.11 |
| Master — 4.7 Limits | 36 | O.0, 0.3, O.12 |
| Master — 4.8 Review feedback and revision plan | 30 | O.0, O.9, 11.2, 12.2, 13.6, 11.0, 12.0 |
| Master — 4.9 Closing a case and the case archive | 27 | O.0, O.10, 11.1, 13.6, 11.0 |
| Master — 4.10 Guardrails hold during consolidation | 14 | O.0, O.6, O.8, 10.7, 11.3, 13.7 |
| Master — 4.11 Publishing and versions | 41 | O.0, 11.1, 13.8, 11.0 |
| Master — 5 Org policy | 44 | 0.3, 7.2, 8.3, 8.7, 9.6 |
| Master — 6 Observability | 66 | 4.1, 12.3, 13.9, O.15, 13.13 |
| Master — 7 Hand-offs | 10 | O.0, O.4, O.2, 6.9, 7.10, 9.8, 10.12, 11.5, A.5 |
| Master — 8 Decisions | 21 | 1.1, O.4, 15.1 |
| Ingestion — Purpose, scope and guarantees | 9 | 6.0, 6.8 |
| Ingestion — Flow and check points | 15 | 6.0, 6.2, 6.8 |
| Ingestion — Input: package header, metadata, per-file entry | 28 | 6.0, 6.1, 6.2 |
| Ingestion — Adapters and limits | 40 | 6.0, 6.2, 6.3, 6.4, 6.5 |
| Ingestion — Output: outcomes, S3 layout, manifest | 18 | 6.0, 3.2, 6.8 |
| Ingestion — Per-file record, parts, part kinds, locators | 42 | 6.0, 6.3 |
| Ingestion — LLM format of a part (`llm_content`) | 21 | 6.0, 6.6 |
| Ingestion — Message envelope, event to orchestrator, rejection report | 22 | 6.0, 6.8 |
| Ingestion — Completeness rules and coverage | 28 | 6.0, 6.6 |
| Ingestion — Model calls and enforcement | 18 | 6.0, 4.4, 6.2 |
| Ingestion — Worked example hops and message formats (RC-2026-0142) | 59 | 6.0, 2.1, 6.8 |
| Ingestion — 8.1 Requirement Sources | 9 | 6.0, 6.1, 13.12 |
| Ingestion — 8.2 Gateway | 23 | 6.0, 6.2, 3.7 |
| Ingestion — 8.3 Adapters | 16 | 6.0, 6.3, 6.4, 6.5 |
| Ingestion — 8.4 To-buffer | 10 | 6.0, 6.6 |
| Ingestion — 8.5 Guardrails Service (buffer check) | 29 | 6.0, 4.6, 6.7 |
| Ingestion — 8.6 Upload to S3 and 8.7 Reject package | 14 | 6.0, 3.2, 6.8 |
| Ingestion — 9. What changed from the drawing | 7 | 6.0, 6.8 |
| Ingestion — 10. Open decisions | 7 | 1.3 table and Appendix D |
| Ingestion — Conflicts | 3 | 1.1 (D6, D7, D9) |
| Context — Layer as a whole | 9 | 7.0, 7.6, 7.9 |
| Context — Boxes and memories | 14 | 7.0, 3.4, 3.5, 7.9 |
| Context — C1 Case loader | 7 | 7.0, 7.1 |
| Context — C2 Warm-up | 21 | 7.0, 7.2 |
| Context — C3 Prepare | 12 | 7.0, 7.3 |
| Context — C4 Brain pass 1 extract | 32 | 7.0, 7.4 |
| Context — C5 Brain pass 2 organise | 32 | 7.0, 7.5 |
| Context — C6 Task builder and dispatch | 41 | 7.0, 7.6 |
| Context — agent_task format | 23 | 7.0, 7.6 |
| Context — L1 case memory | 12 | 7.0, 3.4 |
| Context — L0 working memory | 7 | 7.0, 3.4 |
| Context — L6 procedural and settings | 20 | 7.0, 0.3, 13.11 |
| Context — Past data (L2) read only | 6 | 7.0, 3.5, 7.8 |
| Context — First run | 55 | 7.0, 7.1–7.6, 7.9 |
| Context — Revision round | 31 | 7.0, 7.7, O.9 |
| Context — Conflicts | 8 | 1.1 (D2, D10–D14) |
| Multi-agent — 1 The layer as a whole | 7 | A.1, 9.7, A.5 |
| Multi-agent — 1.1 Agents and the needs they handle | 13 | A.1, A.4, 9.3–9.6 |
| Multi-agent — 1.2 Rules every agent follows | 22 | A.1, A.3 |
| Multi-agent — 2 Agent anatomy | 17 | A.1, A.3 |
| Multi-agent — 2.1 A1 Task intake | 28 | A.1, A.3 |
| Multi-agent — 2.2 A2 Working context builder | 9 | A.1, A.3 |
| Multi-agent — 2.3 A3 Step runner | 9 | A.1, A.3 |
| Multi-agent — 2.4 A4 Budget meter | 4 | A.1, A.3 |
| Multi-agent — 2.5 A5 Checkpoint store | 5 | A.1, A.3 |
| Multi-agent — 2.6 A6 Reply builder | 3 | A.1, A.3 |
| Multi-agent — 2.7 A7 Reply check | 14 | A.1, A.3 |
| Multi-agent — 2.8 A8 Result writer | 3 | A.1, A.3 |
| Multi-agent — 2.9 A9 Trace emitter | 3 | A.1, A.3, 4.1 |
| Multi-agent — 2.10 Identity and access | 17 | A.1, 4.2, 0.2 |
| Multi-agent — 2.11.1 Permission model | 21 | A.1, 4.3 |
| Multi-agent — 2.11.2 Permission roles for agents | 16 | A.1, 4.3 |
| Multi-agent — 2.11.3 Which component uses which permission | 33 | A.1, 4.3 |
| Multi-agent — 2.11.4 The access grant, with roles and bindings | 17 | A.1, 4.2 |
| Multi-agent — 2.11.5 Roles for people around an agent | 29 | A.1, 4.3, 3.6, O.14, 12.1, 13.1, 13.5 |
| Multi-agent — 2.12 Evaluation | 42 | A.1, 15.1, 15.2, A.4, 13.10 |
| Multi-agent — 3 Defining an agent | 45 | A.1, A.4, 0.3, 13.5 |
| Multi-agent — Conflicts | 14 | 1.1 (D15–D25) |
| Multi-agent — §4.1 What a capability is | 10 | A.1, A.2 |
| Multi-agent — §4.2 How a step calls a capability | 14 | A.1, A.2 |
| Multi-agent — §4.3 Model step (reasoning modes) | 31 | A.1, 8.2 |
| Multi-agent — §4.3 Model step components M1–M5 | 44 | A.1, 8.2, 4.4 |
| Multi-agent — §4.4 Retrieval pipeline R1–R7 | 41 | A.1, 8.4, 3.5, 13.4 |
| Multi-agent — §4.5 Live system call T1–T7 and tool gateway | 36 | A.1, 8.5, 4.5 |
| Multi-agent — §4.6 Web research W1–W7 | 26 | A.1, 8.6 |
| Multi-agent — §4.7 Policy registry read | 6 | A.1, 8.7 |
| Multi-agent — §4.8 Rule engine | 16 | A.1, 8.3 |
| Multi-agent — §5.1 agent.run | 11 | A.1, A.3 |
| Multi-agent — §5.2 agent_task | 8 | A.1, 7.6 |
| Multi-agent — §5.3 agent.completed | 9 | A.1, A.3 |
| Multi-agent — §5.4 Result document | 15 | A.1, A.3 |
| Multi-agent — §6 The agents (general) | 1 | A.1, 9.7 |
| Multi-agent — §6.1 Precedent Agent: definition | 16 | A.1, A.4, 9.3 |
| Multi-agent — §6.1 Precedent Agent: plan and steps | 34 | A.1, 9.3 |
| Multi-agent — §6.1 Precedent Agent: result document | 12 | 9.3, A.1 |
| Multi-agent — §6.2 Live System Verifier | 18 | A.1, 9.4 |
| Multi-agent — §6.3 External Research Agent: definition | 18 | A.1, A.4, 9.5 |
| Multi-agent — §6.3 External Research Agent: plan and steps | 34 | A.1, 9.5 |
| Multi-agent — §6.3 External Research Agent: result document | 5 | 9.5, A.1 |
| Multi-agent — §7 Policy Agent (consolidation layer) | 47 | A.1, 9.6, 10.6 |
| Multi-agent — §8 Failures | 18 | A.1, O.13, A.3 |
| Multi-agent — §9 Observability | 9 | A.1, 4.1, A.3, 13.9 |
| Multi-agent — §10 Open decisions | 6 | Appendix D |
| Consolidation — §1 The layer as a whole | 27 | 10.0, 10.1, 10.11 |
| Consolidation — §2 Boxes and flow | 24 | 10.0, 10.1–10.11 |
| Consolidation — K1 Intake | 18 | 10.0, 10.1 |
| Consolidation — K2 Requirement drafter | 21 | 10.0, 10.2 |
| Consolidation — Requirement and rationale fields | 19 | 10.2, 10.0 |
| Consolidation — K3 Rationale and value checks | 13 | 10.0, 10.3 |
| Consolidation — K4 Feedback accounting | 2 | 10.0, 10.4 |
| Consolidation — K5 Critics | 25 | 10.0, 10.5 |
| Consolidation — K6 Policy Agent | 12 | 10.0, 10.6, 9.6 |
| Consolidation — K7 Guardrails check | 10 | 10.0, 10.7, 4.6 |
| Consolidation — Conflicts | 8 | 1.1 (D26–D32) |
| Consolidation — K9 Document builder | 24 | 10.0, 10.8 |
| Consolidation — K9 Canonical JSON (BRD) | 20 | 10.8, 10.0 |
| Consolidation — K9 Canonical JSON (ERD) | 2 | 10.8, 10.0 |
| Consolidation — K9 Markdown BRD | 11 | 10.0, 10.9 |
| Consolidation — K9 Markdown ERD | 9 | 10.0, 10.9 |
| Consolidation — K9 After approval | 5 | 10.0, 10.8 |
| Consolidation — K9 PDF and output | 4 | 10.0, 10.9 |
| Consolidation — K10 Provenance and review pack | 16 | 10.0, 10.10 |
| Consolidation — K11 Completion | 8 | 10.0, 10.11 |
| Consolidation — Guardrails hold (K8) | 15 | 10.0, 10.7, O.6, O.8, 13.7 |
| Consolidation — Revision rounds | 29 | 10.0, O.9, 10.4, 7.7 |
| Consolidation — Closing (`consolidation.finalize`) | 7 | 10.0, 10.11, O.10 |
| Consolidation — Identity and permissions | 24 | 10.0, 4.2, 4.3, 10.11 |
| Consolidation — Limits | 10 | 10.0, O.12, 10.11 |
| Consolidation — Evaluation | 15 | 10.0, 15.1, 15.2 |
| Consolidation — Failures | 8 | 10.0, O.13, 10.11 |
| Consolidation — Observability | 11 | 10.0, 4.1, 10.11 |
| Consolidation — Open decisions | 6 | Appendix D |
| Possibly missing from the specs | 27 | 1.2 (every GAP) |

## Appendix B: Every component to its task

| ID | Component | Task |
| --- | --- | --- |
| ORC-002 | Orchestrator is the one place that knows where each case is, which tasks are running/waiting/done/failed, a… | 3.3, O.3 |
| ORC-015 | Requirement Sources (feed the ingestion layer) | 6.1 |
| ORC-016 | Ingestion layer: turns a submission of raw files into a stored, parsed, safety-checked evidence package; ta… | 6.8 |
| ORC-017 | Ingestion box: Gateway | 6.2 |
| ORC-018 | Ingestion box: adapters | 6.3, 6.4, 6.5 |
| ORC-019 | Ingestion box: To-buffer | 6.6 |
| ORC-020 | Ingestion box: Guardrails Service | 4.6, 6.7 |
| ORC-021 | Ingestion box: package store | 6.8 |
| ORC-022 | Orchestrator: keeps run records; triggers each layer, sends each agent task, collects every result, decides… | 3.3, O.3 |
| ORC-023 | Context layer (Brain): loads package into case memory, warms up from metadata and past data, finds missing … | 7.1–7.9 |
| ORC-024 | Multi-agent layer: Precedent Agent, Live System Verifier, External Research Agent; each answers its tasks w… | 9.7 |
| ORC-025 | Agent: Precedent Agent (`precedent`) | 9.3 |
| ORC-026 | Agent: Live System Verifier (`live_system_verifier`) | 9.4 |
| ORC-027 | Agent: External Research Agent (`external_research`) | 9.5 |
| ORC-029 | Consolidation layer: combines the case and agents' answers into BRD and ERD; boxes drafter, critics, Policy… | 10.1–10.11 |
| ORC-030 | Policy Agent, inside the Critics + Guardrails stage: marks requirements that do not match a policy | 9.6 |
| ORC-032 | Consolidation box: requirement drafter | 10.2 |
| ORC-033 | Consolidation box: critics | 10.5 |
| ORC-034 | Consolidation box: Guardrails check (stopping classes) | 10.7 |
| CFG-001 | Policy registry: org policies (commercial, security, compliance, data handling, product, delivery), version… | 0.3 |
| UI-004 | Human review: only after consolidation, once everything is done; request reaches the reviewer through a cha… | 11.2, 13.6 |
| PUB-002 | Case archive: final record of every finished case (approved or closed) | 11.1 |
| PUB-005 | Publisher: publishes every version of BRD and ERD (each round's draft, approved, closed final) to the docum… | 11.1 |
| PUB-006 | Document repository: where people read BRD and ERD; keeps every version with its status | 11.1 |
| ORC-035 | Store: L1 case context | 3.4 |
| ORC-036 | Store: past data (L2) | 3.5 |
| CFG-003 | Store: L6 procedural memory | 0.3 |
| ORC-037 | Shared service: model gateway | 4.4 |
| ORC-038 | Shared service: tool gateway (MCP); enforces per-call limits | 4.5 |
| SEC-005 | Shared service: identity service | 4.2 |
| OBS-002 | Shared service: traces and metrics | 4.1 |
| ORC-107 | Orchestrator memory: one run record per case run; holds IDs and statuses only, never content | 3.3, O.3 |
| ORC-176 | Run record: orchestrator memory and checkpoint, one per run | 3.3, O.3 |
| ORC-179 | Case record: one per case; lists the case's runs and rounds | 3.3, O.3 |
| ORC-312 | Organise lock: held by the context layer, shown in the case record as `organise_lock` | O.5, O.11 |
| PUB-023 | Case archive | 11.1 |
| PUB-036 | Document repository (versioned) | 11.1 |
| PUB-044 | Publisher | 11.1 |
| CFG-018 | Policy registry: a separate store outside case context, L6 and past data | 0.3 |
| ORC-431 | Agent names: Precedent Agent, Live System Verifier, External Research Agent, Policy Agent | 9.3–9.6 |
| ING-001 | Ingestion layer: takes one submission of raw files and returns a stored, parsed, safety-checked evidence pa… | 6.8 |
| ING-010 | Requirement Sources (connectors producing package submissions) | 6.1 |
| ING-011 | Gateway (single entry point, rule-based checks) | 6.2 |
| ING-012 | Adapters, one per format, held in an adapter registry | 6.3, 6.4, 6.5 |
| ING-013 | To-buffer (builds LLM-ready buffer, coverage check, renders `llm_content`) | 6.6 |
| ING-014 | Guardrails Service (buffer check) | 4.6, 6.7 |
| ING-015 | Upload to S3 (package store) | 6.8 |
| ING-016 | Reject package | 6.8 |
| ING-017 | Model gateway (shared service; adapters and Guardrails Service call models only through it) | 4.4 |
| ING-052 | Text adapter: MD, TXT; produces `text`, `table` | 6.3 |
| ING-055 | PDF adapter: PDF; produces `text`, `table`, `image` (figures and scanned pages) | 6.3 |
| ING-060 | Office adapter: DOCX, PPTX, XLSX; produces `text`, `table`, `image` | 6.3 |
| ING-066 | Email adapter: EML, MSG; produces `text`, `image` (inline images) | 6.4 |
| ING-069 | Chat export adapter: Slack or Teams JSON; produces `text` | 6.4 |
| ING-073 | Audio adapter: MP3, WAV, M4A; produces `audio_clip` | 6.5 |
| ING-076 | Video adapter: MP4, MOV; produces `video_clip`, `image` (key frames) | 6.5 |
| ING-079 | Image adapter: PNG, JPG; produces `image` | 6.4 |
| ING-083 | Zip adapter: ZIP; produces no parts; unpacks and sends each file back to the Gateway | 6.4 |
| ING-095 | Package store S3 bucket `s3://reqagent-packages/<case_id>/<package_id>/` | 6.8 |
| ING-235 | Staging area `s3://reqagent-staging/<package_id>/<artifact_id>` | 6.2 |
| ING-258 | Encrypted token vault | 3.7 |
| ING-267 | Upload form connector | 6.1 |
| ING-268 | Email connector: the message with headers, body and attachments | 6.1 |
| ING-269 | CRM connector: a record with its notes and attachments | 6.1 |
| ING-270 | Drive connector: file or folder IDs | 6.1 |
| ING-354 | Isolated security bucket for malware review | 6.7 |
| CTX-009 | C1 Case loader (rule-based) | 7.1 |
| CTX-010 | C2 Warm-up (rule-based) | 7.2 |
| CTX-011 | C3 Prepare (rule-based) | 7.3 |
| CTX-012 | C4 Brain pass 1: extract (Brain, once per window) | 7.4 |
| CTX-013 | C5 Brain pass 2: organise (Brain, once per case) | 7.5 |
| CTX-014 | C6 Task builder (rule-based) | 7.6 |
| CTX-015 | L1 case memory: case record, parts, case brief, topics, tasks | 3.4 |
| CTX-016 | L0 working memory: window plan, pass 1 items, progress | 3.4 |
| CFG-059 | L6 procedural memory: playbook, need catalogue, glossary, agent directory, signal rules, limits | 0.3 |
| CTX-017 | Past data (L2): approved results of earlier cases | 3.5 |
| CTX-018 | Policy registry: the org's policies, versioned, owned by the policy teams | 0.3 |
| CTX-231 | Guardrails Service (ingestion) reused by context layer C1 for buffer checks on `review_comment` parts | 4.6, 7.1 |
| AGT-001 | Multi-agent layer: input is `agent.run` from the orchestrator, one per task, carrying one `agent_task` from… | 9.7 |
| AGT-003 | Agents of the layer: Precedent Agent, Live System Verifier, External Research Agent; Policy Agent defined h… | 9.7 |
| AGT-008 | Precedent Agent, ID `precedent`, handles need `prior_decision` | 9.3 |
| AGT-009 | Live System Verifier, ID `live_system_verifier`, handles need `system_state` | 9.4 |
| AGT-010 | External Research Agent, ID `external_research`, handles needs `unknown_term`, `external_fact` | 9.5 |
| AGT-011 | Policy Agent, ID `policy`, handles every requirement in the draft BRD and ERD | 9.6 |
| CAP-001 | Capability: model step | 8.2 |
| CAP-002 | Capability: RAG pipeline over past data | 8.4 |
| CAP-003 | Capability: case search | 8.4 |
| CAP-004 | Capability: live system call (tool calling) | 8.5 |
| CAP-005 | Capability: web research | 8.6 |
| CAP-006 | Capability: policy registry read | 8.7 |
| CAP-007 | Capability: rule engine | 8.3 |
| AGT-036 | Agent shell: same code for every agent; takes task in, builds working context, runs steps, checks reply, wr… | A.3 |
| AGT-040 | A1 Task intake (Rule): input `agent.run`; output intake record or a refusal | A.3 |
| AGT-041 | A2 Working context builder (Rule): input intake record, `agent_task`, case facts, reviewer feedback; output… | A.3 |
| AGT-042 | A3 Step runner (Rule): input plan from definition, working context; output step results | A.3 |
| AGT-043 | A4 Budget meter (Rule): input spend request (model call, tool call, loop); output allowed or refused, and w… | A.3 |
| AGT-044 | A5 Checkpoint store (Store): input state after each step; output checkpoint key; on resume, the state | A.3 |
| AGT-045 | A6 Reply builder (Rule): input step results, definition's reply mapping; output draft result document | A.3 |
| AGT-046 | A7 Reply check (Rule): input draft result, working context, sources; output pass, or the failed checks | A.3 |
| AGT-047 | A8 Result writer (Rule): input checked result; output stored result document and `agent.completed` | A.3 |
| AGT-048 | A9 Trace emitter (Rule): input events from every component; output spans (IDs, counts, statuses, durations) | A.3 |
| SEC-056 | Identity service: issues the access grant that A1 and every capability check | 4.2 |
| EVL-004 | Eval harness: runs the same agent shell in replay mode | 15.2 |
| SEC-068 | Secret store holding connector and model credentials | 0.2 |
| SEC-070 | Tool gateway (enforces access, holds connector credentials) | 4.5 |
| SEC-071 | Model gateway (enforces access, holds model credentials) | 4.4 |
| SEC-073 | Guardrails Service: content checks called by agents (T6, W6) via `call guardrails` | 4.6 |
| CAP-009 | Capability: a shared service doing one kind of work with fixed input and fixed output; each step in an agen… | A.2 |
| CAP-011 | Model step capability, call name `model.run` (internal): one model call with fixed prompt template and outp… | 8.2 |
| CAP-012 | RAG over past data capability, call name `past_data.search`: retrieval over approved results of earlier cases | 8.4 |
| CAP-013 | Case search capability, call name `case.search`: retrieval over this case's parts | 8.4 |
| CAP-014 | Live system call capability, call name `live_system.read`: reads one record from a live system, read-only, … | 8.5 |
| CAP-015 | Web research capability, call names `public_sources.search` and `public_sources.fetch`: searches allow-list… | 8.6 |
| CAP-016 | Policy registry read capability, call name `policy_registry.read`: reads policies by ID and version | 8.7 |
| CAP-017 | Rule engine capability, call name `rules.check` (internal): code checks for quotes, values, enums, schema, … | 8.3 |
| CAP-042 | M1 Prompt builder (Rule) | 8.2 |
| CAP-043 | M2 Model gateway call (Tool) | 8.2 |
| CAP-044 | M3 Output parser (Rule) | 8.2 |
| CAP-045 | M4 Output validator (Rule) | 8.2 |
| CAP-046 | M5 Repair (Rule) | 8.2 |
| CAP-052 | Model gateway: the single way to any model (same as ingestion spec) | 4.4 |
| CAP-079 | Past data index: approved requirements, decisions and answers of earlier cases | 3.5 |
| CAP-080 | Case index: this case's parts | 3.5 |
| CAP-091 | R1 Query builder (Rule) | 8.4 |
| CAP-092 | R2 Keyword retriever (Tool) | 8.4 |
| CAP-093 | R3 Vector retriever (Tool) | 8.4 |
| CAP-094 | R4 Merge (Rule) | 8.4 |
| CAP-095 | R5 Filter (Rule) | 8.4 |
| CAP-096 | R6 Re-ranker (Tool) | 8.4 |
| CAP-097 | R7 Result packer (Rule) | 8.4 |
| CAP-114 | T1 Tool resolver (Rule) | 8.5 |
| CAP-115 | T2 Argument builder (Rule) | 8.5 |
| CAP-116 | T3 Tool gateway (Tool) | 8.5 |
| CAP-117 | T4 Connector (MCP) (Tool) | 4.5, 8.5 |
| CAP-118 | T5 Response normaliser (Rule) | 8.5 |
| CAP-119 | T6 Content check (Tool) | 8.5 |
| CAP-120 | T7 Snapshot writer (Store) | 8.5 |
| CAP-141 | W1 Search request (Rule) | 8.6 |
| CAP-142 | W2 Search via tool gateway (Tool) | 8.6 |
| CAP-143 | W3 Allow-list filter (Rule) | 8.6 |
| CAP-144 | W4 Fetcher (Tool) | 8.6 |
| CAP-145 | W5 Content extractor (Rule) | 8.6 |
| CAP-146 | W6 Page check (Tool) | 8.6 |
| CAP-147 | W7 Page store (Store) | 8.6 |
| CAP-167 | Op `quote_verbatim`: in `quote`, source text; out `passed`, position | 8.3 |
| CAP-168 | Op `value_verbatim`: in value, source text; out `passed` | 8.3 |
| CAP-169 | Op `enum_valid`: in value, allowed values; out `passed` | 8.3 |
| CAP-170 | Op `schema_valid`: in object, schema ID; out `passed`, errors | 8.3 |
| CAP-171 | Op `coverage`: in required IDs, IDs present; out `passed`, missing IDs | 8.3 |
| CAP-172 | Op `time_window`: in time reference, case date; out `from`, `to`, rule used | 8.3 |
| CAP-173 | Op `policy_rules`: in policies, values; out one result per rule-type policy | 8.3 |
| CAP-174 | Op `policy_scope`: in policies + a requirement's product area, kind and fields; out the policies that apply… | 8.3 |
| CAP-175 | Op `skip_if`: in condition, step outputs; out `true`/`false` | 8.3 |
| CAP-176 | Op `repeat_if`: in condition, step outputs; out `true`/`false` | 8.3 |
| AGT-172 | Precedent Agent `precedent` | 9.3 |
| AGT-174 | Precedent S1 Resolve the time reference (rule engine `time_window`) | 9.3 |
| CAP-183 | Rule engine op `time_window` | 8.3 |
| AGT-175 | Precedent S2 Search past data (`rag_past_data`, call `past_data.search`) | 9.3 |
| AGT-178 | Precedent S3 Search this case (`case_search`, call `case.search`) | 9.3 |
| AGT-180 | Precedent S4 Judge the matches (model step, prompt `precedent_match@1.0.0`) | 9.3 |
| AGT-190 | Precedent S5 Check rule-type policies (rule engine `policy_rules`) | 9.3 |
| CAP-190 | Capability `rag_past_data` (RAG + semantic search over past data) | 8.4 |
| AGT-208 | Live System Verifier `live_system_verifier` | 9.4 |
| AGT-209 | LSV S1 Read the record (live system call `live_system.read`) | 9.4 |
| AGT-210 | LSV S2 Check each statement (model step `live_statement_check`) | 9.4 |
| AGT-212 | LSV S3 Check rule-type policies (rule engine `policy_rules`) | 9.4 |
| AGT-225 | External Research Agent `external_research` | 9.5 |
| AGT-228 | ER S1 Look in the case (`case.search`) | 9.5 |
| AGT-230 | ER S2 Plan searches (model step `research_query_plan@1.0.0`) | 9.5 |
| AGT-235 | ER S3 Search public sources (`web_research`, `public_sources.search`) | 9.5 |
| AGT-238 | ER S4 Fetch pages (`web_research`, `public_sources.fetch`) | 9.5 |
| AGT-242 | ER S5 Draft the meaning (model step `research_draft@1.0.0`) | 9.5 |
| AGT-246 | ER S6 Check citations (rule engine `quote_verbatim`) | 9.5 |
| AGT-250 | ER S7 Check rule-type policies (`policy_rules`) | 9.5 |
| CAP-192 | Capability `web_research` with W1–W3 (search) and W4–W7 (fetch, page check) | 8.6 |
| AGT-260 | Policy Agent `policy`, box K6 in consolidation Critics + Guardrails stage | 9.6 |
| AGT-267 | Policy S1 Read the policies (`policy_registry.read`, ids from `input.policy_index`) | 9.6 |
| AGT-268 | Policy S2 Pick the policies for each requirement (rule engine `policy_scope`) | 9.6 |
| AGT-271 | Policy S3 Check rule-type policies (`policy_rules` on pairs where `check.type` is not text) | 9.6 |
| AGT-273 | Policy S4 Judge text policies (model step `policy_judge@1.0.0`) | 9.6 |
| AGT-279 | Policy S5 Check the results (rule engine `quote_verbatim`) | 9.6 |
| AGT-284 | Policy S6 Build the marks (rule engine `collect` over `does_not_match_policy` results) | 9.6 |
| CAP-193 | Rule engine op `policy_scope` | 8.3 |
| CAP-194 | Rule engine op `collect` | 8.3 |
| CAP-195 | Capability `policy_registry_read` (tool `policy_registry.read`) | 8.7 |
| CON-001 | Consolidation layer: turns topics and agent results into BRD and ERD with a checked rationale per requirement | 10.11 |
| CON-025 | K1 Intake (rule) | 10.1 |
| CON-026 | K2 Requirement drafter (model step, `structured`, one call per topic) | 10.2 |
| CON-027 | K3 Rationale and value checks (rule) | 10.3 |
| CON-028 | K4 Feedback accounting (rule, rounds 2+) | 10.4 |
| CON-030 | K5 Critics (rule checks then a `structured` model step) | 10.5 |
| CON-031 | K6 Policy Agent (agent, multi-agent spec §7) | 10.6 |
| CON-032 | K7 Guardrails check (Guardrails Service call, then rule) | 10.7 |
| CON-033 | K8 Hold (rule) | 10.7 |
| CON-034 | K9 Document builder (rule) | 10.8, 10.9 |
| CON-036 | K10 Provenance and review pack (rule) | 10.10 |
| CON-037 | K11 Completion (rule) | 10.11 |
| CON-042 | Guardrails Service (called by K7) | 4.6 |
| CON-160 | K9 Document builder: builds the BRD and the ERD | 10.8, 10.9 |
| PUB-091 | Case source viewer (citation link target that checks reader access) | 10.10, 13.12 |
| CON-162 | K10 Provenance and review pack | 10.10 |
| CON-163 | K11 Completion: emits `consolidation.completed` | 10.11 |
| CON-169 | K8 Hold | 10.7 |
| CON-197 | K4 Feedback accounting (rounds 2+) | 10.4 |
| CON-211 | Identity service: issues the Policy Agent grant scoped to case and round, called by K6 | 4.2, 10.6 |
| CON-212 | Model gateway (via model step M1 / `model.run`): dependency of K2 and K5 | 4.4, 8.2 |
| CON-213 | Guardrails Service: dependency of K7 | 4.6 |
| EVL-059 | Eval harness runs the consolidation golden set and suites | 15.2 |

## Appendix D: Open decisions in the specs

| ID | Open decision | What this plan does |
| --- | --- | --- |
| OPN-001 | How the context layer writes approved results into L1 and L2 (the update spec) comes later | Decided: 7.8 |
| OPN-002 | All limit values are proposals, to be confirmed | Proposed values in limits.yaml (0.3, GAP-013); confirm |
| OPN-003 | "Secrets" and "injected content" stopping classes are proposals, to confirm | Kept as proposed: StoppingClass in 1.3 |
| OPN-004 | How observability data is collected, stored and shown is decided later | Decided: 4.1, 13.9 and the technology selection |
| OPN-005 | Alert thresholds set later, with layer specs and orchestrator limits in L6 | Alert thresholds in limits.yaml; shown in 13.9; confirm |
| OPN-006 | Update spec for `context.update` still to be written | Decided: 7.8 |
| OPN-007 | Human review spec still to be written | Decided: 11.2, 13.6, B6 |
| OPN-008 | Retry count and deadlines per agent (L6): to be set with the orchestrator's limits | Decided: O.12 (3 attempts; 5 / 5 / 15 min) |
| OPN-009 | Transcription: local faster-whisper default with Gemini opt-in where consent allows, or Gemini default? | Superseded: local whisper.cpp only (6.5); no audio is sent to an API |
| OPN-010 | Vision check: small local vision model default with Gemini Flash opt-in (local weaker at hidden instructions). Confirm? | Vision check off; OCR text goes through the text checks (6.4); open for later |
| OPN-011 | Personal data in images: blur what OCR finds (current default) or mark whole part restricted? | Default kept: blur what OCR finds |
| OPN-012 | Limits: are section 3 adapter limits acceptable, or does the scenario need longer calls? | Default limits kept; the dataset call fits |
| OPN-013 | Personal data in text: tokenised in ingestion by the Guardrails Service | Kept: tokenised in ingestion (4.6) |
| OPN-014 | Check placement: shared checks in Gateway, format checks in adapters, buffer check in Guardrails Service | Kept (6.2, 6.3, 6.7) |
| OPN-015 | Content form: typed parts with native media, not text-only | Kept (6.3) |
| OPN-016 | How context is updated later (human answers, approved results) is a separate spec, not yet written | Decided: 7.7, 7.8 |
| OPN-017 | Writing past data belongs to the later update spec | Decided: 7.8 |
| OPN-018 | People role names are proposals, to be matched to the organisation | Used as named in people.yaml; confirm against your organisation |
| OPN-019 | Suite pass rules are proposed | Proposed rules used in 15.2; confirm |
| OPN-020 | Per-agent metric thresholds are proposed | Proposed thresholds used in 15.2; confirm |
| OPN-021 | Update spec that writes the past data index is "to write" | Decided: 7.8 re-indexes |
| OPN-022 | Limit and deadline values proposed here and in architecture overview §4.7 | As OPN-002 |
| OPN-023 | Fixed plans (model never chooses next step or tool) vs agent choosing tools within limits; confirm fixed | Fixed plans (A.3) |
| OPN-024 | Allow-list of public sources: who owns it | Owner: l6_maintainer (allow_lists.yaml) |
| OPN-025 | Re-ranker cost counted as part of the search call, not a model call; confirm | Counted with the search call (8.4) |
| OPN-026 | Owners of the stopping Guardrails classes (architecture overview §5.5) | Owners in stopping_classes.yaml: privacy_owner, security_owner |
| OPN-027 | Hold timeout and escalation: how long a Guardrails hold may wait, and who it escalates to | Decided: 24 h, then platform_admin (GAP-009) |
| OPN-028 | Estimates: who supplies the ERD's estimates; part of the review or a later step | Estimates left empty; the ERD shows them as to be supplied by the requirement_owner after approval |
| OPN-029 | Vague-terms list: who owns it in L6 | Owner: l6_maintainer |
| OPN-030 | Answers amending other topics' requirements (§5.1): confirm, or limit an answer to its own topic | Answers may amend other topics only when the reviewer names the target (11.2 validates targets) |
| OPN-031 | Export formats for BRD and ERD (document tools, ticket system): not in this spec | JSON, Markdown and PDF only; other exports out of scope |
| OPN-032 | Limit values in §8 | As OPN-002 |

## Appendix C: How the plan was checked against the inventory

The checks were run by a script over this plan and the inventory on 2026-11-29.

| Check | Result |
| --- | --- |
| Every inventory section (135, including the gap section) maps to at least one task | Yes; Appendix A |
| Every worked JSON example in the spec files (174) is claimed by a schema task | O.0 (25), A.1 (71), 6.0 (17), 7.0 (34), 10.0 (27); checked by `test_examples_claimed` |
| Every arrow of the master sequence diagram (32) has a test task | Yes; Appendix E, proved at Gate G1 |
| Every one of the 2,688 inventory rows sits in a mapped section | Yes |
| Every component row (208) maps to a task | Yes; Appendix B |
| Every conflict row (41) has a ruling | Yes; section 1.1, D1–D32 |
| Every gap (27) has a prototype decision | Yes; section 1.2 |
| Every open decision (32) has an outcome | Yes; Appendix D |
| Every task named in an appendix exists | Yes; 121 tasks |
| Placeholders ("TBD", "TODO", "similar to Task") | None |
| Tasks traced to the assignment or the platform rather than to a spec row | 0.1 (skeleton), 0.4 (Docker Compose for Postgres, the Collector and Jaeger), 2.2 (dataset), 11.4 (scripted reviewer), 14.2–14.3 (UI smoke test, unseen input), 16.1–16.3 (sample run, README and note, submission) |

**How the tests carry the rows.** A section is covered when its task's tests are written from that section's rows. When a task is started, its implementer reads the rows of the sections it covers in the inventory and turns every RULE, CHECK, LIMIT and FAIL row into a test case or a test-table entry. The tests listed in each task are the minimum.

## Appendix E: The 32 arrows of the master sequence diagram

Numbered as Mermaid's `autonumber` draws them in `docs/img/architecture-orchestrator.mmd`. Every arrow has a test in Phase O.

| # | From | To | Message | Test task |
| --- | --- | --- | --- | --- |
| 1 | Ingestion layer | Orchestrator | package.ingested | O.4 |
| 2 | Orchestrator | Context layer (Brain) | context.run | O.4 |
| 3 | Context layer (Brain) | Orchestrator | context.completed (tasks + policies, open question IDs) | O.4 |
| 4 | Orchestrator | Multi-agent layer | agent.run (live_system_verifier, T4) | O.4, O.5 |
| 5 | Orchestrator | Multi-agent layer | agent.run (external_research, T7-n1) | O.4, O.5 |
| 6 | Orchestrator | Multi-agent layer | agent.run (precedent, T9) | O.4, O.5 |
| 7 | Multi-agent layer | Orchestrator | agent.completed + usage | O.4 |
| 8 | Orchestrator | Multi-agent layer | agent.run (live_system_verifier, T7-n2), released by depends_on | O.5 |
| 9 | Orchestrator | Consolidation layer | consolidation.run (every task closed) | O.4 |
| 10 | Consolidation layer | Orchestrator | consolidation.held | O.6 |
| 11 | Orchestrator | Class owner (privacy, security) | guardrail.review.request | O.6 |
| 12 | Class owner (privacy, security) | Orchestrator | guardrail.review.decided (fix / allow) | O.6 |
| 13 | Orchestrator | Consolidation layer | consolidation.resume | O.6 |
| 14 | Consolidation layer | Orchestrator | consolidation.completed (BRD, ERD as JSON + MD + PDF, review pack, provenance) | O.4 |
| 15 | Orchestrator | Publisher + document repository | publish.request (draft) | O.4, O.7 |
| 16 | Publisher + document repository | Orchestrator | publish.completed (version URL) | O.4, O.7 |
| 17 | Orchestrator | Human review (Slack, email, others) | review.request (links to the published draft) | O.4, O.8 |
| 18 | Human review (Slack, email, others) | Orchestrator | review.decided (approved / rejected with typed feedback / closed) | O.4, O.8 |
| 19 | Orchestrator | Human review (Slack, email, others) | revision.plan (what will be re-run, re-read, reused) | O.9 |
| 20 | Orchestrator | Multi-agent layer | agent.run (re-run, for "recheck") | O.9 |
| 21 | Orchestrator | Context layer (Brain) | context.revise (scoped to the topics concerned) | O.9 |
| 22 | Context layer (Brain) | Orchestrator | context.completed (new tasks in scope only) | O.9 |
| 23 | Orchestrator | Context layer (Brain) | context.update | O.4 |
| 24 | Context layer (Brain) | Orchestrator | context.updated (case context + past data) | O.4 |
| 25 | Orchestrator | Publisher + document repository | publish.request (approved) | O.4, O.7 |
| 26 | Publisher + document repository | Orchestrator | publish.completed (current version) | O.4, O.7 |
| 27 | Orchestrator | Consolidation layer | consolidation.finalize (as it stands, open items marked) | O.10 |
| 28 | Consolidation layer | Orchestrator | consolidation.completed (final) | O.10 |
| 29 | Orchestrator | Publisher + document repository | publish.request (closed) | O.7, O.10 |
| 30 | Publisher + document repository | Orchestrator | publish.completed | O.7, O.10 |
| 31 | Orchestrator | Case archive | archive.write | O.4, O.10 |
| 32 | Case archive | Orchestrator | archive.written (done or closed) | O.4, O.10 |
