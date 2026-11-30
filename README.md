# Enterprise Requirement Analysis Agent

An AI digital worker that turns raw, fragmented business inputs (a customer call, a PRD, a compliance PDF, a Slack
export, emails, screenshots, spreadsheets) into engineering-ready requirements: a **BRD** and an **ERD**, as JSON,
Markdown and PDF, where every requirement says *why*, with its evidence.

The sample case, **RC-2026-0142**, is a fictional bank asking for GenAI data-loss prevention.

## Submission

| What | Where |
| --- | --- |
| Candidate-created enterprise dataset | [`dataset/`](dataset/) (the sample case's input files: [`dataset/cases/RC-2026-0142/`](dataset/cases/RC-2026-0142/)) |
| Sample generated output | [`outputs/RC-2026-0142/`](outputs/RC-2026-0142/) (BRD and ERD in [`documents/`](outputs/RC-2026-0142/documents/)) |
| Architecture and design | [`architecture/architecture-and-design.pdf`](architecture/architecture-and-design.pdf) |
| AI as digital labour | [`architecture/Ai-as-digital-labour.pdf`](architecture/Ai-as-digital-labour.pdf) |

## How it works

```
package ──► Ingestion ──► Orchestrator ──► Context Brain ──► Agents (in parallel) ──► Consolidation ──► Publish draft
                              │                                                                        │
                              └──────────────── Review (a person, or a scripted reviewer) ◄─────────────┘
                                   approved: update context and past data ─► publish approved version ─► archive
```

- **Orchestrator:** rule-based, checkpointed; every step has a deadline, retries and a recorded failure, and a crash at
  any point recovers.
- **Ingestion:** one adapter per file type (audio, PDF, Office, email, chat, images, zip); a Guardrails check tokenises
  personal data, quarantines injected or hidden text and rejects macros.
- **Context Brain:** extracts quoted items from every part, organises them into topics and needs, and builds one task
  per need.
- **Agents:** fixed plans built from capabilities (past cases, live ticket checks, web research, policy checks);
  permissions and budgets are enforced in code.
- **Consolidation:** drafts the requirements with their rationale, checks them, runs critics and the policy check, and
  builds the documents and the review pack.
- **Evidence trail:** model steps write numbered notes that cite their inputs; code checks them before they are used.
- **Observability:** one trace per case (Jaeger), and per-step latency, model calls, cost and failures.

## video recording
https://drive.google.com/file/d/11JtWsu9yH_VyAydf0k4AprhzyrRJv7f4/view?usp=drive_link

## Prerequisites

- macOS or Linux, 8 GB RAM, Docker with Compose v2
- Python 3.12 with [uv](https://docs.astral.sh/uv/); Node 24 for the UI
- Tesseract (`brew install tesseract`)
- Optional: a Gemini API key. Without one, a mock model is used (see below)

## Run it: one command

```bash
uv sync                        # Python dependencies
cp .env.example .env           # then put your Gemini key in .env: GEMINI_API_KEY=...  (optional, see below)
make up
```

`make up` does everything, in order:
1. starts Postgres, LocalStack (S3), the OpenTelemetry Collector and Jaeger in Docker, and creates the tables;
2. loads the demo data: the earlier case's approved decisions (past data) and the researched knowledge base;
3. starts the backend and the UI: open **http://localhost:5173** (see [UI](#ui)) and submit a package. Ctrl-C stops
   the servers.

Earlier cases and runs are kept across restarts, so they stay in the UI. To start over: `make fresh`, then `make up`.

**With or without a key.** With `GEMINI_API_KEY` in `.env` (a free key from https://aistudio.google.com/apikey), the
run uses Gemini. Without one, a mock model stands in for the language model: only the model's text is mocked, so every
check after it runs as it would with Gemini. `.env` is git-ignored; never commit it.

**Other commands** (optional):

```bash
make run                                       # run the sample case RC-2026-0142 end to end into outputs/ (scripted reviews)
make run CASE=dataset/unseen/pkg-new           # the same pipeline on new, unseen input
make run REVIEWS=                              # stop at the first review and decide it yourself in the UI
make down                                      # stop the services, keeping the data
make fresh                                     # delete every case, record and stored file (start over)
make test                                      # all tests
```

## Output

`outputs/<case_id>/`, written by `make run` and by every case run from the UI (after each round, a review decision, a
resume, and the approval), so the demo's results are always on disk:

| Path | Contents |
| --- | --- |
| `README.md` | Summary of the run |
| `documents/` | The BRD and ERD, every version (draft and approved), as JSON, Markdown and PDF |
| `review/` | The review pack, provenance and review decisions |
| `archive/` | The case archive |
| `run/` | Event log, per-step metrics, the flow, the checked reasoning |
| `validation.md` | Every message and document checked against its schema |
| `answer_key_eval.json` | For a case with an answer key (`dataset/answer_key/`): what was expected, found and missed |

## UI

`make up` starts the UI at the end. To start only the servers again later (the data is kept): `make serve`.

| What | Where |
| --- | --- |
| **UI** (React) | http://localhost:5173 |
| Backend API (FastAPI; the UI calls it under `/api`) | http://localhost:8000 (API docs: http://localhost:8000/docs) |
| Traces (Jaeger) | http://localhost:16686 (service `reqagent`) |

**Sign in** by picking a demo user (no password). Each sees what their role allows:

| User | Role | Use it to |
| --- | --- | --- |
| Daniel Ortiz (`u-1007`) | Requirement owner | Read the documents; approve, reject with typed feedback, or close a review |
| Leo Martins (`u-1042`) | Submitter | Submit a package (a submitter may not review their own case) |
| Clara Neumann (`u-priv-1`) | Privacy owner | Decide a Guardrails hold on personal data |
| Audrey Collins (`u-audit-1`) | Auditor | Read every case, document, hold and step record; decide nothing |

**Screens:** Cases → a case's **Live flow** (each layer lights up as the case moves), **Runs and timeline** (latency, model calls, tokens and cost per step), **Documents** (BRD and ERD, every version, as Markdown, JSON or PDF), **Review**, **Traces**; plus **Submit** a package, the **Knowledge base** (each document's Guardrails result when it was indexed) and **Evals**: model steps from real runs (calls answered, failed or refused, tokens, time), a case's output against its answer key (`dataset/answer_key/`), each agent's golden set and each collection's retrieval scores (run by `make seed`).

A case's **Runs and timeline** screen also shows every **prompt sent to a model** (exactly as the model saw it, with its answer), the **messages sent** (Slack, email, inbox: an approval is posted to the case's Slack channel), and what the approval **added to the context** (the approved requirements, decisions, open questions and terms that later cases find).

**A failed case** says where it stopped. Sign in as Adrian Moreau (`u-admin-1`, platform admin) and press **Resume from checkpoint**: the step it stopped in runs again with fresh attempts, and each layer starts from its own checkpoint.

**Two ways to use it:**
- **See the sample run:** run `make run` in another terminal, then open the case RC-2026-0142: its flow, every document version, the review decisions and the traces.
- **Review it yourself:** with the servers running, run `make run REVIEWS=` in another terminal. The case stops at the first review. Sign in as Daniel Ortiz, open the case, read the documents, then approve, or reject with feedback points (the screen previews the revision plan before you confirm), and watch the next round run.

Screenshots of every screen are in `ui/screenshots/`.

## Tests

```bash
make test
```

## Repository

| Path | Contents |
| --- | --- |
| `src/reqagent/` | The agent: one package per layer, plus the orchestrator |
| `config/`, `policies/` | Configuration, prompt templates, agent definitions, policies |
| `dataset/` | The sample case's input files, an earlier case, mock systems, scripted reviews, an answer key, unseen input |
| `data/knowledge/` | Researched documents for the knowledge base |
| `architecture/` | Architecture and design, and AI as digital labour (PDF) |
| `docs/` | Design documents |
| `ui/` | The React UI |
| `outputs/` | The sample run |

## License

MIT. See `LICENSE`.
