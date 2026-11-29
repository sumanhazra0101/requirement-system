> **Superseded** by [2026-11-29-prototype-plan.md](2026-11-29-prototype-plan.md). Kept for history; it describes the earlier architecture.

# Prototype Implementation Plan — Enterprise Requirement Analysis Agent

> **Source specs:** [Architecture Design Document](../docs/context-brain-architecture.md) (ADD) and [Agent Design Specifications](../docs/agent-design-specifications.md) (ADS). Where this plan and the ADD disagree, the ADD wins.
> **Format:** tasks, test lists and commands only. **No code is written until explicitly requested.**
> **Tracking:** every task uses checkboxes. Mark a task done only when its tests pass and it is committed.

**Goal:** a working prototype of **everything the architecture contains**, at prototype fidelity:
- multimodal ingestion;
- the Context Brain with vectorization and hybrid RAG;
- the four agents with cross-verification;
- the durable workflow with human checkpoints;
- governance and security controls;
- publishing via MCP and the outbox;
- observability (traces, metrics, SLOs, dashboards, online evals);
- a review web UI;
- the learning loop;
- a dataset, evals and a committed sample run.

It runs on any machine with `uv`, and optionally Docker.

**Default model provider: Google Gemini via API key**, for every tier. Small-tier and embedding models can run locally through Docker Model Runner.

**Approach:**
- **DDD:** one package per bounded context (ADD §5.5).
- **Strict TDD:** red → green → refactor → commit.
- **Deterministic core before LLM agents.**
- **Two run profiles behind identical interfaces**, so every feature works without Docker and the full architecture runs with it.

---

## 1. Environment reality check and model hosting

### 1.1 Target development machine (measured)

| Item | Value | Consequence |
|---|---|---|
| Chip | Apple M2 (arm64), 8 cores | Native arm64 images only; Metal GPU available to Docker Model Runner, **not** to containers |
| Memory | **8 GB** unified | The binding constraint. macOS ~2.5–3 GB; Docker Desktop VM reserves up to ~4.8 GB; local model weights share what is left |
| Disk | 27 GB free | Enough for images (~3 GB) + 2–3 small models |
| Docker | Desktop 28.4, Compose v2.39, **Model Runner v0.1.40** | Local models served natively (Metal) via an OpenAI-compatible API |
| Ollama | Installed (app not running) | Not needed; Model Runner covers local models |

### 1.2 Which models can be hosted locally in Docker (Docker Hub `ai/` catalogue, checked 2026-11-27)

| Role (architecture tier) | Model (`docker model pull …`) | Size | Licence | Fits this machine? |
|---|---|---|---|---|
| Small tier (extraction, triage, classification) | `ai/qwen3:4b-instruct-2507-q4_K_M` | 2.5 GB | Apache-2.0 | ✅ Best local quality. Run alone, or with the Docker stack at reduced VM memory |
| Small tier, lighter | `ai/qwen3.5:2b-q4_K_M` | 1.95 GB | Apache-2.0 | ✅ Comfortable alongside the Docker stack |
| Small tier, alternative | `ai/granite4.1:3b-q4_K_M` | 2.1 GB | Apache-2.0 | ✅ |
| Embeddings (vectorization) | `ai/qwen3-embedding:0.6b` | 0.64 GB | Apache-2.0 | ✅ Multilingual; matches ADR-21 |
| Embeddings, minimal | `ai/nomic-embed-text-v1.5` | 0.27 GB | Apache-2.0 | ✅ |
| Reranker (optional) | `ai/qwen3-reranker:0.6B` | 1.2 GB | Apache-2.0 | ✅ If memory allows (verify rerank API support in Model Runner) |
| Document conversion (optional) | `ai/granite-docling:258M` | 0.52 GB | Apache-2.0 | ✅ |
| Screenshot/UI description (optional) | `ai/qwen3-vl:2B-UD-Q4_K_XL` | 1.95 GB | Apache-2.0 | ✅ One at a time |
| Mid tier (drafting, 64k+ context) | Qwen3.8-27B / Qwen3.6-35B-A3B | ≥ 15–20 GB | Apache-2.0 | ❌ **Not on 8 GB.** Gemini instead |
| Frontier tier (Reconciler, Critic) | Any frontier-class model | ≫ 20 GB | — | ❌ Gemini instead |
| Safety classifier | `ai/granite4.1-guardian` | 5.1 GB | Apache-2.0 | ❌ Heuristics + Gemini instead |

**Decision:**
- **Gemini serves every tier by default**, needing only one API key.
- **Local Docker models are an opt-in per tier** (`TIER_SMALL_PROVIDER=local`, `EMBEDDINGS_PROVIDER=local`).
- On bigger machines the same switch moves more tiers local, with no code change.

### 1.3 Memory budget per profile (8 GB machine)

| Profile | What runs | Approx. memory | Guidance |
|---|---|---|---|
| **lite** | Python app + SQLite + JSONL telemetry + web UI | ~0.5 GB | Default; no Docker needed |
| **lite + local models** | + one ≤ 2.5 GB model + embedding model | ~3–3.5 GB | Fine with Docker Desktop **stopped** |
| **full** | Postgres+pgvector, Temporal + UI, OTel Collector, Jaeger, Prometheus, Grafana, OPA, SeaweedFS, app | ~1.5 GB in the Docker VM | Set Docker Desktop memory to **3 GB**; use Gemini for all tiers |
| **full + local models** | full + `qwen3.5:2b` + `qwen3-embedding:0.6b` | ~4.5–5 GB total | Tight but workable; close other apps |
| Not on 8 GB | Langfuse self-hosted (needs ClickHouse, Redis, object store: ≥ 3–4 GB); Keycloak (~0.7–1 GB) | — | Optional profiles `obs-plus` and `sso` for ≥ 16 GB machines |

### 1.4 Gemini as the default provider

| Tier | Default model (verify with `reqagent doctor --list-models`) | Role |
|---|---|---|
| Small | `gemini-3.5-flash-lite` | Triage, extraction, classification, query rewriting, headers, completeness check |
| Mid | `gemini-3.8-flash` | Precedent, impact, gaps, drafting, revisions, rendering summary |
| Frontier | `gemini-3.1-pro` | Reconciler adjudication, Critic |
| Critic | `gemini-3.1-pro` | The ADD asks for a different model family where available. With Gemini only, this is the same family; `doctor` **warns**. Point `MODEL_CRITIC` at another provider to restore separation. |
| Embeddings | Current Gemini embedding model, as listed by `doctor` | Vectorization |
| Multimodal ingestion | `gemini-3.8-flash` | Audio/video transcription with proposed speaker labels; screenshot and mock-up description; scanned-PDF OCR |

**How Gemini is called:**
- **Access path:** Gemini's **OpenAI-compatible endpoint** (`https://generativelanguage.googleapis.com/v1beta/openai/`) through the model gateway. The rest of the system stays provider-agnostic (ADD ADR-09, ADR-12).
- **Expected cost per case** (list prices checked 2026-11-26, before caching):

  | Configuration | Cost per case |
  |---|---|
  | All tiers on Gemini | ≈ $1.8 (≈ $2.4 after the scheduled 2027 Flash price change) |
  | Small tier on a local Docker model | ≈ $1.4 |

  This is above the ADD's ≤ $1.00 Managed-profile target, which assumes hosted open-weight models. Gemini context caching lowers it. The budget ledger reports actual cost per case.
- **Data terms:** use a **paid** Gemini API tier (or Vertex AI) for any real customer data; the free tier's data terms differ. The bundled dataset is synthetic.

