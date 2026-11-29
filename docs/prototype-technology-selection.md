# Prototype Technology Selection

*Draft, 2026-11-29. Chooses the technology for every component of the architecture ([architecture overview](architecture-overview.md) and the four layer specs) for a prototype that runs on one machine: an **Apple M2 with 8 GB of memory**, macOS 14. Requirements are in [prototype-requirements.md](prototype-requirements.md).*

**Principles:**

| Principle | What it means here |
| --- | --- |
| Runs on this machine | Everything runs locally except the LLM, which is a **free hosted API** (an 8 GB machine can't host a useful LLM) |
| FOSS first | Every component is OSI-licensed open source, except the LLM API. Exceptions are marked |
| DSPy for every prompt | Every model step (M1–M5) is a DSPy module with a typed signature |
| Small memory footprint | Only small local models; heavy ones load only while their step runs |
| One persistence layer | **PostgreSQL** holds every record, memory, index (keyword and vector), checkpoint and queue. Files (audio, PDFs, rendered documents) go to an **S3 object store** (LocalStack), with their metadata in Postgres. No SQLite anywhere |
| One backend process | One Python backend (FastAPI + LangGraph); Postgres, the OpenTelemetry Collector and Jaeger run in Docker (one compose file); a React UI served by Vite in development |
| Frameworks where they earn their place | **LangGraph as a library only** for the orchestrator (no LangGraph Server, Studio or LangSmith), **OpenTelemetry** to collect and show every trace, **LangChain** only for integrations it still maintains. Every prompt stays in DSPy, so a step is never prompted or traced two ways |

Licences, versions and dates were checked against primary sources (GitHub LICENSE files and releases, PyPI, Hugging Face) on 2026-11-29.

## 1. Platform

| Need | Choice | Licence | Version | Notes |
| --- | --- | --- | --- | --- |
| Language | **Python 3.12** | PSF-2.0 | 3.12 | The machine has 3.14; pin 3.12 with uv, because several ML packages publish wheels for 3.12 first. LangChain core needs 3.11 or later |
| UI toolchain | **Node 24** + **pnpm** | MIT | 24.1 / installed | Already installed. Only for the React UI |
| Packages and environment | **uv** | MIT OR Apache-2.0 | 0.13.10 | Installed (0.12.1). One `uv sync` |
| Local model runtime (embeddings only) | **Ollama** | MIT | 0.40.19 | Installed (0.5.7, upgrade). Serves the embedding model; no LLM runs locally |
| Containers | **Docker Compose** on Docker Desktop (installed) or Colima (MIT) | Docker Desktop: proprietary (free for this use); Colima: MIT | Desktop 28.4 | One `docker-compose.yml` runs Postgres, the OpenTelemetry Collector and Jaeger, about 0.6 GB together; the current Docker VM size (about 4.8 GB) is enough |
| Database | **PostgreSQL 18** with **pgvector**, image `pgvector/pgvector:0.8.7-pg18` | PostgreSQL | 18.7 / 0.8.7 | 18 rather than 19: 19 was released on 2026-11-19, 10 days ago. pgvector supports both. The machine's installed PostgreSQL 14 is not used and isn't running |
| Object store (S3 API) | **LocalStack 3.0**, community edition, S3 only (`localstack/localstack:3.0`, the user's choice), used through **boto3** | Apache-2.0 (LocalStack 3.0 community) / Apache-2.0 (boto3) | 3.0.2 | Free, no account or token (checked: it reports `edition: community`). **It keeps no data across restarts** (checked: objects were gone after a restart; persistence is a paid feature), so its start-up hook recreates the buckets, and the object store checks on start that Postgres doesn't list files the store has lost. About 100 MB. Newer LocalStack versions need an account (since 2026.03); MinIO is archived |

## 2. LLM: free hosted API

The LLM is the only non-local, non-FOSS component. It is reached only through the **model gateway** (one DSPy language-model configuration), so the provider can change in one place.

| Need | Choice | Notes |
| --- | --- | --- |
| Prompt programming | **DSPy 3.5.0** (MIT) | Typed signatures with Pydantic models; `JSONAdapter` for structured output (the default adapter in 3.5 is XML, so set it explicitly); `dspy.Evaluate`; optimizers MIPROv2 and GEPA. DSPy 3.5 routes `gemini/`, `groq/` and `ollama_chat/` through its own LM layer, so LiteLLM isn't needed |
| Primary free API | **Google Gemini API, free tier**, through DSPy's built-in router: `gemini/gemini-3.5-flash-lite` for most steps (C4, the statement check, the match judge, query planning), `gemini/gemini-3.8-flash` for the harder judging steps (C5, K2 drafter, K5 critics, the Policy Agent's judge) | 1M-token context; structured output supported. Free-tier rate limits are set per project and shown only in AI Studio, not in the docs: read them there and put them in the L6 limits. Daily limits reset at midnight Pacific. **Free-tier content is used to improve Google's products and may be read by human reviewers** (outside the EEA, Switzerland and the UK), so only the invented dataset goes through it |
| Fallback free API | **Groq, free plan**: `groq/openai/gpt-oss-120b` | JSON-schema output; 131K context; no data kept by default. Tight limits: 30 requests a minute, 8K tokens a minute, 200K tokens a day, so roughly one case a day. Used only when Gemini's limit is hit |
| Offline last resort | **Ollama** with `qwen3.5:2b` (Apache-2.0, 2.7 GB) | Fits in 8 GB; weaker output. Used only when both APIs are unavailable |
| Not used | GitHub Models (retired 2026-07-30), Mistral (no free API), Cerebras (trial only), OpenRouter free models (50 requests a day), Hugging Face Inference Providers (no free credits) | Checked on 2026-11-29 |
| Quota saving | **DSPy's cache** on, plus record and replay | A rerun of an unchanged step costs nothing |
| Model policy | Model gateway | Only parts with `model_policy: external_allowed` reach the API; `local_only` parts are stored and shown, but marked "not analysed: local only" |
| Cost and rate control | Model gateway + L6 limits | Calls and tokens counted per step; a pause and retry on the provider's rate-limit response |
| Replay mode | Model gateway | Every model call's request and response are recorded; `--replay` re-runs a case from the recording with no API calls. The committed sample run and the UI demo use it |

## 3. Ingestion layer

| Component | Choice | Licence | Version | Why |
| --- | --- | --- | --- | --- |
| Requirement Sources | Folder per package with `package.json`, submitted from the CLI or the UI | — | — | Same header and metadata as the spec |
| Gateway: type detection | **python-magic** over libmagic, or **filetype** | Licences to verify (both believed MIT) | — | Type from the bytes, not the name |
| Gateway: malware scan | **ClamAV** (optional) | GPL-2.0 | — | Off by default on the prototype; the hook is there |
| Gateway: tokens, participant IDs | Python, keyed hash | — | — | As specified; token values kept in the vault table |
| Adapter: text, Markdown | stdlib | PSF-2.0 | — | |
| Adapter: PDF | **pypdf** + **pdfplumber** | BSD-3-Clause / MIT | 7.2.0 / 0.11.11 | Light. PyMuPDF is faster but AGPL; Docling (MIT) is better but needs 2–4 GB |
| Adapter: Office | **python-docx**, **openpyxl**, **python-pptx** | MIT | 1.2.0 / 3.1.5 / 1.0.2 | |
| Adapter: Office macro check | **oletools** (`olevba`) | BSD-2-Clause | 0.60.2 | Rejects `pricing_calc.xlsm` without running the macro |
| Adapter: email | stdlib `email` | PSF-2.0 | — | Quoted replies and signatures |
| Adapter: chat export | Python (JSON) | — | — | |
| Adapter: image and OCR | **Tesseract** via **pytesseract** | Apache-2.0 | 5.5 | Installed (5.5.3). Pure FOSS |
| Adapter: audio, speech to text | **whisper.cpp** via **pywhispercpp**, model `small` on 8 GB (`large-v3-turbo` if memory allows) | MIT (code and weights) | 1.9.6 / 1.5.1 | Runs on the M2 GPU (Metal); released after the step |
| Adapter: audio, speaker diarization | **sherpa-onnx** with pyannote segmentation 3.0 (ONNX) | Apache-2.0 (code), MIT (model) | 2.0.3 | Ungated, under 1 GB. pyannote `community-1` is more accurate but gated (CC-BY-4.0) |
| Adapter: video | **ffmpeg** to extract audio, then the audio adapter | LGPL/GPL (CLI) | — | Run as a CLI tool |
| Adapter: zip | stdlib `zipfile` with size and path checks | PSF-2.0 | — | |
| To-buffer | Python | — | — | `llm_content` rendering and coverage |
| Guardrails Service: personal data | **Microsoft Presidio** (analyzer, anonymizer) with a small spaCy model | MIT | 2.2.366 | Tokenises names, emails, phones |
| Guardrails Service: injection, jailbreak | **deepset/deberta-v3-base-injection** classifier + rules | MIT | — | About 0.7 GB on CPU. `protectai/deberta-v3-base-prompt-injection-v2` (Apache-2.0) is an alternative, but no longer maintained. LLM Guard is archived |
| Guardrails Service: hidden content | Python checks on PDF and Office structure | — | — | White text, tiny fonts, hidden sheets, speaker notes |
| Guardrails Service: vision check | Off by default | — | — | Needs a vision model; the image's OCR text goes through the text checks instead |
| Package store | S3 bucket `reqagent-packages` on LocalStack, keys exactly as the spec's S3 layout, manifest written last | — | — | Staging, quarantine and the security store are their own buckets |
| Reject package | Python | — | — | Rejection report |

## 4. Orchestrator

The orchestrator is a **LangGraph** graph whose nodes and edges are all code: no node lets a model choose the next step, so the spec's rule (rule-based, reads IDs and statuses only) still holds.

| Component | Choice | Licence | Version | How |
| --- | --- | --- | --- | --- |
| Case flow | **LangGraph** `StateGraph`, one **thread per case** (`thread_id = case_id`) | MIT | 1.2.24 | Graph state holds only IDs, statuses, counters and keys, never content |
| Durable state and checkpoints | **langgraph-checkpoint-postgres** (`PostgresSaver`) with `durability="sync"`, in its own schema `langgraph` | MIT | 3.2.1 | `"sync"` writes each checkpoint before the next step; the default `"async"` can lose the last one on a crash. Resume with `invoke(None, config)` |
| Run and case records | Postgres tables in schema `app`, written by the graph's nodes in the same transaction as their events | PostgreSQL | 18.7 | The records of spec section 4.3; the UI reads them, not LangGraph's internal checkpoint blobs |
| Fan-out to agent tasks (step 4) | LangGraph **`Send`**, one per ready task; results gathered with a list reducer | MIT | | `depends_on` handled by code: a task is sent only when its dependencies are settled |
| Each layer | A **subgraph** per layer (ingestion, context, agent task, consolidation) called from a node | MIT | | Keeps the master graph to the spec's messages |
| Waiting for people (review, Guardrails hold) | LangGraph **`interrupt()`**; the review service resumes with `Command(resume=decision)` | MIT | | The payload is the review request (IDs, keys, links only) |
| Messages | The spec's envelopes as Pydantic models, stored in an `events` table as the graph emits them; Postgres `NOTIFY` tells the API, which pushes them to the UI | — | | Same names and fields as the spec |
| Organise lock | Postgres advisory lock per case (`pg_advisory_xact_lock`) | — | | Released automatically if the holder crashes |
| Exactly once | Every node's side effect uses an idempotency key built from saved state (`case_id`, `run_id`, `task_id`, `attempt`), written with `INSERT … ON CONFLICT DO NOTHING` | — | | A node interrupted mid-way runs again from its start, so side effects must be safe to repeat. Replaces the separate outbox |
| Limits and budgets | Python checked in nodes, values from L6 | — | | |
| Revision plan rules | Python, rules from L6 | — | | |
| Not used | LangGraph Agent Server / Platform (commercial licence; needs Postgres and Redis); `langgraph dev`, LangGraph Studio and LangSmith (hosted; they would send traces off the machine). LangGraph runs only as a library inside the backend | | | |

## 5. Context layer and memory

| Component | Choice | Licence | Why |
| --- | --- | --- | --- |
| C1–C3, C6 | Python | — | Rule-based |
| C4, C5 Brain passes | **DSPy** modules with typed signatures, `structured` reasoning fields | MIT | |
| L0, L1, past data, run records, vault | **PostgreSQL 18**, schema `app` | PostgreSQL | One database, `reqagent` |
| Database driver | **psycopg 3** with **psycopg-pool**; **pgvector-python** for the vector type | LGPL-3.0-only / LGPL-3.0-only / MIT | 3.3.9 / 3.3.3 / 0.5.1. LGPL is fine for a library used unchanged. LangGraph's Postgres checkpointer uses the same driver |
| Migrations | Plain numbered SQL files applied by `reqagent setup` | — | No migration framework needed |
| Keyword search | **Postgres full-text search**: a generated `tsvector` column with a GIN index, ranked with `ts_rank_cd` | PostgreSQL | Built in. This is not BM25; for this dataset the difference is small. ParadeDB `pg_search` gives BM25 but is AGPL-3.0, so it isn't used |
| Vector search | **pgvector** `vector(1024)` columns (Qwen3-Embedding-0.6B has 1,024 dimensions) with an **HNSW** index, cosine distance; `hnsw.iterative_scan` on, so filtered searches still return enough rows | PostgreSQL | 0.8.7 |
| Embeddings | **Qwen3-Embedding-0.6B** through Ollama's `/v1/embeddings` | Apache-2.0 | 639 MB |
| L6 procedural, policy registry | **YAML** files in `config/`, versioned in git, loaded and validated with Pydantic | — | A release is a git tag |

## 6. Multi-agent layer

| Component | Choice | Licence | Why |
| --- | --- | --- | --- |
| Agent shell A1–A9 | Python | — | One shell for every agent |
| Agent definitions | YAML in L6, validated with Pydantic | — | Registration from the UI writes a new version |
| A4 Budget meter, A5 checkpoints | Python over Postgres | — | |
| A9 Trace emitter | **OpenTelemetry SDK** | Apache-2.0 | 1.45.2 |

### 6.1 Capabilities

| Capability | Component | Choice | Licence |
| --- | --- | --- | --- |
| Model step | M1–M5 | **DSPy** module per prompt template; `JSONAdapter`; M4 checks in Python; one repair | MIT |
| Retrieval pipeline | R1 Query builder | Python | — |
| | R2 Keyword retriever | **Postgres full-text search** (`tsvector`, GIN, `ts_rank_cd`) | PostgreSQL |
| | R3 Vector retriever | **pgvector** HNSW with **Qwen3-Embedding-0.6B** | PostgreSQL, Apache-2.0 |
| | R4 Merge | Reciprocal rank fusion in Python | — |
| | R5 Filter | SQL filters | — |
| | R6 Re-ranker | **bge-reranker-v2-m3** (CrossEncoder via sentence-transformers), **optional** | Apache-2.0; about 1.2 GB, so off by default on 8 GB |
| | R7 Result packer | Python | — |
| Index building (past data, glossary) | Splitting long records for the vector index | **langchain-text-splitters** (`RecursiveCharacterTextSplitter`) | MIT, 1.2.0 |
| Live system call | T1–T2 | Python | — |
| | T3 Tool gateway | Python: allow-list, read-only flag, pinned tool definitions, timeout, retries, rate limit | — |
| | T4 Connector | **MCP Python SDK** (`mcp` 2.3): `MCPServer` for the mock ticket system over stdio, and its client in the connector | MIT. `langchain.mcp` (beta) is the LangChain alternative; `langchain-mcp-adapters` is archived |
| | T5–T7 | Python; T6 uses the Guardrails Service | — |
| Web research | W1–W3 | Allow-list in L6; **fixture pages** served locally; optional **SearXNG** in Colima | — / AGPL-3.0 |
| | W4 Fetcher | **httpx** | BSD-3-Clause |
| | W5 Content extractor | **trafilatura** | Apache-2.0 (2.4.0) |
| | W6–W7 | Guardrails Service; local folder | — |
| Policy registry read | — | YAML loader | — |
| Rule engine | — | Python (quote, value, enum, schema, coverage, time window, rule-type policies) | — |

### 6.2 Identity and access

| Component | Choice | Licence | Why |
| --- | --- | --- | --- |
| Identity service | Python, issuing grants as signed tokens with **PyJWT** (EdDSA, expiry at the task deadline) | MIT | 2.15.1 |
| Permission check | **cedarpy** (Cedar): principal (agent identity), action, resource, component | Apache-2.0 | 4.12.2; fits the role and component-binding model. OPA (Apache-2.0) as an alternative |
| Secrets | **keyring** (macOS Keychain) + **python-dotenv** for settings that aren't secret | MIT / BSD-3-Clause | The API key never sits in a file |
| Token vault encryption | **cryptography** (Fernet), key in the Keychain | Apache-2.0 OR BSD-3-Clause | Version to be checked when the vault is built |

## 7. Consolidation layer

| Component | Choice | Licence | Why |
| --- | --- | --- | --- |
| K1, K3, K4, K8–K11 | Python | — | Rule-based |
| K2 Drafter, K5 Critics model step | **DSPy** modules, `structured` reasoning | MIT | |
| K6 Policy Agent | Agent shell + DSPy judge; rule-type policies in the rule engine | MIT | |
| K7 Guardrails check | Guardrails Service (Presidio, injection classifier) + an insider-information term list in L6 | MIT | |
| K9 Markdown | **Jinja2** templates | BSD-3-Clause | |
| K9 PDF | **markdown-it-py** → HTML → **WeasyPrint** | MIT / BSD-3-Clause | 4.3.0 / 70.0; needs Pango from Homebrew. Alternative: pandoc (installed, GPL as a CLI) with Typst (Apache-2.0) |

## 8. Review, publishing, archive

| Component | Choice | Licence | Why |
| --- | --- | --- | --- |
| Review channel stand-in | The UI's review screen (section 10) | — | Typed feedback, as specified |
| Scripted reviewer | JSON file replayed by the orchestrator | — | Reproducible sample run |
| Publisher | Python | — | |
| Document repository | S3 bucket `reqagent-repository`, with the version index in Postgres; versions never overwritten | — | Same rules as the spec |
| Case archive | S3 bucket `reqagent-archive`, written once; the store refuses a second write | — | |

## 9. Observability and evaluation

**OpenTelemetry collects everything; Jaeger shows it.** Every component, LangGraph node and DSPy call emits OpenTelemetry spans to a local **OpenTelemetry Collector**, which masks them, queues them on disk and sends them to **Jaeger**. The UI's Observability screen reads traces from Jaeger's API, and Jaeger's own UI is there for the full view. LLM-specific views (tokens, model, template version, repairs, cost) are built in our UI from span attributes and our own records. The live flow diagram is driven by the orchestrator's events in Postgres, which are application state, not observability.

| Component | Choice | Licence | Version | Why |
| --- | --- | --- | --- | --- |
| Pipeline spans | **OpenTelemetry SDK** around every component, step and capability call, with the spec's attributes (IDs, counts, status, reason codes) | Apache-2.0 | 1.45.2 | One trace per case (`trace_id` set by the Gateway) |
| LangGraph spans | **openinference-instrumentation-langchain** (`LangChainInstrumentor`), which instruments LangGraph's runnables | Apache-2.0 | 0.1.90 | Each node a span; no LangGraph-specific service needed |
| DSPy spans | **openinference-instrumentation-dspy** (`DSPyInstrumentor`) | Apache-2.0 | 0.1.58 | DSPy emits no spans itself. Model, token counts, latency per call; nested under the LangGraph node that called it |
| Export from the app | **OTLP over HTTP** (`opentelemetry-exporter-otlp-proto-http`) to the Collector at `localhost:4318` | Apache-2.0 | 1.45.2 | Batch span processor |
| Collector | **OpenTelemetry Collector Contrib** (`otel/opentelemetry-collector-contrib`) | Apache-2.0 | 0.166.0 | `memory_limiter` and `batch` processors; the **redaction** processor keeps only allow-listed attributes (a second guard behind the app's own masking); a `file_storage` sending queue, so spans aren't lost while Jaeger restarts |
| Trace store and viewer | **Jaeger v2** (`jaegertracing/jaeger`) with **Badger** storage on a volume and a retention TTL | Apache-2.0 | 2.23.0 | About 200 MB. Keeps traces across restarts. Its UI shows the trace tree, timings and attributes; its query API (`/api/v3/traces/{trace_id}`) feeds our Observability screen |
| Content in traces | **Off**: OpenInference's `OPENINFERENCE_HIDE_INPUTS` and `OPENINFERENCE_HIDE_OUTPUTS` set to true, the app's masking processor, and the Collector's redaction processor | — | | The spec says traces hold IDs and counts, never content. The UI shows content from the step records in Postgres instead |
| Metrics and watched signals | Computed from the Postgres records and events (stuck runs, deadline misses, failures by reason, quarantine and Brain-check drop rates, time waiting on people, load) and from span attributes (tokens, calls, durations) | — | | Shown in the UI. No separate metrics server: Prometheus and Grafana would add memory for little gain here |
| Evals | **dspy.Evaluate** + **pytest** for the suites; results stored in Postgres (`eval_runs`, `eval_items`) and shown in the UI | MIT | pytest 9.2 | Golden sets and the answer key; replay mode for repeatable runs |
| Human annotation | Annotation screen in our UI; two annotators per item; stored in Postgres (`annotations`) | — | | |
| Prompt management | Prompts stay in **L6 in git** (DSPy signatures and templates); each model-call span carries the template ID and version | — | | One source of truth |
| Not used | Langfuse (self-hosted needs 16 GB; cloud sends traces off the machine), LangSmith, MLflow, Arize Phoenix (Elastic-2.0, not OSI), Prometheus and Grafana | | | |

## 10. UI

A **React** single-page app, talking to a **FastAPI** backend over JSON and server-sent events. It shows every component of the flow diagram; the screens are in the plan.

| Need | Choice | Licence | Version | Why |
| --- | --- | --- | --- | --- |
| Framework and build | **React 19** + **Vite** (TypeScript) | MIT | 19.3.1 / 8.4.0 | Pin Vite: the latest release is days old |
| Routing | **React Router** | MIT | 8.5.3 | One route per screen |
| Server data | **TanStack Query** | MIT | 5.108.4 | Caching and refetching of API data |
| API types | **openapi-typescript**, generated from the backend's OpenAPI, which is built from the same Pydantic schemas | MIT | pinned at scaffold | The UI and the backend share one set of schemas; version to be checked when the UI is scaffolded |
| Live flow diagram | **React Flow** (`@xyflow/react`) | MIT | 13.0.3 | Custom nodes for every box of the diagram; animated edges; status colours updated per event. The paid "Pro" add-ons are not needed |
| Live updates | Browser `EventSource` ← **FastAPI native server-sent events** (`fastapi.sse`) | MIT | FastAPI 0.165.0 | One stream per case, fed from the event table; no WebSocket needed |
| Markdown (BRD, ERD) | **react-markdown** | MIT | 10.1.0 | |
| JSON input and output viewer | **react-json-view-lite** | MIT | 2.5.0 | Smallest option |
| Charts (tokens, limits, timings) | **Recharts** | MIT | 3.11.2 | |
| Styling | **CSS modules** | — | built into Vite | No extra dependency. Tailwind v4 (MIT) if preferred |
| Backend API | **FastAPI** + **uvicorn** | MIT / BSD-3-Clause | 0.165.0 | Same process as the orchestrator |
| UI tests | **Vitest** + **React Testing Library**; one **Playwright** smoke test | MIT / MIT / Apache-2.0 | latest at build time, pinned | Versions to be checked when the UI is scaffolded |

## 11. Dataset creation (not part of the runtime)

| Need | Choice | Licence | Notes |
| --- | --- | --- | --- |
| Call audio from a script | **Piper** TTS, two voices | Not yet verified: the maintained fork may be GPL-3.0, and each voice has its own licence | Dataset creation only, never shipped in the runtime. macOS `say` is a non-FOSS fallback |
| PDF of the compliance document | Same renderer as K9 | — | |
| Macro spreadsheet | **openpyxl** plus a VBA part from a template | MIT | Must be rejected, never run |

## 12. Memory budget on 8 GB

| Item | Memory | When |
| --- | --- | --- |
| macOS and apps | about 3.0 GB | Always |
| Docker VM: Postgres 18 with pgvector | about 0.3 GB | Always |
| Docker VM: LocalStack (S3 only) | about 0.1 GB | Always |
| Docker VM: OpenTelemetry Collector and Jaeger | about 0.3 GB | Always |
| Python backend (FastAPI, LangGraph) | about 0.5 GB | Always |
| React dev server (Vite) and browser tab | about 0.5 GB | While the UI is open |
| Embedding model (Ollama) | about 0.7 GB | Loaded on use, unloaded when idle |
| Injection classifier + Presidio | about 0.9 GB | Ingestion and the consolidation Guardrails check |
| Speech to text (`small`) | about 0.5–1 GB | Only while the audio adapter runs |
| Diarization (sherpa-onnx) | under 1 GB | Only while the audio adapter runs |
| Re-ranker | about 1.2 GB | Off by default |
| **Peak** | **about 7.5 GB** during audio ingestion, **about 6 GB** otherwise | Tight but within 8 GB; models load one at a time |

## 13. Licence notes

| Item | Note |
| --- | --- |
| LLM API | Not FOSS; the only exception. Free tiers are terms of service, not licences: Gemini's free tier may use prompts for training and human review, so only invented data goes through it; Groq keeps no data by default |
| ClamAV, ffmpeg, pandoc, SearXNG | GPL or AGPL, run as separate programs, optional; fine for a local prototype |
| psycopg | LGPL-3.0-only; used as an unmodified library |
| Jaeger, OpenTelemetry Collector | Apache-2.0; run as containers |
| LangChain | `langchain-community` was sunset in May 2026 and `langchain-mcp-adapters` is archived; neither is used. Only `langchain-text-splitters` (and optionally `langchain.mcp`, beta) |
| LangGraph | The library is MIT; its Agent Server is commercially licensed and isn't used |
| oletools, openpyxl, python-pptx | No release in over a year; stable, but watch |
| Injection classifier | The chosen model is MIT; pin a local copy |
| Avoided | PyMuPDF (AGPL, linked library), MinIO as our own object store (archived; files stay on disk), LLM Guard (archived), Arize Phoenix (Elastic-2.0), Llama Prompt Guard (gated), Gemma 3 (gated), SQLite (replaced by Postgres) |
