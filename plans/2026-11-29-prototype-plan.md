> **Superseded** by [2026-11-29-implementation-plan.md](2026-11-29-implementation-plan.md), the detailed plan (LangGraph, Langfuse, React). Kept for history.

# Prototype Implementation Plan: Enterprise Requirement Analysis Agent

> **Supersedes** `plans/2026-11-27-prototype-plan.md`, which was written for the earlier architecture and a hosted model by default.
> **Source documents:** [architecture overview](../docs/architecture-overview.md), the four layer specs ([ingestion](../docs/ingestion-layer-spec.md), [context](../docs/context-layer-spec.md), [multi-agent](../docs/multi-agent-layer-spec.md), [consolidation](../docs/consolidation-layer-spec.md)), [prototype requirements](../docs/prototype-requirements.md) and [technology selection](../docs/prototype-technology-selection.md). Where this plan and a spec disagree, the spec wins.
> **Format:** tasks, files, checks and commands. **No code is written until it is asked for.** Each task has checkboxes; a task is done only when its checks pass.

**Goal:** a working local prototype of the whole architecture, with a simple UI that shows every component of the flow diagram, its inputs and outputs, agent registration, the RAG pipeline, the review loop and observability, running on an 8 GB M2 with a free hosted LLM API.

**Architecture:** one Python application. A rule-based orchestrator over SQLite drives the four layers through the spec's messages; every model step is a DSPy module; every component emits OpenTelemetry spans to a local span store; a Streamlit UI reads the same stores.

**Tech stack:** Python 3.12, uv, DSPy 3.5, SQLite with FTS5 and sqlite-vec, Ollama for embeddings only, whisper.cpp, sherpa-onnx, Tesseract, Presidio, an injection classifier, the MCP Python SDK, cedarpy, PyJWT, OpenTelemetry with MLflow as the trace viewer, Streamlit, Jinja2, WeasyPrint, pytest. The LLM is the **Gemini API free tier** through DSPy (`gemini-3.5-flash-lite` for most steps, `gemini-3.8-flash` for the harder judging steps), with **Groq's free plan** as the fallback and Ollama `qwen3.5:2b` as an offline last resort.

## Global constraints

- Runs on one machine: macOS 14, Apple M2, 8 GB. Peak memory stays under about 7 GB; local models load one at a time.
- Everything is local and FOSS except the LLM API.
- Every prompt is a DSPy module with a typed signature; no hand-written prompt strings outside DSPy signatures and the L6 templates.
- No secrets in git. The API key lives in the macOS Keychain or an untracked `.env`; `.env.example` lists every variable.
- Every spec rule that says "checked by code" is a function with a test.
- Traces, metrics and logs hold IDs, counts, statuses and reason codes, never content.
- The committed sample run must be reproducible offline with `--replay`.

## A note on effort

The assignment bounds the work to **4–6 hours**. All of this plan is several days of work. Two ways through:

| Path | What is built | Fits 4–6 h? |
| --- | --- | --- |
| **Vertical slice** (phases 0–3, then 4–9 at minimum depth, 10 with three screens, 11–13) | Every component exists and runs end to end on the dataset, most at the simplest fidelity in the requirements document; three UI screens (run and flow, component explorer, review) | Close, if built fast |
| **Full plan** (all phases) | Everything below | No; days |

The plan is ordered so the vertical slice is the first pass through it. Which path to take is your decision.

## File structure

```
pyproject.toml                 dependencies, Python 3.12, console script `reqagent`
.env.example                   every variable, no values for secrets
README.md
config/
  l6/                          playbook, need catalogue, glossary, signal and filler rules,
                               prompt templates, agent definitions, limits, feedback-type rules, channels
  policies/                    policy registry (POL-SEC-017, POL-COM-004)
dataset/
  cases/RC-2026-0142/          package 1, package 2, scripted reviews, answer key
  cases/RC-2026-0098/          earlier approved case (seeds past data)
  mock_systems/tickets.json    DLP-482, DLP-517 (open, then done)
  fixture_web/                 allow-listed pages, one with hidden injected text
  unseen/                      a small new package
src/reqagent/
  core/          envelopes, IDs, settings, errors and reason codes
  stores/        SQLite schema and access (records, L0, L1, past data, vault, spans, outbox), file stores
  orchestrator/  state machine, run and case records, outbox dispatcher, limits, revision plans
  ingestion/     gateway, adapters/, to_buffer, guardrails service, package store, reject
  context/       c1..c6, brain DSPy modules, revision
  agents/        shell (a1..a9), definitions loader, registry, precedent, live_verifier, research
  capabilities/  model_step (DSPy), retrieval, live_system, web_research, policy_registry, rule_engine
  consolidation/ k1..k11, policy_agent, renderers (json, md, pdf)
  review/        scripted reviewer, review service
  publisher/     document repository, archive
  identity/      grants (PyJWT), permission check (cedarpy)
  gateways/      model gateway (DSPy LM config, replay, budgets), tool gateway (MCP client)
  observability/ OpenTelemetry setup, SQLite span exporter, metrics
  evals/         golden sets, DSPy Evaluate runners, reports
  cli.py         commands
ui/              Streamlit app: one module per screen
mock_servers/    MCP ticket server, fixture web server
tests/           mirrors src/
outputs/         committed sample run
```