---

## 2. Global constraints

| Constraint | Value |
|---|---|
| Python | ≥ 3.11 (`uv` downloads it if missing) |
| Environment and packaging | `uv`; `uv.lock` committed; dependencies hash-pinned |
| Default install | `uv sync`: core dependencies only; no GPU, no Docker, no model download |
| Optional extra `local-ml` | HHEM (faithfulness), Presidio + spaCy (PII), faster-whisper + pyannote community-1 (local ASR and diarization) |
| Profiles | **lite**: SQLite, local workflow runner, local file object store, Python policy evaluation, JSONL telemetry. **full** (Docker Compose): Postgres + pgvector, Temporal, SeaweedFS (S3), OPA, OTel Collector, Jaeger, Prometheus, Grafana. Same interfaces; repository contract tests run against both. |
| LLM access | Model gateway over OpenAI-compatible APIs: Gemini (default) or Docker Model Runner (local) per tier. DSPy 3.5.x pinned exactly. |
| CLI | One entry point `reqagent` (std-lib `argparse`), run as `uv run reqagent …` |
| Web UI | FastAPI + Jinja2 + HTMX (server-rendered; no Node build). Served by `reqagent ui serve` |
| Licences | Permissive only, per ADD §12.7. Grafana (AGPL) is used unmodified as an internal tool and never redistributed. |
| Tests | `pytest`; **no network, no API keys**; LLM and embeddings replaced by deterministic fakes. Docker-dependent contract tests are marked `docker` and skipped when Docker is unavailable. |
| Secrets | `.env` git-ignored; `.env.example` documents every variable |

### 2.1 Environment variables (`.env.example`)

| Variable | Purpose | Default |
|---|---|---|
| `REQAGENT_PROFILE` | `lite` or `full` | `lite` |
| `REQAGENT_DB` | lite: SQLite path · full: Postgres DSN | `.reqagent/brain.db` |
| `REQAGENT_OBJECT_STORE` | lite: folder · full: S3 URL (SeaweedFS) | `.reqagent/objects` |
| `REQAGENT_TENANT_KEY` | HMAC key for PII tokens | dev key (`doctor` warns) |
| `GEMINI_API_KEY` | Gemini API key | — (required) |
| `GEMINI_BASE_URL` | OpenAI-compatible endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `MODEL_SMALL`, `MODEL_MID`, `MODEL_FRONTIER`, `MODEL_CRITIC`, `MODEL_MULTIMODAL` | Model per tier | see §1.4 |
| `TIER_SMALL_PROVIDER`, `TIER_MID_PROVIDER`, `TIER_FRONTIER_PROVIDER` | `gemini` or `local` | `gemini` |
| `LOCAL_MODEL_BASE_URL` | Docker Model Runner endpoint (host) | `http://localhost:12434/engines/v1` |
| `LOCAL_MODEL_SMALL` | Local small-tier model | `ai/qwen3:4b-instruct-2507-q4_K_M` |
| `EMBEDDINGS_PROVIDER` | `none`, `gemini`, `local`, or `fastembed` (`local-ml`) | `gemini` |
| `EMBEDDINGS_MODEL` | Embedding model | Gemini: as listed by `doctor`; local: `ai/qwen3-embedding:0.6b` |
| `RERANKER_PROVIDER` | `none` or `local` | `none` |
| `ENTAILMENT_PROVIDER` | `lexical`, `llm`, or `hhem` (`local-ml`) | `llm` |
| `ASR_PROVIDER` | `gemini` or `local` (`local-ml` faster-whisper + pyannote) | `gemini` |
| `SEARCH_PROVIDER` | Researcher web search; empty disables | empty |
| `BUDGET_USD_PER_CASE` | Model-spend cap per case | `2.50` (Gemini profile) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | full profile Collector | `http://localhost:4318` |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` | Content capture | `NO_CONTENT` |
| `TEMPORAL_ADDRESS` | full profile | `localhost:7233` |
| `OPA_URL` | full profile | `http://localhost:8181` |

---

## 3. Directory structure (DDD bounded contexts + deployment)

```
palo-alto/
├── pyproject.toml · uv.lock · .gitignore · .env.example · README.md
├── docs/                          # deliverable documents (exist)
├── plans/                         # this plan
├── src/reqagent/
│   ├── shared/                    # shared kernel: ids, enums, text helpers, settings, clock
│   ├── evidence/                  # Evidence Management: models, extractors, multimodal, safety, ingestion, object store
│   ├── knowledge/                 # Knowledge Management: repositories (sqlite|postgres), BM25, embeddings, vectorize, hybrid retrieval, rerank, receipts, pinned core, code graph, facts, trace edges
│   ├── governance/                # Decision & Governance: claims, authority, obligations, conflicts, exceptions, policy (OPA|python)
│   ├── requirements/              # Requirement Management: items, versions, quality engine, verifier, change requests
│   ├── execution/                 # Agent Execution: model gateway, prefix adapter, agents, stage handlers, runners (local|temporal), telemetry
│   ├── case/                      # Case Management: case config, RACI, questions, decisions, signatures, SLA timers
│   ├── integration/               # Integration: renderer, views, publisher, outbox, MCP gateway, MCP servers, drift detector
│   ├── observability/             # OTel setup, metrics, SLO definitions, online eval worker, ledgers
│   ├── learning/                  # learning loop: label capture, mining, eval-gated promotion, DSPy optimize
│   ├── ui/                        # FastAPI app, templates (Jinja2 + HTMX), auth (local roles)
│   ├── devtools/                  # simple PDF writer, fixtures
│   └── cli/                       # `reqagent` commands (thin; call application services)
├── deploy/
│   ├── compose.yaml               # full profile services (pinned image tags)
│   ├── otel-collector.yaml        # receivers, redaction, transform, tail sampling, exporters
│   ├── prometheus/                # scrape config + SLO burn-rate alert rules
│   ├── grafana/                   # provisioned datasources + dashboards (JSON)
│   ├── opa/                       # Rego policies (data from shared JSON)
│   └── temporal/                  # dev-server config
├── policies/                      # single source of truth: tool permissions, authority overrides (JSON)
├── tests/                         # mirrors src/reqagent/<context>/ + tests/contract/ + tests/e2e/
├── dataset/                       # enterprise sources, case RC-2026-0142, repos, golden answer key, unseen folder
├── evals/                         # eval runner and metrics
└── outputs/                       # committed sample run
```

**Dependency rules** (enforced by a test):
- `shared` is imported by all contexts and imports none.
- Domain contexts (`evidence`, `knowledge`, `governance`, `requirements`) never import `execution`, `case`, `integration`, `observability`, `learning`, `ui` or `cli`.
- `ui` and `cli` only call application services.

---

## 4. Command reference (what the finished prototype exposes)

### 4.1 Setup and stack
| Command | What it does |
|---|---|
| `uv sync [--extra local-ml]` | Install (light, or with local ML extras) |
| `cp .env.example .env` and set `GEMINI_API_KEY` | Configure |
| `uv run reqagent doctor [--list-models]` | Check Python, SQLite FTS5, `.env`, Gemini key, models available on the key, Docker and Model Runner status, extras, critic-family separation (warns), tenant key |
| `uv run reqagent models pull --small --embeddings` | Pull local models via Docker Model Runner (`ai/qwen3:4b-instruct-2507-q4_K_M`, `ai/qwen3-embedding:0.6b`) |
| `uv run reqagent models status` | Pulled and running local models, memory in use |
| `uv run reqagent stack up [--with-local-models]` / `stack down` / `stack status` | Start, stop or inspect the **full** profile (`docker compose -f deploy/compose.yaml`) |
| `uv run reqagent db migrate` | Create or upgrade the schema (SQLite or Postgres per profile) |

