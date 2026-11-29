# AI as Digital Labour: Perspective and Design Rationale

*Enterprise Requirement Analysis Agent: Context Brain & Synthetic Capabilities*
*Companion note to the [architecture design document](context-brain-architecture.md) and the [agent design specifications](agent-design-specifications.md)*

## 1. What I mean by "digital labour"

A tool is judged by its features. A worker is judged by its outcomes and by whether it can be trusted with them. I treat this agent as a worker. It has a **job description**:
- **Role:** Requirements Analyst for one business unit.
- **Inputs:** a "Requirement Case", meaning raw artifacts plus pointers to code and tickets.
- **Work product:** an evidence-linked Requirement Analysis Output.
- **Authority limits:** it may read, analyse, draft and ask; it may not approve, commit scope or publish.
- **Supervisor:** a named Requirement Owner, with sign-off from engineering, QA and GRC for their sections.
- **Performance review:** evals measuring recall, faithfulness, conflict detection and consistency across repeated runs.

This framing changes what "good" means. A fluent assistant that is right most of the time is not labour, because someone still has to redo its work to trust it. Digital labour is defined by **accountability**: every statement can be traced to its source, every decision to the human who approved it, and every failure is visible rather than silent. The economic value is the analyst-days and reviewer-minutes it removes, not the tokens it consumes.

## 2. The job is a context problem, not a writing problem

Modern models write good requirements prose. What makes requirement analysis hard is that the truth is fragmented and contested. The failures are context failures: evidence that is missing, stale, conflicting, unattributed or poisoned. So the core of the design is not a cleverer prompt. It is a **Context Brain**: the governed system that decides what the model sees, when, with what authority, and how that knowledge may change.

**The use case and the dataset are part of the design.** I chose DLP enforcement on employee GenAI usage at a security SaaS vendor because it has every property that defeats a summarizer:
- the customer's need is stated only in a call;
- the scope is in a draft PRD;
- a technical constraint appears in Slack;
- an internal policy turns out not to apply;
- the real obligation sits in a customer contract.

A wrong requirement here is a security defect, so errors are measurable. The dataset is built as a test, not as sample data. Each artifact plants a known challenge: conflicts, gaps, a constraint visible only in code, a speaker-attribution trap, an injection attempt, a persuasive external suggestion. An answer key scores the output instead of leaving it to impression.

## 3. Why the Context Brain is built this way

- **Layers that mirror how an analyst knows things:** current work (L0), this case's material (L1), past cases (L2), organisational knowledge (L3), what the system actually is through code and trace graphs (L4), live state in Jira and GitHub (L5), and how we work here (L6).
- **Authority beats recency, and authority is never self-declared.** A Slack message saying "let's just log" must not quietly override a compliance control because it arrived later. Authority depends on the *type* of claim: the customer is authoritative about their need, not about the solution. Code is authoritative about today, not about tomorrow. Top-tier authority comes only from a GRC-owned policy registry, never from what a document claims about itself. Source authority, legal or contractual obligation, and delivery priority are separate: a "MUST" in a PRD creates neither an obligation nor a priority.
- **The brain knows what it does not know.** When memory has nothing, the agent searches again, checks live systems, researches public sources and asks the right person. Only then does it label an assumption. Every "not found" leaves a search receipt showing how far the search went. Thin evidence produces a *Discovery draft*, not a confident specification.
- **Humans approve memory.** Only approved work is written back. Unreviewed AI drafts never become tomorrow's "evidence", which is the most direct defence against self-reinforcing drift.

## 4. Synthetic capabilities: the value no single source contains

I define a **synthetic capability** as an analysis that no single document or model call can produce. It emerges only by combining context layers under a defined procedure. Examples:
- cross-source **conflict detection and resolution**;
- **precedent recall**;
- **gap and ambiguity detection**;
- **clarifying questions**, each with an owner and a default;
- **code-impact and reality-constraint discovery**;
- **acceptance-criteria synthesis**;
- **source- and obligation-coverage accounting**.

Each is a named, separately evaluated function.

These capabilities are deliberately **deterministic-first**. Recent research finds that even the best LLMs identify only about half of the issues that experts find in requirements, and almost never catch problems of necessity or correctness. It also finds that AI assistance can *lower* reviewers' accuracy. So rule-based checks (INCOSE, EARS, ISO 29148), solver-backed conflict checks and mechanical citation checks run first. LLM judgment is advisory, and humans decide what only humans can.

## 5. How the worker reasons, validates and acts

- **Reasons like a senior analyst, with few agents.** I mapped the human workflow first, then automated it. There are four reasoning agents:
  - one **Analyst** as the single author, because sequential reasoning degrades when split;
  - a **Reconciler**, so the author never adjudicates conflicts that shape its own draft;
  - an isolated **Critic**, whose independence is the point;
  - a quarantined **Researcher**.

  Everything else (orchestration, authority, verification, publishing) is deterministic, testable code.
- **Validates before any human sees the output:** no citation without an exact source span, no number without a source, no requirement from a speculative remark, and external or low-authority content badged.
- **Acts within its authority.** It drafts, asks and proposes. Scope, priority, compliance exceptions and publication need signed human decisions from the right roles, never from the requester alone. The approval UI shows evidence before AI verdicts on high-risk items to counter automation bias.

## 6. Operating dependably in a real enterprise

- **Observable and reproducible.** Every step is traced with content capture off. Every case pins its model, prompt and index versions so it can be replayed. Quality, latency and cost each have SLOs.
- **Measured, not assumed:** a two-annotator golden set, case-level confidence intervals, consistency across repeated runs, and falsifiable hypotheses tested before rollout.
- **Affordable and portable.** The target is ≤ $1.00 of model spend per case. Open-weight models run the high-volume tiers and a frontier model only the hardest judgments. The stack is FOSS-first under a licence policy enforced in CI.
- **Secure by structure and by content controls.** Components that read untrusted content have no write or outbound tools, which structurally reduces direct exfiltration. Untrusted content can still influence generated text, so injected content is quarantined, tracked through to the output, and checked before release. Live tools sit behind a gateway that pins tool definitions.
- **Autonomy earned by evidence:** proof of concept → hardening → shadow pilot beside human analysts → assisted GA → narrow auto-publishing of low-risk change requests, each step gated by measured acceptance.

## 7. The one-line view

The goal is not an AI that writes requirements. It is a **digital analyst whose every claim is traceable, whose every decision is accountable to a human, and whose limits are explicit**. That is what makes it labour an enterprise can delegate to, rather than output it has to double-check.