## Phase 0: Setup

- [ ] **0.1 Project skeleton.** Files: `pyproject.toml`, `.env.example`, `src/reqagent/cli.py`, `tests/`. Pin Python 3.12 with uv.
  Check: `uv sync` installs; `uv run reqagent --help` lists the commands; `uv run pytest` runs (no tests yet).
- [ ] **0.2 Settings and secrets.** Settings from `.env`; the API key from the Keychain (keyring) or `.env`.
  Check: a test fails when the key is missing and the run is not in replay mode; the key never appears in logs.
- [ ] **0.3 Configuration loaders.** L6 and policy registry YAML, validated with Pydantic, versioned by git tag.
  Check: tests load the sample config; an invalid agent definition is rejected with the field named.

## Phase 1: Core, stores, orchestrator

- [ ] **1.1 Envelopes and reason codes** (architecture overview, sections 3 and 4.5). Check: round-trip tests; unknown reason codes rejected.
- [ ] **1.2 SQLite schema:** runs, cases, tasks, checkpoints, outbox, L0, L1 (parts, brief, topics, items, tasks, open questions), past data, vault, spans, metrics; FTS5 and sqlite-vec tables. Check: migrations create every table; FTS5 and sqlite-vec load.
- [ ] **1.3 File stores:** package store (SHA-256 names, manifest last), document repository (`versions.json`, never overwrite), archive (write once, read-only). Check: overwriting a version fails; an archive write twice fails.
- [ ] **1.4 Orchestrator state machine** with run and case states (section 4.3). Check: every transition in the state tables has a test, including `held`, `revising`, `publishing_draft`, `publishing_final`, `closed`.
- [ ] **1.5 Outbox and dispatcher.** Check: a crash between the state change and the send loses nothing (test kills the dispatcher, restarts it); a repeated `message_id` is ignored.
- [ ] **1.6 Limits and budgets** (section 4.7). Check: a task over its limits fails with `limit_reached`; the case budget is reserved when a task is sent.
- [ ] **1.7 Stub layers** that answer every command. Check: a dummy case goes from `package.ingested` to `archive.written`.

## Phase 2: Observability

- [ ] **2.1 OpenTelemetry setup** and the SQLite span exporter; OTLP export to a local MLflow server. Check: one trace per case; spans for every orchestrator step; no content in any attribute (test scans attributes).
- [ ] **2.2 Metrics** (counters per layer, agent, reason code). Check: counters match the stub run.

## Phase 3: Model gateway

- [ ] **3.1 DSPy language-model configuration:** Gemini free tier (two models by step), Groq fallback, Ollama last resort; `JSONAdapter`; DSPy cache on; free-tier limits from AI Studio written into L6. Check: a smoke call with a tiny signature (skipped in CI without a key).
- [ ] **3.2 Model policy, token budgets, usage counting, retry on rate limit, fallback provider.** Check: a `local_only` part never reaches the gateway; a simulated rate-limit response switches to the fallback.
- [ ] **3.3 Record and replay** of every model call. Check: a recorded run replays with zero API calls and the same outputs.
- [ ] **3.4 DSPy call spans** with `mlflow.dspy.autolog()`, joined to the pipeline's own spans in one trace. Check: each model call is a span with model, tokens, latency; repairs show as a second call under the same step.

## Phase 4: Ingestion layer

- [ ] **4.1 Gateway:** type from bytes, limits, model policy, participant IDs, tokens to the vault, duplicates.
- [ ] **4.2 Adapters:** text, PDF, Office with the macro check, email, chat export, image with OCR, zip; audio with whisper.cpp and sherpa-onnx; video through ffmpeg. One module each, in a registry.
- [ ] **4.3 To-buffer:** typed parts, `llm_content`, coverage.
- [ ] **4.4 Guardrails Service:** Presidio, injection classifier and rules, hidden-content checks, quarantine.
- [ ] **4.5 Package store, manifest, `package.ingested`, reject report.**
  Check for the phase: the dataset's package 1 ingests; the `.xlsm` is rejected (`unsafe_content`); the injected Slack message is quarantined; coverage is complete for every accepted file; the answer key's ingestion section passes.