### 4.2 Context Brain: initial build and vectorization
| Command | What it does | Layer |
|---|---|---|
| `uv run reqagent kb sync-sources dataset/enterprise` | Governed sources: obligations registry (policies + contracts), approved specs, glossary/entity registry, directory, precedents | L2, L3, registry |
| `uv run reqagent kb index-code dataset/repos [--deployments dataset/repos/deployments.json]` | Code graph (Python `ast`) + deployment facts per environment | L4a |
| `uv run reqagent kb vectorize --scope all [--provider gemini\|local\|fastembed] [--model NAME] [--batch 64]` | **Initial vectorization**: embed every span lacking a vector for the current model version. Resumable, idempotent; quarantined spans never embedded. | L1–L3 |
| `uv run reqagent kb vectorize --scope all --rebuild --model NEW` | Blue/green re-embed: new version built beside the old; `kb switch-embeddings NEW` after the retrieval eval passes | L1–L3 |
| `uv run reqagent kb stats` | Counts per layer, vector coverage per model version, FTS rows, quarantined spans, facts by status | all |

### 4.3 RAG pipeline: inspect and debug
| Command | What it does |
|---|---|
| `uv run reqagent rag query <case> "<question>" [--mode hybrid\|bm25\|dense] [--rerank] [--k 8] [--explain]` | Retrieval router: BM25 + dense + reciprocal-rank fusion (+ optional local reranker); prints evidence, scores, layer, tier and the search receipt; `--explain` shows per-retriever ranks |
| `uv run reqagent rag classify "<need>"` | Knowledge class: `INTERNAL_RECORD`, `PUBLIC`, `SYSTEM_BEHAVIOUR` or `INTENT_OR_DECISION` |
| `uv run reqagent rag pinned-core <case>` | The pinned core exactly as prefixed to every prompt |
| `uv run reqagent rag packet <case> --link 6` | Full context packet for an Analyst link (pinned core first) |
| `uv run reqagent rag receipts <case>` | Search receipts: what was searched, how far, result |

### 4.4 Case pipeline: agent flow stage by stage (ADD §8.9, §11.1 flow diagram)
| Stage | Command | What happens |
|---|---|---|
| 0 Intake | `uv run reqagent case create dataset/RC-2026-0142` | Register the case from `case.json`, or zero-config; RACI recorded |
| 1 Ingestion | `uv run reqagent case ingest RC-2026-0142` | Consent gate → identity → sandboxed extraction (text, PDF, chat, VTT; audio/video/images via Gemini multimodal) → PII tokens → quarantine → chunk + contextual headers → BM25 (+ vectors if a provider is set) |
| 2–5 Analysis | `uv run reqagent case analyse RC-2026-0142 --until interim` | Snapshot S1 → triage → extraction → [precedent ∥ impact ∥ gaps ∥ Reconciler] → Researcher when needed → interim draft → Verifier + Quality Engine → **Discovery draft** + questions + decision cards |
| 4 Human loop | `uv run reqagent case questions RC-2026-0142` | Open HITL-1 questions and HITL-2 decision cards |
| 4 Human loop | `uv run reqagent case answer RC-2026-0142 --file dataset/RC-2026-0142/decisions.json` or `--interactive`, or the web UI | Signed answers and decisions (matched by conflict fingerprint) re-enter as H-tier evidence |
| 6 Eng-ready | `uv run reqagent case analyse RC-2026-0142 --until ready` | Snapshot S2 → Reconciler → draft v2 → Verifier + Quality Engine (incl. S6) → **Critic** (gated) → revisions |
| 7 Review | `uv run reqagent case review RC-2026-0142` or the web UI | RAO + sectioned review package; HITL-3 sign-off per RACI section; evidence before verdict; reason codes |
| 8 Publish | `uv run reqagent case publish RC-2026-0142` | Verify the HITL-4 signature over the write-set hash; cross-case lock + check; memory promotion; outbox → MCP gateway → Jira (fake MCP server) and the Requirements-MCP server |
| All | `uv run reqagent run dataset/RC-2026-0142 --decisions dataset/RC-2026-0142/decisions.json [--profile full]` | End-to-end; non-interactive decisions |
| All | `uv run reqagent run path/to/unseen_folder` | Zero-config; interactive or web-UI human checkpoints |
| Ops | `uv run reqagent case status <case>` / `case trace <case>` | Stage, snapshot, open items, budget and cost per tier; trace summary |
| Live | `uv run reqagent drift check` | Code changes and Jira edits → suspect links, amendment cases |
| Live | `uv run reqagent case amend <REQ-id> --reason "…"` | Open a change-request / amendment case |

### 4.5 UI, MCP, observability, learning, evals
| Command | What it does |
|---|---|
| `uv run reqagent ui serve [--port 8080]` | Review web app: cases, evidence browser, questions inbox, decision cards, sectioned review, publish, RAG debugger, ops pages |
| `uv run reqagent mcp serve requirements` | Requirements-MCP server: approved REQs, acceptance criteria and trace links as MCP resources (per-consumer ACL) |
| `uv run reqagent mcp serve fake-jira dataset/RC-2026-0142/jira_snapshot.json` | Local MCP server standing in for Jira; exercised through the MCP gateway |
| `uv run reqagent ops slo` | SLI values and error-budget burn per SLO (from metrics or ledgers) |
| `uv run reqagent ops online-eval --sample 0.1` | Online eval worker: sample traces, run deterministic checks + entailment + calibrated judge, emit scores |
| Browser: Jaeger `:16686`, Grafana `:3000`, Prometheus `:9090`, Temporal UI `:8233` | full profile observability and workflow UIs |
| `uv run reqagent learn mine [--since 7d]` | Mine reviewer edits and accepted Critic challenges into candidate rubric, checklist and quality-rule updates |
| `uv run reqagent learn promote <candidate-id>` | Promote a candidate **only if** the offline eval gate passes (paired, case-level bootstrap) |
| `uv run reqagent optimize --link 2 [--optimizer gepa]` | Offline DSPy compile of an Analyst link; writes a versioned program artifact + manifest; gated like a release |
| `uv run reqagent eval run dataset/golden --runs 3` | Recall/precision (requirements, conflicts, gaps), citation validity, numeric grounding, coverage, assumption rate, pass^k, cost per case |
| `uv run reqagent eval quality-rules dataset/golden/seeded_defects.json` | Per-rule Quality Engine recall/precision |
| `uv run reqagent licences` | Licence and SBOM check against the allow-list |
| `uv run pytest [-m "not docker"]` | Unit, contract and e2e tests |

---

## 5. TDD protocol (every task)

1. **Red:** write the listed tests. Run `uv run pytest <path> -q`. They must fail for the expected reason.
2. **Green:** write the minimal code to pass.
3. **Refactor:** tidy, then run `uv run pytest -q -m "not docker"`. In the full profile also run `uv run pytest -m docker`.
4. **Commit:** `git commit -m "<type>(<context>): <what>"`.
5. **Rules:**
   - No production code without a failing test.
   - Tests never call the network or real models.
   - Every interface with two implementations (lite/full) has **one shared contract test suite** run against both.
   - Bug fixes start with a reproducing test.

---

## 6. Phases and tasks

### Phase 0 — Scaffolding, profiles, settings

