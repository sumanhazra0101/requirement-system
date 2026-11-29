# Enterprise Requirement Analysis Agent — Agent Design Specifications

> **Document type:** Component design specification · **Version:** 1.1 · **Status:** Issued for review · **Date:** 2026-11-27
> **Companion to:** [Architecture Design Document](context-brain-architecture.md) (the "ADD")
> **Audience:** Engineers building, operating and evaluating the agents
> **Normative relationship:** the ADD defines the architectural contracts: boundaries, invariants, permissions and data ownership. This document specifies how each agent satisfies them. Where the two disagree, **the ADD wins**. The models, prompts, budgets and thresholds named here are the current implementation baseline. They are tuned through evals and can be replaced without an architecture change.

---

## Contents

1. [Agent anatomy: the common components](#1-agent-anatomy-the-common-components)
2. [Specification template](#2-specification-template)
3. [Analyst](#3-analyst)
4. [Reconciler](#4-reconciler)
5. [Critic](#5-critic)
6. [Researcher](#6-researcher)
7. [Shared typed contracts](#7-shared-typed-contracts)
8. [Prompt programming details](#8-prompt-programming-details)
9. [Budgets and limits](#9-budgets-and-limits)
10. [Agent-level evals and telemetry](#10-agent-level-evals-and-telemetry)

---

## 1. Agent anatomy: the common components

Every agent is assembled from the same twelve components inside a common **agent runtime shell**. The uniformity is deliberate. Security, budgets, telemetry and output validation are enforced by the shell, not left to each agent's prompt. An agent differs only in its instructions, its model binding, which tools it is granted, and its control loop.

```mermaid
flowchart LR
    ORC{{"Orchestrator activity<br/>case, snapshot, step"}}
    subgraph SHELL["Agent runtime shell"]
        CL["C7 Control loop<br/>chain or bounded loop"]
        INS["C2 Instructions<br/>role, rubric, compiled program"]
        WS["C5 Working state<br/>per-invocation scratch"]
        ID["C1 Identity and permissions<br/>agent principal, OPA policy"]
        CA["C4 Context access<br/>pinned core, InformationNeed"]
        TL["C6 Tools<br/>typed, permissioned"]
        MB["C3 Model binding<br/>tier, model class, thinking budget"]
        BM["C10 Budget meter"]
        OC["C8 Output contract<br/>schema, constrained decoding"]
        GR["C9 Guardrails<br/>input marking, output checks"]
        TE["C11 Telemetry"]
        EV["C12 Evaluation hooks"]
    end
    subgraph PLAT["Platform services"]
        CTX["Context Service"]
        GW["Model gateway"]
    end
    L0[("L0 business records")]
    VER["Verifier and Quality Engine"]

    ORC --> CL
    INS --> CL
    CL <--> WS
    CL --> CA
    CL --> TL
    CL --> MB
    CL --> OC
    ID -.->|"permits"| TL
    BM -.->|"caps"| MB
    CA --> CTX
    TL --> CTX
    MB --> GW
    OC --> GR
    GR -->|"typed messages, idempotent key"| L0
    L0 --> VER
    CL -.-> TE
    CL -.-> EV
```

| # | Component | What it is | Implementation baseline | Architectural rule it enforces |
|---|---|---|---|---|
| C1 | **Identity & permissions** | The agent's own principal, separate from users and services | Workload identity issued by the platform; OPA policy per agent; tool allow-list | Least privilege; readers of untrusted content hold no write or outbound tools (ADD ADR-34) |
| C2 | **Instructions** | Role, task, rubric and output guidance | Versioned in the L6 registry; for Analyst links, a DSPy signature + compiled program; Reconciler and Critic hand-authored | Instructions change only through the eval gate (ADD §9.6.6) |
| C3 | **Model binding** | Which model class serves the agent, and with what limits | Tier and model class via the model gateway; thinking budget; pre-evaluated failover list | Static, eval-based tier assignment (ADD ADR-08); no silent failover outside the evaluated list |
| C4 | **Context access** | How the agent obtains evidence | Context Service client; pinned core; `InformationNeed` requests; requester-scoped ACL | Agents never query stores directly; every block carries provenance and taint |
| C5 | **Working state** | State during one invocation | In-memory scratch; reads its L0 slice; never mutates other agents' records | L0 records are owned by the Agent Execution context (ADD §5.5) |
| C6 | **Tools** | Typed capabilities the agent may call | Context Service queries, evidence expander, allow-listed fetch (Researcher only) | Tools are typed, read-only for all agents, audited at the gateway |
| C7 | **Control loop** | How steps are sequenced and when to stop | Fixed prompt chain (Analyst), rules-then-adjudication (Reconciler), single pass + delta round (Critic), bounded loop (Researcher) | Explicit stop conditions; repetition detection on completed invocations |
| C8 | **Output contract** | The typed result | Pydantic model; constrained decoding; one retry on validation failure, then fail the step | Schema validation at every boundary (ADD ADR-05) |
| C9 | **Guardrails** | Checks before anything is emitted | Evidence wrapped and stubbed on input; pre-emit checks for citation presence, `ASSUMPTION` labelling of unsourced numbers, and taint propagation | Evidence or it didn't happen; untrusted by default |
| C10 | **Budget meter** | Cost and resource limits | Token, thinking, call and wall-clock limits; ledger check before every model call | Budgets enforced in code, never by prompt (ADD §12.4.4) |
| C11 | **Telemetry** | What the agent reports | OTel `invoke_agent` span with low-cardinality attributes; content by reference only | Content capture off; replayable from pinned versions (ADD §12.2) |
| C12 | **Evaluation hooks** | How the agent is measured | Eval-slice IDs per link; shadow-mode flag; recorded inputs for replay | Every capability has an offline eval and an online signal |

**Invocation lifecycle (same for every agent).**
1. The Orchestrator starts an activity with `(case_id, snapshot_id, step, idempotency_key)`.
2. The budget meter checks the projected cost against the ledger.
3. Context access builds the packet: pinned core first, then step evidence.
4. The instructions are rendered with stable-prefix rendering (§8.1).
5. The model is called via the gateway with constrained decoding.
6. The output contract validates the result. If it fails, one retry with the validation error; if that fails, the step fails.
7. Guardrails run their pre-emit checks.
8. For looping agents only, tools are called and the loop continues within its caps.
9. Typed messages are appended to L0 under the idempotency key.
10. Telemetry is emitted.
11. A status is returned: `OK`, `DEGRADED`, `ESCALATE` or `FAILED`.

---

## 2. Specification template

Each agent below is specified with the same fields:

| Field | Meaning |
|---|---|
| Mission & accountability | What the agent is responsible for, and what it is explicitly not responsible for |
| Runs when | Stage triggers (ADD §8.9) |
| Inputs / outputs | Typed contracts (§7) and their consumers |
| Components | How C1–C12 are instantiated for this agent |
| Procedure | Steps of its control loop |
| Hard rules | Invariants it must never violate |
| Stop & escalation | When it stops and where unresolved work goes |
| Failure modes | What goes wrong and how it recovers |
| Verified by | Who checks its output |
| Evals | Offline and online measures with initial thresholds |
| Observability | Span attributes and metrics |
| Security boundary | What it can never do |

---

## 3. Analyst

### 3.1 Mission & accountability
- **Mission:** the single author of the requirement set. It turns case evidence into claims, findings, questions and a draft Requirement Analysis Output, and revises the draft in response to verification and critique.
- **Accountable for:** completeness of extraction, traceability of every item, and correct use of `ASSUMPTION` / `OPEN_QUESTION` labels.
- **Not accountable for:** resolving conflicts (Reconciler), deciding priority or scope (humans), or verifying itself (Verifier, Critic).

### 3.2 Runs when
- Links 1–2 at stages 1–2a.
- Links 3–5 at stage 2b, in parallel with the Reconciler.
- Link 6 at stage 3 (interim draft) and stage 5 (Engineering-ready candidate).
- Link 7 after Verifier or Critic findings, at most 2 rounds per pass.

### 3.3 Components

| Component | Analyst instantiation |
|---|---|
| C1 Identity | `agent:analyst`; read-only Context Service; no external tools |
| C2 Instructions | Seven DSPy modules (one per link); links 2, 3, 5 and 6 compiled offline; link-specific rubrics from L6 |
| C3 Model binding | Links 1–2: small tier (baseline Qwen3.6-35B-A3B). Links 3–7: mid tier (baseline Qwen3.8-27B, FP8 if self-hosted). Thinking off for links 1–2; step-level CoT for links 4–6 |
| C4 Context access | Pinned core + per-link `InformationNeed`; full-context mode below the threshold (ADD §7.3); `expand_evidence(id)` for long transcripts |
| C5 Working state | Per-link scratch; reads the claim set, findings, conflict records and answers from L0 |
| C6 Tools | `context.query`, `context.expand_evidence`, `impact.subgraph` (read-only, Code Impact Service) |
| C7 Control loop | Fixed 7-link chain; links 2 (per artifact) and 3–5 run concurrently; link 7 bounded to 2 rounds |
| C8 Output contract | `CaseBrief`, `Claim[]`, `Finding[]`, `ClarifyingQuestion[]`, `DraftRequirementSet`, `ChallengeResponse[]` (§7) |
| C9 Guardrails | Pre-emit: every FR/NFR/AC has ≥ 1 evidence ID or is an `ASSUMPTION`; unsourced numbers labelled; external-origin taint propagated to fields |
| C10 Budget | ≤ 100k input tokens per link invocation; link 2 per artifact ≤ 25k |
| C11 Telemetry | `invoke_agent` span `Analyst.link<N>`; attributes: link, prompt/program version, items emitted, assumptions emitted |
| C12 Eval hooks | Per-link eval slices: extraction F1, gap recall, draft faithfulness, AC testability |

### 3.4 Links (procedure)

| Link | Purpose | Input | Output | Tier / reasoning | Runs |
|---|---|---|---|---|---|
| 1 Triage | Frame the case | Artifact manifest, first-pass summaries, requester note | `CaseBrief` | Small; structured, no CoT | Once |
| 2 Extract | Claims from one artifact | One artifact's evidence blocks | `Claim[]` with type, author/speaker + role, utterance time, asserted validity, evidence IDs | Small; structured, no CoT | Parallel per artifact |
| 3 Precedent | "Have we seen this before?" | CaseBrief + L2/L4b results | `Finding{PRECEDENT}`: same / changed / new, lessons; or "no precedent" + receipt | Mid | Parallel with 4, 5 |
| 4 Impact & reality | What it touches; what stops us | Code Impact subgraph (repository and deployment facts) + L5 | `Finding{IMPACT}`, `Finding{CONSTRAINT}` with scope; or "skipped: no repo" | Mid; CoT | Parallel with 3, 5 |
| 5 Gaps & questions | What nobody said | Claims + L6 checklists + receipts | `Finding{GAP}` citing receipts; `ClarifyingQuestion[]` (owner *role*, blocking?, default *candidate*) | Mid; checklist chain + CoT | Parallel with 3, 4 |
| 6 Draft | Write the requirement set | Packet + findings + conflict records + answers + obligation manifest | `DraftRequirementSet` (FR/NFR/data/interface/transition, AC, assumptions, glossary, proposed priority with basis, obligation links) | Mid; step CoT | Per pass |
| 7 Revise | Respond to verdicts and challenges | Verdicts + challenges | `ChallengeResponse[]` (ACCEPT + revision / REBUT + new evidence / ESCALATE) | Mid | ≤ 2 rounds |

**DSPy signature skeletons** (field order matters: `pinned_core` is always first and is rendered as the shared prefix, §8.1):

```python
class TriageCase(dspy.Signature):
    """Frame the requirement case: problem, case type, stakeholders, sources, complexity."""
    pinned_core: str = dspy.InputField()
    artifact_manifest: list[ArtifactSummary] = dspy.InputField()
    requester_note: str = dspy.InputField()
    brief: CaseBrief = dspy.OutputField()

class ExtractClaims(dspy.Signature):
    """Extract every requirement-relevant claim from ONE artifact. Cite evidence IDs.
    Classify claim type. Never infer beyond the text. Reported speech is never a DECISION."""
    pinned_core: str = dspy.InputField()
    evidence_blocks: list[EvidenceBlock] = dspy.InputField()
    claims: list[Claim] = dspy.OutputField()

class FindGapsAndQuestions(dspy.Signature):
    """Apply the checklist to the claims. Report gaps with the search receipts that show
    what was searched. Draft one targeted question per gap, with owner role, why it
    matters, blocking flag and a default candidate."""
    pinned_core: str = dspy.InputField()
    claims: list[Claim] = dspy.InputField()
    checklist: list[ChecklistItem] = dspy.InputField()
    receipts: list[SearchReceipt] = dspy.InputField()
    gaps: list[Finding] = dspy.OutputField()
    questions: list[ClarifyingQuestion] = dspy.OutputField()

class DraftRequirements(dspy.Signature):
    """Write requirements and acceptance criteria. Every item cites evidence or is an
    ASSUMPTION linked to a question. Numbers must be cited, lexicon-equivalent, or carry
    a derivation formula. Propose (never decide) priority with a basis. Link each item
    to the obligations it satisfies."""
    pinned_core: str = dspy.InputField()
    claims: list[Claim] = dspy.InputField()
    findings: list[Finding] = dspy.InputField()
    conflicts: list[ConflictRecord] = dspy.InputField()
    decisions: list[HumanDecision] = dspy.InputField()
    obligations: list[ObligationRecord] = dspy.InputField()
    draft: DraftRequirementSet = dspy.OutputField()
```

### 3.5 Hard rules
1. Every FR/NFR/AC cites ≥ 1 evidence ID, or is labelled `ASSUMPTION` and linked to a question.
2. Every number is cited, lexicon-equivalent, or carries a verifiable `derivation_formula`. Otherwise the item is an `ASSUMPTION` (Verifier V3n).
3. A `PROPOSAL`-type source can never produce a MUST.
4. Priority is **proposed** with a basis. It is decided by the Product Owner, and it never overrides an applicable mandatory obligation.
5. The Analyst never resolves conflicts. It consumes `ConflictRecord`s and `HumanDecision`s.
6. Defaults for unanswered questions are candidates. They apply only if the question is non-blocking, the default is sourced from T1–T3 or L6, and nothing touches security posture, obligations, scope, priority or deadlines.
7. Inferred requirements are labelled `INFERRED`, with their premises and derivation rule.

### 3.6 Stop & escalation
- Each link stops when its output validates.
- Link 7 stops after 2 rounds. Unresolved items go to HITL-2 with both positions shown.
- Budget exhaustion produces a `DEGRADED` status and an explicitly incomplete Discovery draft.

### 3.7 Failure modes and recovery

| Failure | Detection | Recovery |
|---|---|---|
| Missed claim (extraction recall) | S4 coverage audit; Critic; eval slice | Re-run link 2 on the artifact with the coverage gap highlighted |
| Over-interpreting a speculative remark | V4 + the PROPOSAL rule; Critic | Downgrade to `ASSUMPTION` and link a question |
| Unsourced number | V3n | Remove, or label `ASSUMPTION` |
| Schema failure | C8 validation | One retry with the error, then fail the step |
| Context overflow | Budget meter | Switch to retrieval mode with pinning; drops recorded |
| Provider outage | Gateway | Retry; failover within the evaluated list for the tier |

### 3.8 Verified by
Verifier (V1–V7, every item) → Quality Engine (tier D, every item; tier L, advisory) → Critic (once, on the Engineering-ready candidate) → RACI approvers.

### 3.9 Evals (initial thresholds; ADD §9.6)
- **Link 2:** claim recall ≥ 0.85 and precision ≥ 0.80 against the adjudicated key.
- **Link 5:** seeded-gap recall ≥ 0.80; question usefulness ≥ 4.0/5 (two raters, weighted κ).
- **Link 6:** faithfulness non-inferior to humans (Δ = 0.03); AC testability ≥ 0.90; assumption rate ≤ 0.15.
- **Consistency:** requirement-set Jaccard ≥ 0.85 across 3 runs.

### 3.10 Observability
- **Span:** `Analyst.link<N>`, carrying prompt/program version, model snapshot, tokens (in/out/cached/reasoning), items emitted, assumptions emitted and receipts cited.
- **Metrics:** per-link latency, validation-retry rate, assumption rate.

### 3.11 Security boundary
- **Cannot:** write outside L0, message humans (the Orchestrator routes questions), call external services, see raw quarantined content, or see the Critic's context.
- **Its output** is drafts only. Nothing it writes becomes institutional memory without signed approval.

### 3.12 Worked example (DLP case)
Link 5 checks the claims against the NFR checklist item "failure behaviour".
- **Gap found:** no source states fail-open or fail-closed behaviour.
- **Receipt:** "not found in L1 (7 artifacts), L3 policy corpus, or L2". The precedent RC-2025-0088 reports a fail-mode toggle added after launch.
- **Question Q4**, to the proxy engineering lead, marked blocking: "What added p95 latency is acceptable for inline GenAI inspection, and should enforcement fail open or closed when the inspector is unavailable?"
- **Default candidate:** none may apply, because the question touches security posture.

---

## 4. Reconciler

### 4.1 Mission & accountability
- **Mission:** detect, classify and resolve conflicts between sources, or escalate them with decision-ready options.
- **Accountable for:** no conflict silently disappearing, and correct application of the authority, obligation and time rules.
- **Not accountable for:** writing requirements, or making decisions that need human authority.

### 4.2 Runs when
- Stage 2b, on claim set v1.
- Again whenever new evidence arrives (answers, decisions, uploads), on new × existing claims.
- At HITL-4, for portfolio checks through the Authority Engine.

### 4.3 Components

| Component | Reconciler instantiation |
|---|---|
| C1 Identity | `agent:reconciler`; read-only Context Service, registry and contract-system queries; no external tools |
| C2 Instructions | Hand-authored adjudication rubric (L6); optimizer changes proposed only, reviewed by a human |
| C3 Model binding | Prefilter: small tier. Adjudication: frontier, Sol-class default; thinking ≤ 6k per cluster |
| C4 Context access | Pinned core + per-cluster evidence (≤ 20k); **independent obligation path**: direct registry and contract-system lookups by case entities |
| C5 Working state | The cluster under adjudication; candidate pairs; Authority Engine results |
| C6 Tools | `authority.evaluate`, `authority.obligation_manifest`, `context.query`, `facts.lookup` (incl. other cases' PENDING_PROMOTION facts) |
| C7 Control loop | Deterministic rules first (R0–R7, relation table) → small-model prefilter on remaining pairs → frontier adjudication per topic cluster (≈ 3–4 per case) |
| C8 Output contract | `ConflictRecord[]` (atomic per claim pair), `FactProposal[]`, HITL-2 options |
| C9 Guardrails | Each record cites both spans; escalation is forced deterministically when R4 applies; the LLM label can never downgrade an R4 escalation |
| C10 Budget | ≤ 20k input + ≤ 6k thinking per cluster; ≤ 6 clusters per pass |
| C11 Telemetry | `Reconciler` span: clusters, records by relation, escalations by rule, portfolio conflicts |
| C12 Eval hooks | Conflict slice (≥ 150 labelled pairs), escalation-correctness slice, obligation slice |

### 4.4 Procedure
1. **Load the applicable-obligations manifest** from the Authority Engine. Inject any mandatory obligation not present in the claim set as a synthetic claim, with registry or contract evidence.
2. **Deterministic pass:** applicability (R0), validity windows (R1), relation table (R2), same-author recency (R3), mandatory escalation (R4).
3. **Prefilter** the remaining claim pairs with entity overlap and opposing modality.
4. **Adjudicate** surviving pairs per topic cluster: `CONTRADICTS / REFINES / COMPATIBLE / UNRELATED`, citing both spans.
5. **For escalations,** build options. Each states its effort range, demand evidence, and obligation consequence: what change, if any, the obligation type requires.

### 4.5 Hard rules
1. It cannot resolve anything R4 marks for escalation.
2. It cannot create exceptions or amendments:
   - internal-policy exceptions need the policy owner + GRC;
   - contract changes need an authorized amendment;
   - legal obligations cannot be excepted.
3. A `REFINES` verdict against a mandatory obligation is still escalated.
4. Conflict records are atomic per claim pair, and grouped only in the UI.

### 4.6 Stop & escalation
- It stops when every candidate pair is decided or escalated.
- Escalations go to HITL-2.
- Portfolio conflicts found at HITL-4 abort promotion and return the case to HITL-2.

### 4.7 Failure modes and recovery

| Failure | Detection | Recovery |
|---|---|---|
| Missed conflict (shared retrieval miss) | Obligation manifest + S6; Critic; seeded-conflict evals | Independent obligation path; Critic omission audit |
| Paraphrase misses exact matching | Prefilter recall eval | Small-model normalization proposals to the predicate vocabulary |
| Alert fatigue (false conflicts) | Precision eval; escalation-rate monitor | Tune prefilter thresholds; precision floor 0.70 |
| Cross-type ambiguity | Relation-table miss | Escalate; never guess |

### 4.8 Verified by
- Verifier checks the cited spans.
- Critic audits missed conflicts and obligations.
- HITL-2 approvers decide escalations.

### 4.9 Evals
- Conflict recall ≥ 0.85 and precision ≥ 0.70 on the seeded slice.
- **R4 escalation recall = 1.0** on the adversarial slice.
- Agreement with expert resolutions measured by κ (ADD §15, H2).

### 4.10 Observability
- **Span:** `Reconciler` with records by relation and escalations by rule.
- **Metrics:** escalation rate (a sudden drop is investigated), portfolio conflicts, frontier tokens per cluster.

### 4.11 Security boundary
- **Cannot** write facts as `ACTIVE`, message humans, or call external services.
- **Outputs** are records and options only.

---

## 5. Critic

### 5.1 Mission & accountability
- **Mission:** independently try to break the Engineering-ready candidate before any human sees it.
- **Accountable for:** finding omissions, unsupported inferences, contradictions, untestable criteria and missed obligations.
- **Not accountable for:** writing or editing requirements.

### 5.2 Runs when
- Once per case, at stage 5, after every blocking question and decision is resolved, plus one delta round.
- **Never on a Discovery draft.**
- Again after HITL-3 invalidation, on the changed scope only.

### 5.3 Components

| Component | Critic instantiation |
|---|---|
| C1 Identity | `agent:critic`; read-only Context Service with its own retrieval budget; no external tools |
| C2 Instructions | Hand-authored adversarial rubric (L6): "find the five most consequential problems, ranked by impact if shipped" |
| C3 Model binding | Frontier tier, **different model family from the Analyst** where available; thinking ≤ 10k (full pass), ≤ 4k (delta) |
| C4 Context access | **Isolated packet** (≤ 40k): draft RAO, pinned core, digest of cited spans, full source manifest, obligation manifest, S4/S6 results, Verifier verdicts, excluded/quarantined list. **No** Analyst reasoning, notes or prompts. |
| C5 Working state | Candidate challenges; independent retrieval results |
| C6 Tools | `context.query` with a **lexical-heavy retriever configuration** different from the Analyst's (≤ 8 queries); `context.expand_evidence` |
| C7 Control loop | Single pass: obligation check → contradiction search on high-risk items → coverage audit → support test → rank. Then one delta round on the Analyst's responses. |
| C8 Output contract | `Challenge[]` (§7) |
| C9 Guardrails | Every challenge cites counter-evidence IDs or a named omission; the Verifier checks them, so objections cannot be invented |
| C10 Budget | ≤ 40k input + ≤ 10k thinking (full); ≤ 15k + ≤ 4k (delta); ≤ 8 retrieval queries |
| C11 Telemetry | `Critic` span: challenges by type and severity, independent-retrieval hits, accepted vs rebutted |
| C12 Eval hooks | Seeded-defect slice, including seeded omissions of mandatory obligations and planted contradicting evidence |

### 5.4 Procedure
1. **Obligation check.** Every entry in the obligation manifest maps to a requirement or an authorized decision. If not → `MISSED_OBLIGATION`.
2. **Contradiction search.** For high-risk items (obligation-linked, security posture, scope), run independent retrieval for contradicting evidence → `CONTRADICTING_EVIDENCE`.
3. **Coverage audit.** Review uncovered or discarded source statements from S4 → `INCOMPLETE`.
4. **Support test.** Do the cited spans support each high-risk requirement? → `UNSUPPORTED_INFERENCE`.
5. **Quality review.** Look for untestable acceptance criteria, scope creep, ambiguity and external-origin risk.
6. **Rank and emit** at most the 5 most consequential challenges, plus any `MISSED_OBLIGATION` (never capped).

### 5.5 Hard rules
1. Every challenge cites counter-evidence or a named omission.
2. It cannot edit requirements.
3. Failover to the Analyst's own model family is not allowed. On outage, the Critic pauses.

### 5.6 Stop & escalation
- Two rounds at most.
- Unresolved challenges go to HITL-2 with both positions and their evidence.

### 5.7 Failure modes and recovery

| Failure | Detection | Recovery |
|---|---|---|
| Shared blind spot with the Analyst | Seeded-omission evals | Independent retrieval with a different configuration; obligation manifest |
| Over-challenging (alert fatigue) | Precision and accept-rate monitoring | Rubric tuning; severity threshold |
| Same-family correlation | Configuration check | Family separation enforced at the gateway |
| Hallucinated objection | Verifier rejects uncited counter-evidence | Challenge dropped and counted |

### 5.8 Verified by
- The Verifier checks counter-evidence.
- The Analyst responds with ACCEPT, REBUT or ESCALATE.
- Humans decide anything left unresolved.

### 5.9 Evals
- Seeded-defect recall, including omissions.
- False-alarm rate.
- Agreement with expert reviews.
- The value of independent retrieval is tested in ADD §15 H11.

### 5.10 Observability
- **Span:** `Critic`, with challenges by type, independent-retrieval hits, and accepted/rebutted counts.
- **Metrics:** frontier tokens per case.

### 5.11 Security boundary
- It reads untrusted content, so it holds no write or outbound channel.
- Its output is challenges only, never requirement text.

---

## 6. Researcher

### 6.1 Mission & accountability
- **Mission:** fill **public-knowledge** gaps the enterprise doesn't hold, such as regulation text, standards and third-party product behaviour, with citable external evidence.
- **Not accountable for:** intent, decisions or any internal knowledge.

### 6.2 Runs when
- Only at rung 3 of the evidence-vacuum ladder (ADD §7.6): an `insufficient_context` receipt classified `PUBLIC`.
- Disabled if no search backend is configured. The gap then becomes a question.

### 6.3 Components

| Component | Researcher instantiation |
|---|---|
| C1 Identity | `agent:researcher`; **quarantined**: no internal tools, no secrets, no messaging |
| C2 Instructions | DSPy ReAct-style module (L6); compiled on known-answer public questions |
| C3 Model binding | Mid tier |
| C4 Context access | A **structured** `ResearchRequest` only (question template, canonical entities, jurisdiction), built by the Orchestrator. No customer names; no raw case text. |
| C5 Working state | Search results and fetched pages within the loop |
| C6 Tools | Allow-listed `search` and `fetch` via the gateway (regulators, standards bodies, vendor documentation); outbound query DLP scan |
| C7 Control loop | Plan → search → read → refine; ≤ 8 tool calls; stop at ≥ 2 independent sources or budget |
| C8 Output contract | Pages → ingestion (`origin=external`); `Finding{RESEARCH}` citing the ingested evidence IDs; or "no reliable source found" + receipt |
| C9 Guardrails | Fetched pages are injection-scanned and quarantined like any evidence; tier capped at `T5-ext` (`T1-ext pending GRC` for official regulatory text) |
| C10 Budget | ≤ 60k tokens; ≤ 8 tool calls; wall-clock cap |
| C11 Telemetry | `Researcher` span: queries (redacted), domains, sources found, outcome |
| C12 Eval hooks | Vacuum slice with known-answer public questions |

### 6.4 Hard rules
1. Never researches intent or decisions.
2. Never sees customer names or raw case text.
3. External findings never become CONSTRAINTs until GRC confirms them.

### 6.5 Failure modes and recovery
- **Low-quality sources:** the domain allow-list, and ≥ 2 independent sources required.
- **Injected content in pages:** scan and quarantine, plus field taint.
- **Query leakage:** structured requests plus a DLP scan of outgoing queries.

### 6.6 Evals
- Knowledge-class routing accuracy ≥ 0.90.
- 0 intent questions sent to the web.
- Source quality, judged by human rating.

### 6.7 Security boundary
- **The only component that touches the open web,** and therefore the most isolated.
- **Its output** enters the system only as ingested, scanned, tier-capped evidence.

---

## 7. Shared typed contracts

Pydantic models. Every message also carries `case_id`, `snapshot_id`, `producer`, `version` and an idempotency key (`activity_id`, `logical_key`).

| Contract | Key fields |
|---|---|
| `EvidenceBlock` | `evidence_span_id`, `extraction_id`, `artifact_id`, `source_ref_id`, type, text (tokenized view), locator, author/speaker, origin, tier, taint, quarantined |
| `Claim` | id, text, `claim_type` (NEED, CONSTRAINT, SYSTEM_FACT, SOLUTION, DECISION, DEADLINE, PROPOSAL, EXCEPTION, …), author/speaker ID + role, utterance time, asserted validity, evidence IDs, extraction confidence, scope (for SYSTEM_FACT: repository or deployment) |
| `ObligationRecord` | id, type (LAW, CONTRACT, INTERNAL_POLICY, CUSTOMER_NEED, PRODUCT_DECISION, TECHNICAL_CONSTRAINT), strength (MANDATORY, CONDITIONAL, RECOMMENDED, INFORMATIONAL), scope, source (registry/contract ID), applicability, effective dates, evidence IDs |
| `Finding` | id, kind (PRECEDENT, IMPACT, CONSTRAINT, GAP, RESEARCH), text, evidence IDs, receipt IDs, severity |
| `SearchReceipt` | id, need, knowledge class, layers searched, queries, top scores, snapshot ID, result |
| `ClarifyingQuestion` | id, question, why it matters, owner role, blocking, default candidate (source tier), answer format |
| `ConflictRecord` | id, fingerprint, relation, claims (with tier, applicability, obligation), rules applied, options (effort, demand, obligation consequence), status, approvers |
| `RequirementItem` | label, REQ ID/version, kind, statement, status, origin kind (EXPLICIT/INFERRED), evidence IDs, derived-from claims, obligations, proposed priority + basis, confidence, taint, acceptance criteria, numbers (+ derivation formulas) |
| `DraftRequirementSet` | items, assumptions, out-of-scope, glossary, coverage map |
| `Verdict` | item ID, check (V1–V7), status, detail |
| `Challenge` | id, type, target IDs, argument, counter-evidence IDs or named omission, severity, suggested fix |
| `ChallengeResponse` | challenge ID, action (ACCEPT, REBUT, ESCALATE), revision or new evidence IDs |
| `HumanDecision` | id, ref, choice, signer identity + role, signature, write-set hash (HITL-4), timestamp |

---

## 8. Prompt programming details

### 8.1 Stable shared-prefix rendering (`PinnedPrefixAdapter`)
- **Requirement (ADD §7.3):** every call on a model tier starts with the byte-identical pinned core, so prefix caches are reused across links.
- **Implementation:**
  - A custom DSPy adapter (subclassing `JSONAdapter`) renders three blocks: (1) the pinned core as the first system block, followed by a provider cache breakpoint; (2) the link's instructions, field schemas and compiled demos; (3) the per-call inputs.
  - Optimizers can only change block 2, so compilation never disturbs the cached prefix.
- **Test:** a rendered-prompt snapshot test asserts the pinned core comes first, byte-identical, for every link and every compiled program version.
- **Replaceability:** any renderer that satisfies the requirement can replace this adapter.

### 8.2 Per-link optimization plan

| Link | Tier | Decoding | Optimizer | Metric (with textual feedback) | Examples |
|---|---|---|---|---|---|
| 2 Extract | Small | JSON schema | GEPA (instruction-only) | Claim F1; exact span grounding; schema validity = hard 0 | 150–300 docs |
| 2 Claim typing | Small | Enum (constrained) | BootstrapFewShotWithRandomSearch → MIPROv2 at 200+ | Macro-F1; per-class recall | ≥ 200 stratified |
| 3 Precedent | Mid | JSON schema | GEPA | Diff-item P/R + semantic-equivalence judge | 100–200 pairs |
| 5 Gaps & questions | Small/Mid | JSON, one enum per checklist item | GEPA with per-item feedback | F2 on seeded gaps; false-positive rate | 100–200 seeded |
| 6 Draft | Mid | JSON (`citations` min 1) | GEPA (instruction-only, no demos) | Hard gates: citations, numbers; soft: entailment, AC testability | 100+ |
| Reconciler | Frontier | Reason, then schema | Hand-authored; proposals reviewed | κ vs expert rulings | 50–100 |
| Critic | Frontier | Reason, then findings | Hand-authored; proposals reviewed | Seeded-defect recall; false-alarm rate | 50–100 |

### 8.3 CI gate for compiled programs
A compiled program ships only if all of these pass:
1. Sealed test split, scored with case-level bootstrap.
2. Hard gates: schema validity 100% and citation existence 100%.
3. Token budget check.
4. PII and verbatim-leak scan of instructions and demos.
5. Rendered-snapshot diff, including the prefix-order assertion.
6. Manifest recorded: DSPy and adapter versions, model snapshot, optimizer config and seed, split hashes, scores with CIs.
7. CODEOWNERS approval.

### 8.4 Demo pool and privacy
- Demos come only from a redacted or synthetic demo pool, with ACL-inherited provenance.
- Never from the sealed test split.
- The optimizer's reflection model runs under zero-retention terms or in-VPC.

---

## 9. Budgets and limits

| Agent / link | Input tokens | Thinking | Calls / loop | Wall clock (p95) |
|---|---|---|---|---|
| Analyst links 1–2 | ≤ 25k per artifact (link 2) | Off | 1 per artifact | 60 s |
| Analyst links 3–7 | ≤ 100k per invocation | Step CoT only | Link 7 ≤ 2 rounds | 2 min per link |
| Reconciler | ≤ 20k per cluster | ≤ 6k per cluster | ≤ 6 clusters per pass | 3 min |
| Critic | ≤ 40k (full), ≤ 15k (delta) | ≤ 10k / ≤ 4k | ≤ 8 retrieval queries; 2 rounds | 4 min |
| Researcher | ≤ 60k | — | ≤ 8 tool calls | 3 min |

On exhausting a budget, an agent returns `DEGRADED` with what it has. The case becomes an explicitly incomplete Discovery draft. Nothing is truncated silently.

---

## 10. Agent-level evals and telemetry

| Agent | Offline eval slices | Online signals | Alert (ticket) |
|---|---|---|---|
| Analyst | Extraction F1, gap recall, faithfulness, AC testability, pass^k | Assumption rate, validation-retry rate, coverage | Assumption rate > 0.15; coverage trend down |
| Reconciler | Seeded conflicts, escalation correctness, obligation slice | Escalation rate, portfolio conflicts | Escalation rate ±30% vs the 14-day baseline |
| Critic | Seeded defects and omissions, false-alarm rate | Challenges by type, accept/rebut ratio, independent-retrieval hits | Accept rate < 20% (noise) or MISSED_OBLIGATION spikes |
| Researcher | Known-answer public questions, routing accuracy | Sources per request, no-source rate, DLP hits | Any intent question routed to the web |

All agents emit `invoke_agent` spans under the OpenTelemetry GenAI conventions pinned in the ADD (§12.2), with content capture off and payloads by reference.

---

*End of document.*