## Phase 5: Context layer

- [ ] **5.1 C1 loader, C2 warm-up** (brief, glossary, past data lookup, policy index).
- [ ] **5.2 C3 prepare:** duplicates, filler, signals, windows.
- [ ] **5.3 C4 and C5 as DSPy modules** with `structured` reasoning (C4 only for items that raise a need), and every code check from the spec.
- [ ] **5.4 C6 task builder:** directory lookup, evidence selection, policies attached, open questions, `depends_on`.
- [ ] **5.5 Revision (`context.revise`)**, scoped.
  Check for the phase: quotes are word for word; the answer key's needs, topics and conflicts are found; T11 is an open question, not a task.

## Phase 6: Identity, tools, mock systems

- [ ] **6.1 Identity service:** grants as PyJWT tokens; cedarpy policies for roles and component bindings (multi-agent spec, sections 2.10–2.11). Check: a call from the wrong component is refused with `wrong_component`; an expired grant is refused.
- [ ] **6.2 Mock MCP ticket server** (`mcp` 2.3, stdio) over `dataset/mock_systems/tickets.json`, read-only tools. Check: `get_issue DLP-482` returns the record; a write tool doesn't exist.
- [ ] **6.3 Tool gateway:** allow-list, read-only, pinned tool definitions (hash), timeout, retries, rate limit. Check: a changed tool definition is refused.
- [ ] **6.4 Fixture web server** and allow-list. Check: the hidden-injection page is dropped by the page check.

## Phase 7: Agents and capabilities

- [ ] **7.1 Capabilities:** model step (M1–M5), retrieval (R1–R7; R6 optional), live system call (T1–T7), web research (W1–W7), policy registry read, rule engine. Each with its own tests on the spec's examples.
- [ ] **7.2 Agent shell A1–A9.** Check: A1 refusals; A5 resume from a checkpoint; A7 checks and one repair.
- [ ] **7.3 Agent definitions and registry:** load from L6, validate, register a new version, pause and resume. Check: a definition with an unknown capability or a write role is refused.
- [ ] **7.4 Precedent Agent, Live System Verifier, External Research Agent** with their plans. Check: T9 returns `not_found` on the first case and a match after case RC-2026-0098 is in past data; T4 and T7 match the answer key.

## Phase 8: Consolidation layer

- [ ] **8.1 K1–K4:** intake, drafter (DSPy, `structured`), rationale and value checks, feedback accounting.
- [ ] **8.2 K5 critics, K6 Policy Agent, K7 Guardrails check, K8 hold.**
- [ ] **8.3 K9 renderers:** canonical JSON, Markdown (Jinja2), PDF (WeasyPrint), with *Why*, checks, marks, evidence table, content hash.
- [ ] **8.4 K10 provenance and review pack, K11 completion; `consolidation.finalize`.**
  Check for the phase: BRD and ERD v1 match the answer key's requirements; FR-07 carries "Does not match policy"; no estimate is filled; the seeded personal-data string causes a hold.

## Phase 9: Review, revision, publishing, closing

- [ ] **9.1 Publisher and document repository:** draft, approved and closed versions; superseding.
- [ ] **9.2 Review service:** typed feedback, approve, reject, close; Guardrails hold decisions.
- [ ] **9.3 Scripted reviewer** replaying rounds 1 and 2 and approval in round 3.
- [ ] **9.4 Revision plans:** consolidate-only, re-run, scoped re-read; context update and past data on approval; archive.
  Check for the phase: the full example runs to `done`; v1, v2, v3 exist in the repository; past data holds the approved records; the archive is read-only.

## Phase 10: UI (Streamlit)

Each screen reads the same SQLite and file stores; nothing in the UI changes the flow except the review and registry screens, which go through the same services as the CLI.