- [ ] **0.1 Repository and tooling**
  - **Commands:**
    - `git init`
    - `uv init --package --name reqagent --python 3.12 .`
    - `uv add pydantic pypdf numpy fastapi jinja2 uvicorn httpx`
    - `uv add --dev pytest ruff`
    - `uv add --optional local-ml presidio-analyzer presidio-anonymizer transformers torch faster-whisper pyannote.audio fastembed`
  - **Files:** `.gitignore` (`.env`, `.reqagent/`, `.venv/`, `__pycache__/`); pytest `--import-mode=importlib`, markers `docker`, `slow`; console script `reqagent`.
  - **Tests:** `test_package_imports_with_version`.
  - **Commit:** `chore: scaffold reqagent with uv and pytest`

- [ ] **0.2 DDD package layout**
  - **Commands:**
    - `mkdir -p src/reqagent/{shared,evidence,knowledge,governance,requirements,execution,case,integration,observability,learning,ui,devtools,cli}`
    - `mkdir -p tests/{shared,evidence,knowledge,governance,requirements,execution,case,integration,observability,learning,ui,cli,contract,e2e}`
    - `mkdir -p deploy/{prometheus,grafana,opa,temporal} policies dataset evals outputs`
  - **Files:** an `__init__.py` per context naming its owned aggregates and critical invariant.
  - **Tests:** `test_every_bounded_context_is_importable`.
  - **Commit:** `chore: bounded-context packages and deploy layout`

- [ ] **0.3 Architecture dependency guard**
  - **Tests:** `test_domain_contexts_do_not_import_application_layers`; `test_shared_imports_no_context` (std-lib `ast` scan).
  - **Commit:** `test: enforce bounded-context dependency rules`

- [ ] **0.4 Settings and profiles**
  - **Behaviour:** typed settings from env and `.env` per §2.1. Gemini defaults. Per-tier provider switch. Profile selects implementations (lite or full).
  - **Tests:**
    - `test_gemini_is_default_provider`;
    - `test_tier_provider_override_to_local`;
    - `test_profile_selects_repository_implementation`;
    - `test_invalid_values_rejected`.
  - **Commit:** `feat(shared): settings and profiles`

- [ ] **0.5 CLI skeleton and `doctor`**
  - **Behaviour:**
    - Command groups `kb`, `rag`, `case`, `run`, `ui`, `mcp`, `ops`, `learn`, `optimize`, `eval`, `models`, `stack`, `db`, `drift`, `licences`, `doctor`.
    - `doctor` checks:
      - FTS5;
      - the Gemini key, then lists the models available on it via the API (mocked in tests);
      - Docker and Model Runner status;
      - extras;
      - same-family Critic warning;
      - default tenant key warning.
  - **Tests:**
    - `test_help_lists_all_groups`;
    - `test_doctor_reports_fts5`;
    - `test_doctor_warns_same_family_critic`;
    - `test_doctor_lists_models_from_api` (fake HTTP);
    - `test_doctor_detects_missing_model_runner`.
  - **Verify:** `uv run reqagent doctor --list-models`
  - **Commit:** `feat(cli): command skeleton and doctor`

### Phase 1 — Shared kernel and multimodal ingestion (stage 1)

- [ ] **1.1 Identity functions** (`ArtifactId`, `ExtractionId`, `EvidenceSpanId`)
  - **Tests:**
    - `test_artifact_id_is_content_addressed`;
    - `test_extraction_id_changes_with_extractor_version`;
    - `test_span_id_depends_on_extraction_block_and_offsets`;
    - `test_readable_prefixes`.
- [ ] **1.2 Enums**
  - **Enums:** Tier incl. H, T5-ext, T1-ext; ClaimType; ObligationType; ObligationStrength; Origin; KnowledgeClass; ItemStatus; Maturity.
  - **Tests:** `test_round_trip_from_string`; `test_claim_types_match_spec`.
- [ ] **1.3 Text helpers**
  - **Behaviour:** number finder that ignores IDs; normalizer; content-word stems.
  - **Tests:** `test_finds_measurements_not_identifiers`; `test_normalize`.
- [ ] **1.4 Evidence domain models**
  - **Models:** SourceRef (incl. `inferred_fields`, `unregistered_policy`, consent fields), Artifact, Extraction, EvidenceSpan (raw + redacted, origin, quarantine, `span_supersession` link).
  - **Tests:** `test_defaults_untrusted_internal`; `test_inferred_fields_recorded`; `test_json_round_trip`.
- [ ] **1.5 Object store interface**
  - **Behaviour:** lite = local folder; full = S3 API (SeaweedFS). Original bytes stored by ArtifactId, encrypted at rest (prototype: per-artifact key file → crypto-shred by deleting the key).
  - **Tests (contract):** `test_put_get_by_artifact_id`; `test_put_is_idempotent`; `test_crypto_shred_makes_object_unreadable`.
- [ ] **1.6 Text extractors**
  - **Covers:** Markdown/text, chat JSON, VTT, PDF (`pypdf`), plus the devtools simple PDF writer.
  - **Tests:**
    - `test_markdown_exact_offsets`;
    - `test_chat_message_blocks_with_author_and_external_flag`;
    - `test_vtt_speaker_turns`;
    - `test_pdf_line_blocks`;
    - `test_written_pdf_readable`.
- [ ] **1.7 Multimodal extractors via Gemini** (`evidence/multimodal.py`)
  - **Behaviour:**
    - Audio/video → transcript with timestamps and *proposed* speaker labels.
    - Images and mock-ups → structured UI element inventory, diff-checked against OCR text where available.
    - Scanned PDF → OCR text.
    - All go through the model gateway's multimodal call, with cost recorded.
    - `ASR_PROVIDER=local` switches to faster-whisper + pyannote community-1 (`local-ml`).
  - **Tests (fake gateway):**
    - `test_audio_transcript_becomes_speech_turn_blocks`;
    - `test_speaker_labels_marked_as_proposals`;
    - `test_image_description_is_extraction_not_evidence_of_commitment` (kind `image_desc`);
    - `test_vlm_text_not_in_ocr_is_flagged`.
- [ ] **1.8 PII redactor with deterministic HMAC identity tokens**
  - **Behaviour:** emails, phones and directory names are replaced; Presidio is used when `local-ml` is installed.
  - **Tests:**
    - `test_surface_forms_share_token`;
    - `test_deterministic_per_key`;
    - `test_keys_differ`;
    - `test_raw_values_absent`.
- [ ] **1.9 Injection detector**
  - **Tests:**
    - `test_flags_instruction_aimed_at_ai`;
    - `test_ordinary_text_not_flagged`;
    - `test_persuasive_external_claim_not_flagged`.
- [ ] **1.10 Obligation registry and manifest** (applicability R0)
  - **Tests:**
    - `test_manifest_includes_only_applicable` (CP-17 excluded; Globex contract included);
    - `test_missing_registry_empty`;
    - `test_match_sha256`.
- [ ] **1.11 Ingestion service**
  - **Behaviour:** consent gate; skip config files; zero-config inference; registry-matched T1; unregistered-policy flag; quarantine; per-file overrides; contextual headers (small tier, cached by content hash); BM25 index; optional vectorization.
  - **Tests:**
    - `test_registry_matched_pdf_is_t1`;
    - `test_unregistered_policy_capped_t4_and_flagged`;
    - `test_markdown_tier_inferred`;
    - `test_injection_message_quarantined_not_dropped`;
    - `test_missing_consent_rejects`;
    - `test_reingest_idempotent`;
    - `test_headers_generated_once_per_content_hash`;
    - `test_case_uploads_never_write_l3`.
  - **CLI:** `case create`, `case ingest`.
