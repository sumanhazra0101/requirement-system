# AI as Digital Labour

## A worker, not a writing tool

By digital labour I don't mean an AI that produces text quickly. I mean a worker you can hand a job and rely on without
redoing it. "Usually right" fails that test: if someone must re-check every line, nothing has been delegated.

So I gave this agent a job description, as you would a new analyst:

- **Its job:** turn what a customer said, wrote and sent into a Business Requirements Document and an Engineering
  Requirements Document a team can build from.
- **What it works from:** call recordings, draft product documents, policy PDFs, chat exports, emails and
  spreadsheets, plus earlier cases, the ticket system, public documentation and company policy.
- **Its limits:** it can read, check, draft and ask. Approving, changing scope and publishing belong to a named
  person.

Its value is the analyst's days it saves, but only if every statement is traced, every decision belongs to a person,
and every failure is visible.

## A context problem, not a writing problem

Models already write fluent requirements. The hard part is that the truth is scattered and contradicts itself: a call
says one thing and the product document another, a chat message claims a ticket is done when it isn't, and last
quarter's decision quietly limits what can be promised now. A requirement built on the wrong facts is a defect however
well it reads. So the heart of this system is a **Context Brain**: the part that decides what the AI sees, with what
evidence, and what it may remember.

## Why the Context Brain is built this way

**Ordinary code does the routine work; the AI does the reading.** Loading the case, summarising it, cutting it into
manageable pieces and handing each open question to the right agent are plain rules. The AI is used only to pick out
the statements that matter and group them into topics. Code then checks every answer: quotes must match the source
word for word, and every conclusion must point to where it came from.

**Memory works like an analyst's.**

- **Working memory** is the notepad for the task in hand. It is thrown away when the task ends.
- **Case memory** is the case file: everything the customer sent, what was found in it, and what is still open.
- **Past data** is the company's track record of what earlier cases settled: approved requirements, decisions and their
  exceptions (who decided, and until when), answered questions and agreed terms. In a real deployment it would also
  hold past deals, quotes, pricing exceptions and commitments already made to the customer, so nothing is promised
  twice or contradicted.
- **Procedural memory** is the team's handbook: how cases are read, what to check, the glossary, and which agent handles
  which kind of question with which tools. Only people change it.

**Only approved work becomes memory.** A draft never enters past data, which keeps the AI from coming to believe its
own earlier guesses.

## Synthetic capabilities

A synthetic capability is an insight no single document can give; it appears only when sources are put side by side.
Four small agents do this, each with a fixed plan and fixed limits: one finds earlier decisions, one checks a ticket's
live state, one researches outside products with citations, and one checks each requirement against company policy. The final step then writes each requirement with its **why**: a numbered chain
of evidence.

In the included sample run, a follow-up call with a bank customer, the agent caught three things no single file says:

- the customer believed a protection was already switched on for everyone, but the ticket shows it still in progress;
- a team's "logging only until March" was an exception agreed in an earlier, separate case;
- a request to only warn the HR team, rather than block, conflicts with the security policy.

The document flags each for a person to decide rather than quietly picking a side.

## Operating dependably in a real enterprise

**Evidence, not hidden reasoning.** The AI writes numbered notes citing their sources, never its private thoughts.

**A person stays in charge.** A reviewer approves or sends work back, and the kind of feedback decides whether it is
reworded, rechecked by the agents, or re-read from the case. An approval publishes a new version, tells the team on
Slack and updates past data.

**Failures are loud and recoverable.** Every step has a time limit, retries and a recorded reason if it fails; every
case has a spending limit; after a crash the work resumes where it stopped.

**Security is built in.** Personal details are replaced with placeholders before the AI sees them. Hidden text, or text
that tries to instruct the AI, is set aside, and spreadsheets with macros are refused. Each agent may use only the tools
its task needs, can only read company systems, and sees only its own customer's tickets.

**Everything can be inspected.** Every step, and every question put to the AI, is recorded. Regular tests check the
agents, the search and whole cases against known right answers. The AI provider can be switched freely.

## Assumptions

- **A few test examples per agent are enough for a prototype:** they catch breakage, not quality at scale.
- **Simple keyword search is enough** for the demo's small knowledge base.
- **The demo setup can lose stored files on a restart**, so each case's documents are also saved as plain files.
- **If a search runs out of time or budget, nothing was found**, and the claim it was checking stays unconfirmed.
- **A person reviews every case**, until far more test cases and a trial beside analysts justify less.

The goal is not an AI that writes requirements faster. It is a digital analyst whose claims are traceable, whose limits
are enforced by code, and whose decisions still belong to a person: work a team can actually delegate.