| # | Screen | Shows | Data from |
| --- | --- | --- | --- |
| 10.1 | **Run** | Submit a package (dataset or new folder), choose live or replay, choose scripted or interactive review; the **flow diagram** with each box coloured by status (waiting, running, done, held, failed) as the case moves | Case and run records, span store |
| 10.2 | **Component explorer** | Pick any box of the diagram (Gateway, each adapter, Guardrails, C1–C6, agent steps, capabilities M/R/T/W, K1–K11, Publisher): its exact input, output, checks, reasoning (for `structured` steps) and timing for the selected run | Stored step records, span store |
| 10.3 | **RAG pipeline** | For any search: the query, R2 and R3 candidates with scores, merge, what R5 dropped and why, re-rank, packed results | Retrieval step records |
| 10.4 | **Agent registry** | All agents: identity, needs, roles, capabilities, tools, limits, reasoning modes, eval suite, status; register a new agent from a form (validated against the definition schema), edit as a new version, pause or resume | L6 agent definitions, registry service |
| 10.5 | **Review** | The published draft (Markdown) with each requirement's *Why*, marks and open questions; typed feedback form; the revision plan before it runs; approve, reject, close; Guardrails hold decisions for the class owner | Review pack, review service |
| 10.6 | **Documents** | Version history from the repository with status; view Markdown; download JSON, Markdown, PDF; compare two versions | Document repository |
| 10.7 | **Observability** | The case trace as a timeline of spans; calls and tokens against limits per agent and layer; failures by reason code; retries and resumes; time waiting on people; a link to the same trace in MLflow | Span store, metrics, MLflow |
| 10.8 | **Evals** | Run a suite; scores against thresholds; per-item differences; the answer-key score of the last run | Eval reports |
| 10.9 | **Config** | L6, policy registry, mock tickets, fixture pages, read-only, with their versions | Config files |

- [ ] **10.1–10.3** first (they form the vertical slice with 10.5). Check: the dataset run can be followed live; every box opens to its input and output.
- [ ] **10.4–10.9.** Check: registering an agent with a write role is refused in the form, with the reason.

## Phase 11: Dataset

- [ ] **11.1 Scripts and artifacts** as listed in the requirements document, section 4: call script and audio (two voices), PRD, compliance PDF, Slack export with the injection, mock-up image, macro spreadsheet, email thread, second package, earlier case, mock tickets, fixture pages, policies, L6, scripted reviews, unseen input.
- [ ] **11.2 Answer key.** Check: every planted challenge has an entry; a validator confirms every quote in the answer key occurs in the dataset.

## Phase 12: Evals

- [ ] **12.1 Golden sets** per agent, the Brain (C4 and C5) and consolidation, from the dataset and the answer key.
- [ ] **12.2 `reqagent eval`:** replay mode, suites, thresholds from the specs, report.
  Check: the report is written; a deliberately broken prompt fails the regression suite.

## Phase 13: Sample run and submission

- [ ] **13.1 Full run** on the dataset with the scripted reviewer, recorded; outputs committed to `outputs/`; `RUN_SUMMARY.md`.
- [ ] **13.2 Unseen input** run with the same command.
- [ ] **13.3 README** with prerequisites, setup, run, replay, UI, eval, clean; `.env.example`.
- [ ] **13.4 Rewrite `docs/ai-as-digital-labour.md`** for the current architecture (it still describes the earlier one).
- [ ] **13.5 Clean-clone check, secret scan, zip** `FirstName_LastName_PANW_Assignment.zip` without `venv/` or `.env`.

## Commands (target)

| Command | Does |
| --- | --- |
| `uv sync` | Install |
| `uv run reqagent setup` | Download the embedding and speech models, load config, start nothing |
| `uv run reqagent run dataset/cases/RC-2026-0142 --review scripted` | Full run on the dataset |
| `uv run reqagent run <folder> --review interactive` | Run on new input; review in the UI |
| `uv run reqagent run ... --replay` | Re-run from the recording, no API calls |
| `uv run reqagent ui` | Start the Streamlit UI |
| `uv run reqagent traces` | Start the local MLflow trace viewer |
| `uv run reqagent eval` | Run the eval suites |
| `uv run reqagent clean` | Remove generated state |

## Risks

| Risk | Plan |
| --- | --- |
| Free-tier rate limits during a run | Gemini's per-project limits read from AI Studio into L6; DSPy cache; retry with back-off; Groq fallback (about one case a day); replay mode for demos |
| Free-tier data terms: Gemini's free tier may use prompts for training and human review | Only the invented dataset; tokens instead of personal data; say so in the README; Groq (no retention) for anything sensitive |
| JSON output from the API | `JSONAdapter`, M4 checks, one repair; eval tracks the repair rate |
| Audio processing time and memory | Short call; `base` model option; transcripts cached |
| 4–6 hour bound | The vertical slice first; the decision on depth is yours |