- **Commit after each task:** `feat(<context>): …`

### Phase 2 — Context Brain: repositories, vectorization, RAG

- [ ] **2.1 Repository interfaces and schema**
  - **Repositories:**
    - spans (+ FTS / `tsvector`);
    - vectors (model version);
    - facts (bi-temporal);
    - edges (trace + code);
    - receipts;
    - ledgers (budget, audit);
    - outbox;
    - cases;
    - requirement versions;
    - labels;
    - schema version.
  - **Implementations:** lite SQLite; full Postgres + pgvector.
  - **Tests (contract, both):**
    - `test_migrate_idempotent`;
    - `test_span_round_trip`;
    - `test_upsert_no_duplicates`;
    - `test_fact_bitemporal_invalidation_never_deletes`.
  - **CLI:** `db migrate`, `kb stats`.
- [ ] **2.2 BM25 search**
  - **Behaviour:** FTS5 (lite) / Postgres full-text (full); excludes quarantined spans; case and layer scope.
  - **Tests:** `test_finds_relevant`; `test_quarantine_excluded`; `test_case_scope`; `test_punctuation_safe`.
- [ ] **2.3 Embedding providers**
  - **Providers:** Gemini (default), local Docker Model Runner, fastembed (`local-ml`), fake (tests).
  - **Tests:**
    - `test_fake_deterministic_normalized`;
    - `test_factory_by_setting`;
    - `test_missing_extra_clear_error`;
    - `test_gemini_embedding_request_shape` (fake HTTP).
- [ ] **2.4 Initial vectorization job**
  - **Behaviour:** batches; only spans missing the current model version; resumable; `--rebuild` blue/green; `kb switch-embeddings`; never embeds quarantined spans.
  - **Tests:**
    - `test_embeds_only_missing`;
    - `test_resumable`;
    - `test_rebuild_keeps_old_until_switch`;
    - `test_quarantine_not_embedded`;
    - `test_scope_case`.
  - **CLI:** `kb vectorize`, `kb switch-embeddings`.
  - **Verify:** `uv run reqagent kb vectorize --scope all && uv run reqagent kb stats`
- [ ] **2.5 Dense search**
  - **Behaviour:** lite: NumPy cosine (ceiling ~100k spans); full: pgvector HNSW.
  - **Tests (contract):**
    - `test_semantic_rank_order`;
    - `test_ignores_other_model_versions`;
    - `test_empty_without_vectors`.
- [ ] **2.6 Hybrid retrieval router, reranker and receipts**
  - **Behaviour:** RRF fusion; optional local reranker; search receipts recording the extent of the search; `insufficient_context`; knowledge-class routing.
  - **Tests:**
    - `test_hybrid_fuses_ranks`;
    - `test_bm25_fallback_without_vectors`;
    - `test_reranker_reorders_when_enabled`;
    - `test_receipt_records_extent`;
    - `test_insufficient_context`;
    - `test_classify_classes`.
  - **CLI:** `rag query`, `rag classify`, `rag receipts`.
- [ ] **2.7 Pinned core, evidence rendering, packets**
  - **Tests:**
    - `test_pinned_core_byte_identical`;
    - `test_includes_t1_excludes_t6`;
    - `test_quarantine_stub`;
    - `test_packet_starts_with_pinned_core`.
  - **CLI:** `rag pinned-core`, `rag packet`.
- [ ] **2.8 Governed source sync**
  - **Loads:** obligations, approved specs → L3, glossary/entity registry, directory, precedents → L2.
  - **Tests:** `test_precedents_l2`; `test_specs_l3`; `test_idempotent`.
  - **CLI:** `kb sync-sources`.
- [ ] **2.9 Code graph and deployment facts**
  - **Tests:**
    - `test_symbols_calls_extracted`;
    - `test_hop_limit`;
    - `test_repo_vs_deployment_facts_distinct`;
    - `test_no_repo_skipped_receipt`.
  - **CLI:** `kb index-code`.

### Phase 3 — Governance and requirement core (deterministic)

- [ ] **3.1 Claims model**
  - **Tests:** `test_requires_evidence`; `test_round_trip`.
- [ ] **3.2 Authority Engine**
  - **Behaviour:** claim-type matrix; reported speech; relation table; obligation-type change rules (law, contract amendment, internal-policy exception).
  - **Tests:**
    - `test_customer_decisive_need_not_solution`;
    - `test_code_decisive_system_fact`;
    - `test_reported_speech_is_proposal`;
    - `test_violates_both_orders`;
    - `test_law_cannot_be_excepted`;
    - `test_contract_needs_amendment`;
    - `test_policy_exception_needs_owner_and_grc_and_expiry`.
- [ ] **3.3 Conflict detection and resolution (R2, R3, R4)**
  - **Behaviour:** stable fingerprints; manifest obligations injected as synthetic claims.
  - **Tests:**
    - `test_violation_escalated_r4`;
    - `test_same_author_newer_wins_r3`;
    - `test_different_authors_escalate`;
    - `test_compatible_no_conflict`;
    - `test_fingerprint_order_independent`;
    - `test_unextracted_obligation_reconciled`.
- [ ] **3.4 Requirement models, REQ identity and versions**
  - **Behaviour:** items, acceptance criteria, draft set, REQ IDs, version chains, `is_active` / `superseded_by`, suspect links.
  - **Tests:**
    - `test_status_valid`;
    - `test_new_version_supersedes_old`;
    - `test_only_one_active_version`;
    - `test_dependents_marked_suspect_on_change`.
- [ ] **3.5 Quality Engine tier D**
  - **Rules:** D1, D2, D3, D5 (missing responsible entity; "The system shall…" passes), D6, D9, D10, D11, D12 (quality-attribute NFRs only), D15 (EARS, advisory), D17, D18.
  - **Tests:**
    - parametrized `test_rule_flags[<rule>]`;
    - `test_clean_ears_requirement_passes`;
    - `test_system_shall_passes_d5`;
    - `test_counted_noun_not_bare_number`;
    - `test_d15_advisory`.
- [ ] **3.6 Quality Engine set-level**
  - **Checks:** S1 duplicates, S4 source coverage, S5 Z3 over canonical facts (Z3 is optional; the check is skipped with a "not run" finding when absent), S6 obligation coverage.
  - **Tests:**
    - `test_s4_uncovered_need`;
    - `test_s4_out_of_scope_accepted`;
    - `test_s6_uncovered_mandatory`;
    - `test_s5_numeric_conflict_detected`;
    - `test_s5_not_run_reported_when_unavailable`.
- [ ] **3.7 Verifier**
  - **Checks:** V1, V2, V3, V3n (lexicon + safe derivation formulas), V4 (pluggable entailment; PROPOSAL ≠ MUST), V7 (new domains, external origin).
  - **Tests:**
    - `test_v2_invalid_and_quarantined_fail`;
    - `test_v3_quote_match`;
    - `test_v3n_unsourced_fails`;
    - `test_v3n_dual_is_two`;
    - `test_v3n_uptime_derivation`;
    - `test_v3n_unsafe_formula_rejected`;
    - `test_v4_proposal_not_must`;
    - `test_v4_unrelated_fails`;
    - `test_v7_new_domain_flag`;
    - `test_assumptions_exempt`.

### Phase 4 — Model gateway and agents (Gemini default)

- [ ] **4.1 Pin DSPy**
  - **Command:** `uv add "dspy==3.5.*"`; lock the exact patch version.
  - **Tests:** `test_dspy_pinned_exactly`.
- [ ] **4.2 Model gateway**
  - **Behaviour:**
    - Per-tier routing to Gemini's OpenAI-compatible endpoint or the local Docker Model Runner.
    - Pre-evaluated failover list.
    - Budget check **before** each call (ledger), returning DEGRADED on overflow.
    - Versioned Gemini and local price table.
    - Tokens, cached tokens and cost recorded per call.
    - Multimodal call for ingestion.
    - Hash-pinned HTTP client.
  - **Tests (fake HTTP):**
    - `test_tier_routes_to_gemini_by_default`;
    - `test_tier_routes_to_local_when_configured`;
    - `test_budget_blocks_overflow`;
    - `test_costs_recorded_with_cached_tokens`;
    - `test_failover_only_within_evaluated_list`;
    - `test_critic_family_check`.
- [ ] **4.3 `PinnedPrefixAdapter`**
  - **Behaviour:** the pinned core is the first block; works with Gemini implicit caching.
  - **Tests:**
    - `test_prompt_starts_with_pinned_core_bytes` (snapshot);
    - `test_links_share_prefix`;
    - `test_inputs_last`.
- [ ] **4.4 Entailment providers** (`lexical`, `llm`, `hhem`)
  - **Tests:** `test_factory`; `test_hhem_needs_extra`.
- [ ] **4.5 Analyst links 1–2** (triage, extraction per artifact, fact mapping)
  - **Tests (FakeLM):**
    - `test_triage_case_brief`;
    - `test_claims_per_artifact_with_evidence`;
    - `test_uncited_claims_rejected`;
    - `test_reported_speech_marked`.
- [ ] **4.6 Analyst links 3–5** (precedent, impact with scope, gaps and questions)
  - **Tests:**
    - `test_no_precedent_with_receipt`;
    - `test_impact_skipped_without_repo`;
    - `test_gap_cites_receipt`;
    - `test_security_posture_question_has_no_default`.
- [ ] **4.7 Analyst links 6–7** (draft, revise)
  - **Tests:**
    - `test_items_cite_or_are_assumptions`;
    - `test_rebut_needs_new_evidence`;
    - `test_two_round_cap`.
- [ ] **4.8 Reconciler**
  - **Tests:**
    - `test_rules_decide_without_llm`;
    - `test_llm_cannot_cancel_r4`;
    - `test_manifest_obligation_reconciled`.
- [ ] **4.9 Critic**
  - **Tests:**
    - `test_packet_excludes_analyst_notes`;
    - `test_missed_obligation_always_reported`;
    - `test_uncited_challenge_dropped`;
    - `test_independent_retrieval_budget`.
- [ ] **4.10 Researcher** (disabled unless `SEARCH_PROVIDER` is set)
  - **Tests:**
    - `test_disabled_turns_gap_into_question`;
    - `test_intent_never_researched`;
    - `test_request_has_no_case_text`;
    - `test_fetched_pages_reingested_external`.

### Phase 5 — Orchestration and human checkpoints

- [ ] **5.1 Case configuration, RACI, questions, decisions, signatures**
  - **Behaviour:**
    - `case.json`.
    - Decisions matched by fingerprint; unmatched decisions halt.
    - Requester ≠ sole approver.
    - Prototype signatures: HMAC with a per-user key from `directory.json` over the payload hash. SSO is the `sso` profile.
  - **Tests:**
    - `test_decision_by_fingerprint`;
    - `test_unmatched_halts`;
    - `test_requester_not_sole_approver`;
    - `test_signature_binds_write_set_hash`;
    - `test_sla_default_never_applies_to_security_posture`.
  - **CLI:** `case questions`, `case answer`.
- [ ] **5.2 Stage handlers** (`execution/stages.py`)
  - **Behaviour:** pure stage functions for stages 0–8, independent of the runner.
  - **Tests (FakeLM, fixture case):**
    - `test_discovery_draft_when_questions_open`;
    - `test_critic_gated_while_blocking`;
    - `test_new_evidence_reconciled`;
    - `test_engineering_ready_requires_obligations_and_coverage`;
    - `test_repetition_detector_ignores_failed_retries`.
- [ ] **5.3 Local runner (lite)**
  - **Behaviour:** sequential with parallel fan-out; JSON checkpoints and snapshot IDs; resumable.
  - **Tests:** `test_resume_skips_completed_stages`; `test_snapshot_pinned_per_round`.
  - **CLI:** `case analyse`, `case status`.
- [ ] **5.4 Temporal runner (full)**
  - **Behaviour:** workflow per case; activities wrap the same stage handlers; signals for HITL answers and approvals; durable timers for SLA defaults; versioned workflow; payloads by reference.
  - **Tests (`docker`):**
    - `test_workflow_completes_with_signals`;
    - `test_timer_applies_allowed_default_only`;
    - `test_activity_retry_is_idempotent`.

### Phase 6 — Integration: rendering, publishing, MCP, live requirements

- [ ] **6.1 Renderer**
  - **Behaviour:** RAO JSON; maturity label; cost block; review notes.
  - **Tests:** `test_rao_schema`; `test_discovery_when_obligation_open`; `test_cost_block`.
- [ ] **6.2 Markdown views**
  - **Behaviour:** business brief, engineering spec, sectioned review package.
  - **Tests:** `test_decisions_first`; `test_spec_shows_evidence_and_obligations`.
  - **CLI:** `case review`.
- [ ] **6.3 MCP gateway** (`integration/mcp_gateway.py`)
  - **Behaviour:** server allow-list; **pinned manifest hashes** (a changed description disables the tool and raises an alert); description injection scan; read-only by default; just-in-time write scope for the Publisher; tool outputs persisted as L1 evidence; audit of every call.
  - **Tests:**
    - `test_changed_manifest_disables_tool`;
    - `test_description_injection_rejected`;
    - `test_write_denied_without_signed_approval`;
    - `test_outputs_persisted_as_evidence`;
    - `test_calls_audited`.
- [ ] **6.4 MCP servers** (Python MCP SDK)
  - **Behaviour:** `fake-jira` serving `jira_snapshot.json` (read and write tools); `requirements` exposing approved REQs as resources, with per-consumer ACL and list-changed notification.
  - **Tests:**
    - `test_fake_jira_read_and_create`;
    - `test_requirements_resources_filtered_by_acl`;
    - `test_resources_reflect_active_versions`.
  - **CLI:** `mcp serve`.
- [ ] **6.5 Publisher and outbox**
  - **Behaviour:**
    - Signature check against the write-set hash.
    - One transaction: REQ versions, memory promotion (L2/L3/L4b/L4c ACTIVE), outbox rows.
    - Cross-case advisory lock **only inside the commit** (SQLite `BEGIN IMMEDIATE` / Postgres advisory lock) with abort on contradiction.
    - At-least-once outbox drain via the MCP gateway with idempotent `ext_id` (search-before-create).
    - Destination-aware DLP filter per target audience.
  - **Tests:**
    - `test_hash_mismatch_refused`;
    - `test_atomic_abort_on_cross_case_conflict`;
    - `test_outbox_drain_idempotent`;
    - `test_dlp_redacts_restricted_items_for_wide_audience`;
    - `test_promoted_facts_active`.
  - **CLI:** `case publish`.
- [ ] **6.6 Drift detector and change requests**
  - **Behaviour:** code re-index diffs on public signatures → `SUSPECT_LINK`; Jira AC edits (fake MCP) → AMENDMENT case; `case amend`.
  - **Tests:**
    - `test_signature_change_marks_suspect`;
    - `test_refactor_without_signature_change_ignored`;
    - `test_jira_edit_opens_amendment`.
  - **CLI:** `drift check`, `case amend`.
- [ ] **6.7 End-to-end `run`**
  - **Tests (`e2e`, FakeLM):**
    - `test_run_produces_all_outputs`;
    - `test_run_with_decisions_reaches_engineering_ready`;
    - `test_unseen_folder_zero_config`.

### Phase 7 — Security and governance controls

- [ ] **7.1 Policy enforcement**
  - **Behaviour:** `policies/tools.json` is the single source of truth for agent tool permissions. Rego in `deploy/opa/` (full) and a Python evaluator (lite) read the same data.
  - **Tests:**
    - `test_reader_agents_have_no_write_tools` (both evaluators);
    - `test_publisher_write_requires_signed_approval`;
    - `test_policy_data_shared_by_both_evaluators`.
- [ ] **7.2 Field taint and output scanner**
  - **Behaviour:** lowest-tier and external-origin propagation per field; new domains, URLs and credentials flagged; no auto-publish of tainted fields.
  - **Tests:**
    - `test_taint_propagates_through_lineage`;
    - `test_new_domain_blocks_auto_publish`;
    - `test_credentials_pattern_blocked`.
- [ ] **7.3 Quarantine review queue**
  - **Behaviour:** queue, sampling, owner-requested release, audit.
  - **Tests:** `test_quarantined_items_listed_not_deleted`; `test_release_requires_owner_and_is_audited`.
- [ ] **7.4 ACL inheritance and transitive citation checks**
  - **Tests:**
    - `test_derived_item_acl_is_intersection_of_roots`;
    - `test_v2_resolves_citations_to_root`;
    - `test_declassification_logged`.
- [ ] **7.5 Audit ledger**
  - **Behaviour:** append-only; hash-chained case snapshots.
  - **Tests:** `test_audit_append_only`; `test_hash_chain_detects_tampering`.
- [ ] **7.6 Licence and SBOM check**
  - **Behaviour:** allow-list per ADD §12.7; import ban on `enterprise/` and `ee/` paths.
  - **Tests:**
    - `test_permissive_pass`;
    - `test_agpl_and_noncommercial_fail`;
    - `test_import_ban_enforced`.
  - **CLI:** `licences`.

### Phase 8 — Observability (ADD §12.2)

- [ ] **8.1 OTel instrumentation** (`observability/otel.py`)
  - **Behaviour:**
    - GenAI semantic conventions pinned at v0.1.0: `invoke_workflow` per step, `invoke_agent` per agent and link, model call spans with usage (input, output, cache read/write, reasoning), `gen_ai.retrieval`, `execute_tool`, MCP spans with trace context in `_meta`.
    - Custom `app.guardrail.*`, `app.hitl.*`, `app.budget.*`, `app.quality.*`, `app.case.*`.
    - Baggage for tenant and case.
    - **Content capture off**; payloads stored by reference.
    - Exporters: lite JSONL, full OTLP.
  - **Tests:**
    - `test_spans_emitted_per_agent_and_model_call`;
    - `test_no_prompt_content_in_spans`;
    - `test_case_id_never_a_metric_label`;
    - `test_mcp_trace_context_propagated`.
- [ ] **8.2 Metrics**
  - **Metrics:** token counters by tier and type, inference duration, time to first chunk, tool success, retrieval latency, case completion, escalation rate, assumption rate, coverage, cost per tenant, HITL time-to-decision.
  - **Tests:**
    - `test_counters_incremented`;
    - `test_cost_metric_matches_ledger`;
    - `test_policy_escalation_counts_as_good_event`.
- [ ] **8.3 Collector, Jaeger, Prometheus, Grafana** (`deploy/`)
  - **Behaviour:**
    - Collector: redaction backstop, semconv name normalization, tail sampling (keep errors, guardrail hits, HITL, budget breaches, slow, expensive).
    - Prometheus scrape config and **SLO burn-rate alert rules** (ADD §12.2.3).
    - Grafana provisioned dashboards: case pipeline, cost and tokens by tier, quality and online eval, security events, HITL queue.
  - **Tests (`docker`):**
    - `test_stack_up_healthchecks_pass`;
    - `test_trace_visible_in_jaeger_after_run`;
    - `test_prometheus_rules_load`.
  - **Verify:** `uv run reqagent stack up && uv run reqagent run dataset/RC-2026-0142 … --profile full`, then open Jaeger and Grafana.
- [ ] **8.4 SLOs and ops CLI**
  - **Behaviour:** SLI computation from metrics (full) or ledgers (lite); error-budget burn; quality SLOs as tickets with minimum *n* and Wilson bounds.
  - **Tests:**
    - `test_burn_rate_windows`;
    - `test_quality_slo_requires_min_n`;
    - `test_wilson_lower_bound`.
  - **CLI:** `ops slo`.
- [ ] **8.5 Online eval worker**
  - **Behaviour:** sample completed cases (plus 100% of flagged ones); run deterministic checks, entailment and a pinned calibrated judge; emit `gen_ai.evaluation.result` and metrics; feed the annotation queue.
  - **Tests:**
    - `test_sampling_includes_all_flagged`;
    - `test_scores_emitted`;
    - `test_judge_version_pinned_in_output`.
  - **CLI:** `ops online-eval`.
- [ ] **8.6 Drift monitors**
  - **Monitors:** input centroid distance, retrieval no-hit rate, output assumption rate.
  - **Tests:** `test_drift_detected_on_shifted_input`; `test_no_alert_below_min_n`.

### Phase 9 — Review web UI (`ui/`)

- [ ] **9.1 App shell and local auth**
  - **Behaviour:** FastAPI + Jinja2 + HTMX; login as a directory user (prototype); roles from RACI; CSRF protection; no third-party JavaScript beyond HTMX (vendored).
  - **Tests (TestClient):**
    - `test_login_assigns_roles`;
    - `test_unauthenticated_redirected`;
    - `test_csrf_enforced`.
- [ ] **9.2 Cases and timeline**
  - **Behaviour:** case list; stage timeline (from the flow); snapshot IDs; cost so far; maturity label.
  - **Tests:** `test_case_list`; `test_timeline_reflects_stage`.
- [ ] **9.3 Evidence browser**
  - **Behaviour:** spans by artifact; tier and origin badges; quarantine stubs with a release request; search receipts.
  - **Tests:** `test_quarantined_shows_stub_only`; `test_release_request_recorded`.
- [ ] **9.4 Questions inbox (HITL-1) and decision cards (HITL-2)**
  - **Behaviour:** owner-scoped; signed answers; options with effort, demand and obligation consequence.
  - **Tests:**
    - `test_owner_sees_only_their_questions`;
    - `test_answer_signed_and_reingested`;
    - `test_decision_card_shows_obligation_consequence`.
- [ ] **9.5 Sectioned review (HITL-3) and publish (HITL-4)**
  - **Behaviour:**
    - Per-RACI sections.
    - **Evidence before verdict** on high-risk items.
    - Reason codes required for accepting or overriding tier-L findings.
    - Tainted fields badged.
    - Publish shows the dry-run write set and signs its hash.
  - **Tests:**
    - `test_high_risk_item_hides_ai_verdict_until_assessed`;
    - `test_override_requires_reason_code`;
    - `test_publish_signature_over_write_set`;
    - `test_requester_cannot_sign_alone`.
- [ ] **9.6 RAG debugger and ops pages**
  - **Behaviour:** query with `--explain` equivalent; pinned core; packets; SLO and cost panels; links to Jaeger, Grafana and Temporal UI in the full profile.
  - **Tests:** `test_rag_debug_page_renders_ranks`; `test_ops_page_shows_cost_per_tier`.
- **Verify:** `uv run reqagent ui serve`, then open `http://localhost:8080`.

### Phase 10 — Learning loop (supervised, eval-gated)

- [ ] **10.1 Label capture**
  - **Behaviour:** reviewer edits (categorized), accepted Critic challenges, rejected or overridden findings, answers, all with provenance and ACL.
  - **Tests:** `test_edit_categorized`; `test_labels_inherit_acl`.
- [ ] **10.2 Mining**
  - **Behaviour:** recurring gap patterns → candidate checklist items; recurring Critic findings → candidate rubric lines; recurring rule overrides → candidate rule tuning; per-reviewer outlier detection.
  - **Tests:**
    - `test_recurring_gap_becomes_candidate`;
    - `test_single_reviewer_pattern_flagged_as_outlier`.
  - **CLI:** `learn mine`.
- [ ] **10.3 Eval-gated promotion**
  - **Behaviour:** candidate → offline eval on the test split (paired, case-level bootstrap) → promote to the L6 registry with a version; rollback by version.
  - **Tests:**
    - `test_regression_blocks_promotion`;
    - `test_promotion_versions_registry`;
    - `test_rollback_restores_previous`.
  - **CLI:** `learn promote`.
- [ ] **10.4 DSPy optimize**
  - **Behaviour:** offline GEPA/MIPROv2 compile of a link on the train split; manifest (versions, seed, split hashes, CI scores); PII and verbatim-leak scan; rendered-prefix snapshot check.
  - **Tests (FakeLM):**
    - `test_compile_writes_manifest`;
    - `test_leak_scan_blocks_verbatim_training_text`;
    - `test_prefix_order_preserved_after_compile`.
  - **CLI:** `optimize`.

### Phase 11 — Dataset

- [ ] **11.1 Enterprise sources** (`dataset/enterprise/`)
  - `obligations.json` (CP-17 internal policy, Globex MSA §7.3 contract, `applies_to`, PDF hash), `directory.json` (users, roles, signing keys for the prototype), `glossary.json`, `precedents/RC-2025-0088.json`, `approved_specs/`.
- [ ] **11.2 Case artifacts** (`dataset/RC-2026-0142/`)
  - `prd_v0.3.md`.
  - `slack_proj-genai-dlp.json` (injection message and persuasive external message).
  - `call_globex_2026-10-14.vtt` (unlabelled speakers) and `attendees.json`.
  - A short synthetic audio clip, to exercise Gemini ASR.
  - `mockup_policy_editor.png` plus `mockups.json`.
  - `jira_snapshot.json`.
  - `case.json`.
  - `decisions.json`.
  - **Command:** `uv run python -m reqagent.devtools.simple_pdf dataset/sources/cp17.txt dataset/RC-2026-0142/CP-17_v4.pdf`.
- [ ] **11.3 Sample repositories** (`dataset/repos/`)
  - Python stand-ins for proxy, browser extension, policy service and classifiers, plus `deployments.json`.
- [ ] **11.4 Answer key and seeded defects**
  - Requirements, conflicts C1–C4, gaps G1–G6, constraint K1, the contract obligation, seeded quality defects, coverage map, matching rules; reviewed by a second person.
- [ ] **11.5 Unseen-input folder** (`dataset/unseen/`)
  - 5 raw files, no configuration.
- **Tests:** `test_dataset_integrity` (registry hash matches the PDF; all files ingest; answer-key references resolve).

### Phase 12 — Evals, sample run and packaging

- [ ] **12.1 Eval runner**
  - **Metrics:** recall/precision for requirements, conflicts and gaps; citation validity; numeric grounding; coverage; assumption rate; pass^k; cost per case; per-rule Quality Engine recall/precision.
  - **Tests:** `test_metrics_on_handcrafted_output`; `test_pass_k`; `test_rule_recall`.
  - **CLI:** `eval run`, `eval quality-rules`.
- [ ] **12.2 Sample run (lite, Gemini)**
  1. `uv run reqagent db migrate`
  2. `uv run reqagent kb sync-sources dataset/enterprise`
  3. `uv run reqagent kb index-code dataset/repos`
  4. `uv run reqagent kb vectorize --scope all`
  5. `uv run reqagent run dataset/RC-2026-0142 --decisions dataset/RC-2026-0142/decisions.json`
  6. `uv run reqagent eval run dataset/golden --runs 3`

  Commit `outputs/RC-2026-0142/` and the eval report.
- [ ] **12.3 Sample run (full profile)**
  - **Commands:**
    - `uv run reqagent stack up`
    - the same sequence with `--profile full`
  - **Capture:** Jaeger trace, Grafana dashboard and Temporal history screenshots in `outputs/`.
- [ ] **12.4 Local-model run** (optional on 8 GB)
  - **Commands:**
    - `uv run reqagent models pull --small --embeddings`
    - `TIER_SMALL_PROVIDER=local EMBEDDINGS_PROVIDER=local uv run reqagent run …`
  - **Record:** cost and quality versus Gemini-only.
- [ ] **12.5 README and `.env.example`**
  - **Contents:** prerequisites; profiles and memory guidance (§1.3); exact command sequences (§4); unseen inputs; what is stubbed; troubleshooting via `doctor`.
- [ ] **12.6 Clean-machine verification and packaging**
  - **Commands (fresh clone):**
    - `uv sync`
    - `uv run pytest -m "not docker"`
    - `uv run reqagent doctor`
    - `uv run reqagent run dataset/unseen`
  - **Package:** zip as `FirstName_LastName_PANW_Assignment.zip`, excluding `.env`, `.venv/` and `.reqagent/`.

---

## 7. Checkpoints and delivery order

| Checkpoint | After | Demonstrable result |
|---|---|---|
| C1 | Phase 1 | `case ingest` on a folder, including Gemini audio and image extraction, writes evidence spans with quarantine and PII tokens |
| C2 | Phase 2 | `kb vectorize` (Gemini or local embeddings), then `rag query --mode hybrid --explain` returns fused, receipted evidence |
| C3 | Phase 3 | Conflicts, quality findings and verifier verdicts on hand-written inputs (no LLM) |
| C4 | Phase 5 | `case analyse --until interim` (lite) produces a Discovery draft with questions, on Gemini |
| C5 | Phase 6 | `reqagent run` end to end; outputs written; MCP gateway and fake Jira exercised |
| C6 | Phase 8 | full profile: traces in Jaeger, SLO dashboards in Grafana, Temporal history |
| C7 | Phase 9 | Review web UI completes HITL-1 to HITL-4 for the sample case |
| C8 | Phase 12 | Evals reported; sample outputs committed; clean-machine run passes |

**Effort and scope.** Implementing everything is a multi-week build (roughly 3–4 weeks for one engineer), not the assignment's 4–6 hours. To keep a submission-ready prototype available early:
1. **Submission path:** reach **C5** first with the lite profile and Gemini: Phases 0–6, with Phase 4 limited to Analyst links 2 and 6, a rules-first Reconciler and Critic, and the Researcher disabled.
2. **Production-fidelity path:** add Phases 7–10 and the full profile.

**Never cut:** the Verifier, the quality rules, the human checkpoints, or content-off telemetry.
