# Design and Architecture

*Enterprise Requirement Analysis Agent: what problem it solves, how it is built, and how each step works.*

---

## 1. The problem

### 1.1 How requirements arrive today

When a company sells a product to a large customer, the customer's needs almost never arrive as one clean document.
They arrive in pieces, over weeks, from different people:

- a sales call where the customer's security head explains what worries them;
- a draft product document that was already out of date when it was shared;
- a policy PDF from the customer's compliance team;
- weeks of team chat about the deal;
- a few emails that change things again;
- a screenshot of a mock-up and a pricing spreadsheet.

Someone, usually a business analyst, has to read all of it and turn it into requirements an engineering team can build
from. That takes days, and it goes wrong in predictable ways.

### 1.2 What goes wrong

| Problem | What it looks like | What it costs |
| --- | --- | --- |
| **The sources disagree** | The call says "we must block", the product document says "just log it" | The team builds the wrong thing |
| **Claims are not checked** | A chat message says a feature is already live; the ticket says it is still in progress | A promise the product can't keep |
| **History is forgotten** | Last quarter, the same customer was given an exception "until March". Nobody remembers | A new requirement contradicts an old decision |
| **Policy is missed** | The customer asks for "warn only" for one team; company security policy says that data must be blocked | A requirement that should never have been accepted |
| **Nobody can say why** | Months later, no one knows which conversation a requirement came from, or who agreed to it | Disputes, rework and audit findings |
| **Sensitive data leaks** | Names, emails and card numbers are pasted into tools and documents | Privacy and compliance risk |

### 1.3 Why a general AI chat tool is not enough

Today's AI tools write fluent summaries quickly. Used on their own, they bring new problems:

- they skip details and mix up which source said what;
- they state guesses as facts, with nothing to check them against;
- they can be steered by text hidden inside a document ("ignore the policy above…");
- they remember nothing the company decided before;
- they cannot look at the company's own systems, such as the ticket tracker;
- their output can't be traced back to the evidence, so a reviewer must re-read everything.

A fast answer that someone has to re-check line by line saves no time at all.

---

## 2. What this system does

The agent does the analyst's groundwork, and leaves the decisions to people. It takes everything the customer sent and
produces:

- a **Business Requirements Document (BRD)**: background, scope, constraints, dependencies, requirements and open
  questions, for the business side;
- an **Engineering Requirements Document (ERD)**: the same requirements with acceptance tests and technical fields, for
  the team that will build it;
- a **review pack**: everything a reviewer needs to decide, including every flag the agent raised.

Every requirement carries its **why**: a numbered chain of evidence, each step pointing to the exact sentence, ticket,
earlier decision or policy it comes from.

### 2.1 Goals

1. **Nothing is lost.** Every file is read in full, and the system proves it with coverage counts.
2. **Everything is traceable.** Every statement points to its source, and quotes are checked word for word by code.
3. **Claims are checked.** Live tickets, earlier decisions, outside products and company policy are looked up, not
   assumed.
4. **Conflicts are surfaced, not hidden.** When sources disagree, the documents flag it for a person to decide.
5. **People decide.** The agent drafts, checks and asks. It never approves its own work.
6. **It is safe.** Personal data is masked, injected instructions are set aside, and the agent can never change a
   company system.
7. **It is dependable.** Every step has a time limit and a spending limit, every failure has a reason, and a stopped case
   can be resumed.

### 2.2 Non-goals

- It does not negotiate with the customer or talk to them.
- It does not estimate effort or price the work.
- It does not replace the requirement owner's judgement; it prepares it.

---

## 3. Design principles

These few rules shaped every part of the design.

| Principle | What it means in practice |
| --- | --- |
| **Code does the structure, the AI does the reading** | Loading, splitting, routing, checking and building documents are plain code. The AI is used only where reading and judgement are needed |
| **Check every AI answer** | Every answer is validated against a schema; quotes must exist word for word; IDs must be real. A bad answer is repaired once, then fails loudly |
| **No layer calls another** | One rule-based coordinator (the orchestrator) starts every piece of work and records every result. There is one place to look when something is stuck |
| **Fixed plans, not free-roaming agents** | Each agent follows a fixed list of steps. The AI never chooses the next step or the tool |
| **Only approved work becomes memory** | Drafts and agent findings never enter the company's history until a person approves them |
| **Data is never instructions** | Documents, tickets and web pages are treated as data. Text that tries to instruct the AI is quarantined |
| **Read-only access** | Agents can read tickets and the knowledge base, but never change them |
| **A failure is never a success** | Every failure is recorded with a reason code and a checkpoint, and shown to the reviewer |
| **The AI provider is a setting** | Any supported model provider can be used without code changes |

---

## 4. The big picture

The system has four layers, one coordinator, a set of stores and a few shared services.

```mermaid
flowchart LR
    SRC["Customer material<br/>calls · documents · chat · email · images"]
    subgraph ING["1 · Ingestion"]
        GW["Gateway"] --> AD["Format readers"] --> TB["Buffer"] --> GS["Safety check"] --> ST["Package store"]
    end
    ORC{{"Orchestrator<br/>rule-based coordinator"}}
    subgraph CTX["2 · Context Brain"]
        CB["Load → Warm up → Prepare →<br/>Extract (AI) → Organise (AI) → Build tasks"]
    end
    subgraph AG["3 · Specialist agents"]
        PA["Precedent"] ~~~ LV["Live system checker"] ~~~ ER["Researcher"]
    end
    subgraph CON["4 · Consolidation"]
        CO["Draft → Check → Critics → Policy → Safety →<br/>BRD and ERD"]
    end
    HUM(["Human review<br/>web app · Slack"])
    subgraph STORES["Stores"]
        direction TB
        M1[("Case memory")] ~~~ M2[("Past data")] ~~~ M6[("Handbook")]
        PR[("Policy registry")] ~~~ DR[("Document repository")] ~~~ AR[("Case archive")]
    end
    subgraph SVC["Shared services"]
        direction TB
        MG["Model gateway"] ~~~ TG["Tool gateway"] ~~~ IDS["Identity and access"] ~~~ OBS["Traces and metrics"]
    end
    SRC --> GW
    ST -->|"package ready"| ORC
    ORC <-->|"run · revise · update"| CTX
    ORC <-->|"tasks · results"| AG
    ORC <-->|"draft · held · done"| CON
    ORC <-->|"review · decision"| HUM
    ORC -->|"publish"| DR
    ORC -->|"archive"| AR
    classDef orch fill:#ffe8cc,stroke:#d9480f,color:#1c1c1c,font-weight:bold
    classDef store fill:#dbe4ff,stroke:#364fc7,color:#1c1c1c
    class ORC orch
    class M1,M2,M6,PR,DR,AR store
```

| Part | What it does in one sentence |
| --- | --- |
| **Ingestion** | Receives the customer's files, reads each one in full, masks personal data, sets aside unsafe content and stores a clean evidence package |
| **Orchestrator** | Moves each case from step to step by rule, keeps the record of where it is, enforces limits and decides what happens next |
| **Context Brain** | Reads the evidence, pulls out what matters, groups it into topics and works out what still needs checking |
| **Specialist agents** | Each answers one kind of question: an earlier decision, a live ticket, an outside product or term |
| **Consolidation** | Writes the requirements with their reasons, checks them, runs critics and the policy check, and builds the documents |
| **Human review** | A person reads the draft and approves it, sends it back with feedback, or closes the case |
| **Publisher** | Publishes every version of the documents and tells the team on Slack |
| **Stores** | Case memory, past data, the team handbook, the policy registry, the document repository and the case archive |
| **Shared services** | One gateway for every AI call, one for every tool call, identity and access, and tracing |

---

## 5. One case from start to finish

This is the whole journey of one case. Each arrow is a message; every message goes through the orchestrator.

```mermaid
sequenceDiagram
    autonumber
    participant ING as Ingestion
    participant ORC as Orchestrator
    participant CTX as Context Brain
    participant AG as Specialist agents
    participant CON as Consolidation
    participant OWN as Data owner
    participant PUB as Publisher
    participant HUM as Reviewer
    participant ARC as Case archive
    ING->>ORC: package ready
    ORC->>CTX: read the case
    CTX->>ORC: topics, tasks and open questions
    loop each review round, at most 3
        par tasks that wait for nothing
            ORC->>AG: check a ticket
            ORC->>AG: find an earlier decision
            ORC->>AG: research a term
        end
        AG->>ORC: results
        ORC->>AG: tasks that were waiting for those results
        ORC->>CON: write the documents (every task closed)
        opt serious safety finding
            CON->>ORC: held
            ORC->>OWN: please decide
            OWN->>ORC: fix or allow
            ORC->>CON: resume
        end
        CON->>ORC: BRD, ERD and review pack
        ORC->>PUB: publish draft
        PUB->>ORC: draft version link
        ORC->>HUM: please review
        HUM->>ORC: approve, send back or close
        alt sent back with feedback
            ORC->>HUM: revision plan: what will be redone
            ORC->>AG: recheck the findings named
            opt something is missing or wrong
                ORC->>CTX: re-read only the topics concerned
                CTX->>ORC: new tasks in scope
            end
        end
    end
    alt approved
        ORC->>CTX: remember the approved results
        CTX->>ORC: case memory and past data updated
        ORC->>PUB: publish approved version, tell Slack
        PUB->>ORC: current version
    else closed without approval
        ORC->>CON: finalise as it stands
        CON->>ORC: final documents, open items marked
        ORC->>PUB: publish closed version
        PUB->>ORC: published
    end
    ORC->>ARC: archive the case
    ARC->>ORC: archived
```

### 5.1 The messages

Every message has the same envelope: what kind of message it is, a unique ID, the case and package it belongs to, which
component sent it and when, and a **trace ID** that stays the same for the whole case, so one case shows as one trace.

| # | From → to | Message | Meaning |
| --- | --- | --- | --- |
| 1 | Ingestion → orchestrator | `package.ingested` | A package is stored and ready |
| 2 | Orchestrator → Context Brain | `context.run` | Read the case and work out what it needs |
| 3 | Context Brain → orchestrator | `context.completed` | Here are the topics, the tasks for the agents and the open questions |
| 4 | Orchestrator → agent | `agent.run` | Answer this one task |
| 5 | Agent → orchestrator | `agent.completed` | Here is the result, with what it used |
| 6 | Orchestrator → consolidation | `consolidation.run` | Every task is closed; write the documents |
| 7 | Consolidation → orchestrator | `consolidation.held` | A serious safety finding needs a person first |
| 8 | Orchestrator → data owner | `guardrail.review.request` | Please decide on this finding |
| 9 | Data owner → orchestrator | `guardrail.review.decided` | Fix it, or allow it with a reason |
| 10 | Orchestrator → consolidation | `consolidation.resume` | Carry on with that decision |
| 11 | Consolidation → orchestrator | `consolidation.completed` | Here are the BRD, ERD and review pack |
| 12 | Orchestrator → publisher | `publish.request` | Publish this version (draft, approved or closed) |
| 13 | Publisher → orchestrator | `publish.completed` | Published; here is the version link |
| 14 | Orchestrator → reviewer | `review.request` | Please review this draft |
| 15 | Reviewer → orchestrator | `review.decided` | Approved, sent back with feedback, or closed |
| 16 | Orchestrator → reviewer | `revision.plan` | This is what will be redone, before it runs |
| 17 | Orchestrator → Context Brain | `context.revise` | Re-read only these topics, with this feedback |
| 18 | Orchestrator → Context Brain | `context.update` | The case is approved; remember the results |
| 19 | Context Brain → orchestrator | `context.updated` | Case memory and past data are updated |
| 20 | Orchestrator → consolidation | `consolidation.finalize` | The case is closed; produce the final documents as they stand |
| 21 | Orchestrator → archive | `archive.write` | Write the final record of the case |
| 22 | Archive → orchestrator | `archive.written` | The case is done |

**Events** (said by a layer: "this happened") go to the orchestrator. **Commands** (said by the orchestrator: "do this")
come from it. No layer ever sends a command to another layer.

---

## 6. Step 1: Ingestion, receiving the material safely

Ingestion turns a pile of raw files into a stored, readable, safety-checked **evidence package**. Every file takes the
same path; only the reader for its format differs.

```mermaid
flowchart LR
    S["Submission<br/>upload · folder · email · CRM · drive"] --> G["Gateway<br/>identity · consent · real file type ·<br/>size · malware scan · model policy"]
    subgraph AD["Format readers"]
        direction TB
        A1["Text"] ~~~ A4["Email"] ~~~ A7["Video"]
        A2["PDF"] ~~~ A5["Chat export"] ~~~ A8["Image"]
        A3["Office"] ~~~ A6["Audio"] ~~~ A9["Zip"]
    end
    G --> AD
    AD -->|"parts + coverage counts"| X["Buffer<br/>AI-ready parts<br/>coverage check"]
    X --> GR["Safety check<br/>injection · jailbreak · malicious payload ·<br/>personal data · image check"]
    GR --> U["Store package<br/>originals · parts · manifest"]
    U --> E["Tell the orchestrator"]
    G -->|"refused"| R["Rejection report"]
    AD -->|"unsafe or unreadable"| R
    GR -->|"invalid content"| R
    GR -->|"suspicious part"| Q["Quarantine<br/>agents see only a stub"]
    GR -->|"personal details"| V[("Token vault<br/>encrypted")]
```

### 6.1 The steps

| Step | What happens | Why |
| --- | --- | --- |
| **Submission** | A person uploads files with the case's details: customer account, product area, who took part, consent to record and to use an outside AI model, and how sensitive the material is | The system knows what it is allowed to do before it opens anything |
| **Gateway** | Checks who sent it and their consent, detects each file's real type from its bytes (not its name), checks its size, scans for malware, picks the right reader, and decides which AI models may see it | Every file gets the same checks whichever reader it goes to |
| **Format readers** | One reader per format. Text and Markdown are split into lines; PDFs into pages, with text recognition for scans; chat exports into messages; audio is transcribed locally with speakers labelled; images are kept with their recognised text; Office files are read cell by cell or paragraph by paragraph; Zip files are unpacked and each file goes through again | Each format has its own risks and structure, and only its reader understands them |
| **Format checks** | Each reader checks what only it can see: macros in spreadsheets, scripts in PDFs, Zip bombs, oversized images | A file with macros is refused with a clear message: "save it without macros and upload it again" |
| **Buffer** | Every reader's output becomes **parts**: the smallest citable pieces (a line, a page section, a chat message, a stretch of transcript), each with an ID and a precise location. The buffer counts coverage: every line, page, message and second of audio must be accounted for | Nothing is silently skipped. An incomplete file is marked incomplete, not passed off as whole |
| **Safety check** | Every part is checked before any AI sees it: text that tries to instruct the AI, jailbreak attempts, malicious payloads, and personal data. Images get their own check | The first line of defence |
| **Personal data** | Names, email addresses and phone numbers are replaced with placeholders such as `<EMAIL:e_19bd04>`. The real values go to an encrypted vault and never into the package | The AI and the documents never see personal details |
| **Quarantine** | A suspicious part is set aside. Later steps see only a stub saying a part was removed and why | An instruction hidden in a chat message can't steer the agent |
| **Store** | The originals, the parts and a manifest are written to the package store. The manifest is written last, with the package's status (complete or partial) | A half-written package is never mistaken for a finished one |
| **Event** | The orchestrator is told the package is ready | The orchestrator starts the case |

### 6.2 What a part looks like to the AI

Each part is shown to the AI wrapped in a tag that says what it is and where it came from, for example:

```
<part id="part_3f1a_e1_0014" kind="text_line" source="prd_v0.3.md" at="§3.2 line 14">
Block uploads of source code to GenAI tools.
</part>
```

The part ID is what every later quote must point to. That is how a requirement in the final document can be traced
back to this exact line.

---

## 7. Step 2: The orchestrator, coordinating the case

The orchestrator is the only component that talks to every other one. It is deliberately simple: it never reads the
content of a case (quotes, findings, verdicts). It reads only IDs, statuses and which task waits for which, and acts on
them by rule.

### 7.1 What it keeps

- **A run record** for each pass through the case: which tasks were sent, which are running, waiting, done or failed.
- **A case record** for the case as a whole: its state, its review rounds, the documents of each round, the reviews and
  the revision plans.

### 7.2 The life of a case

```mermaid
stateDiagram-v2
    [*] --> collecting: package ready
    collecting --> consolidating: every task closed
    consolidating --> held: serious safety finding
    held --> consolidating: owner decides
    consolidating --> publishing_draft: documents built
    publishing_draft --> awaiting_review: draft published
    awaiting_review --> revising: sent back with feedback
    revising --> collecting: revision plan runs
    awaiting_review --> updating_context: approved
    updating_context --> publishing_final: memory updated
    awaiting_review --> closing: closed by reviewer
    closing --> publishing_final: final documents built
    publishing_final --> archiving: final version published
    archiving --> done: approved case
    archiving --> closed: closed case
    collecting --> failed: a step failed
    consolidating --> failed: a step failed
    failed --> collecting: resumed by an admin
    done --> [*]
    closed --> [*]
```

While a case is collecting, each run has its own smaller life: the Context Brain runs, then the agents run, then all
tasks are closed.

### 7.3 Rules it follows

| Rule | Why |
| --- | --- |
| A task is sent only when every task it depends on is done | Some checks need an earlier answer first, such as researching a term before checking the ticket that uses it |
| Tasks that wait for nothing are sent at once, in parallel | A case finishes faster |
| Consolidation starts only when every task of every run is closed: answered, not found, needs a person, or failed with a reason | The documents are written from a complete picture |
| Only one run may organise a case's topics at a time | Two runs can't overwrite each other's topics |
| Review feedback is routed by its type, by rule | The reviewer sees exactly what will be redone before it happens |

### 7.4 Limits

Limits stop a case from looping or spending without end. They are set in one configuration file.

| Level | Limit |
| --- | --- |
| Case | At most 3 review rounds, 5 runs in parallel, 400 AI calls and 600 tool calls |
| Round | At most 30 tasks |
| Task | 3 attempts; a deadline per agent (5 minutes for most, 15 for research) |
| Agent | A few loops and AI calls each, set per agent |
| Tool call | 20-second timeout, 2 retries, at most 5 calls a second to any one system |
| Context run | 15 minutes |
| Consolidation | 30 minutes |

### 7.5 Failures and resuming

A failure is never counted as success. Every failed task or step gets a **failure record** with:

- a reason code (`deadline_missed`, `tool_unavailable`, `tool_error`, `invalid_reply`, `guardrail_blocked`,
  `dependency_failed`, `limit_reached` or `internal_error`);
- a plain description of what went wrong, including the AI provider's own error message;
- the **checkpoint**: the last step that finished and the next one to run.

What happens next:

1. The orchestrator retries from the checkpoint, up to the attempt limit.
2. If a task still fails, it stays failed, and tasks that depended on it are marked failed too, with the reason.
3. Consolidation still runs. Every requirement that relied on a failed task is marked **unverified**, with the reason.
4. The reviewer sees the failed tasks, and can approve with the gaps or send it back so they run again.

If the Context Brain or consolidation fails, nothing useful can be produced, so the case stops in **failed** at that
step. An admin can **resume** it from the web app; it restarts from the last checkpoint, not from the beginning.

---

## 8. Step 3: The Context Brain, reading and organising

This is the heart of the system. It decides **what the AI sees, with what evidence, and what may be remembered**. Of its
six steps, four are plain code; only two use the AI.

```mermaid
flowchart LR
    IN["Orchestrator<br/>read the case"]
    subgraph CL["Context Brain"]
        C1["1 · Load the case<br/>code"]
        C2["2 · Warm up<br/>code"]
        C3["3 · Prepare<br/>code"]
        C4["4 · Extract items<br/>AI, once per window"]
        C5["5 · Organise topics<br/>AI, once per case"]
        C6["6 · Build tasks<br/>code"]
    end
    WM[("Working memory<br/>windows · items")]
    CM[("Case memory<br/>parts · brief · topics · tasks")]
    HB[("Handbook<br/>playbook · needs · agents · glossary")]
    PD[("Past data<br/>read only")]
    PR[("Policy registry")]
    OUT["Orchestrator<br/>tasks · open questions"]
    IN --> C1 --> C2 --> C3 --> C4 --> C5 --> C6 --> OUT
    C1 -.-> CM
    C2 -.-> CM
    C5 -.-> CM
    C6 -.-> CM
    C3 -.-> WM
    C4 -.-> WM
    HB -.-> C2
    HB -.-> C4
    HB -.-> C6
    PD -.->|"exact matches"| C2
    PR -.-> C6
    classDef code fill:#e6fcf5,stroke:#0ca678,color:#1c1c1c
    classDef llm fill:#e5dbff,stroke:#6741d9,color:#1c1c1c,font-weight:bold
    classDef mem fill:#dbe4ff,stroke:#364fc7,color:#1c1c1c
    class C1,C2,C3,C6 code
    class C4,C5 llm
    class WM,CM,HB,PD,PR mem
```

### 8.1 The six steps

| Step | Who does it | What happens |
| --- | --- | --- |
| **1. Load the case** | Code | Reads the package and writes the case and all its parts into case memory. A case seen before is extended, not replaced |
| **2. Warm up** | Code | Builds a short **case brief**: who the customer is, the product area, the people involved, known terms from the glossary and from earlier approved cases, and topics carried over from earlier cases with this customer. It looks up past data only by exact keys (the customer's account, the product area), never by guesswork |
| **3. Prepare** | Code | Cuts the parts into **windows** the AI can read in one go, keeping related parts together. It drops exact duplicates and filler ("thanks", "can you hear me?") and flags **signals** by rule: a ticket key such as `DLP-482`, a reference to an earlier decision, an unfamiliar term |
| **4. Extract items** | AI, once per window | Reads one window and pulls out the **items** that matter: what the customer needs, limits they have set, decisions already taken, claims about the current state of things, questions still open. Each item quotes its part word for word and says what kind of check it needs, if any |
| **5. Organise topics** | AI, once per case | Groups all the items into **topics**, such as "paste blocking" or "reporting". Each topic lists its member items with their quotes and the **needs** that are still open |
| **6. Build tasks** | Code | Turns each open need into a **task** for the right agent, using the handbook's directory, and attaches the company policies that apply. Questions only a person can answer become **open questions** for the reviewer |

### 8.2 The needs

A need is a question the case can't answer by itself. The catalogue is short and fixed:

| Need | Meaning | Who answers it |
| --- | --- | --- |
| `system_state` | Names something in a live system whose current state decides whether a statement is right ("source-code blocking is live") | Live system checker |
| `prior_decision` | Refers to something decided before that must be found and checked ("our exception until March") | Precedent agent |
| `unknown_term` | Uses a term not in the glossary or earlier approved cases | Researcher |
| `external_fact` | Makes a claim about a standard, regulation, vendor or product outside the company | Researcher |
| `confirmation` | Only a person can decide it: scope, priority, a security choice | The reviewer, as an open question |

### 8.3 How the AI's answers are checked

Every answer from steps 4 and 5 is checked by code before anything uses it:

- it must match its schema;
- every quote must appear **word for word** in the part it names;
- every part ID and item ID must exist;
- every item must be placed in a topic, and every topic must cite its members.

A failing answer is sent back to the AI once, with the exact errors. If it fails again, the bad pieces are dropped and
recorded, or the step fails with a reason. Nothing unchecked moves forward.

### 8.4 The four kinds of memory

The Context Brain keeps memory the way an analyst does, organised by how long each piece should live.

| Memory | Like… | What it holds | How long it lives |
| --- | --- | --- | --- |
| **Working memory** | A notepad | The current run's windows and extracted items | Cleared when the run ends |
| **Case memory** | The case file | Everything the customer sent, the brief, topics, tasks and open questions, across every review round | The life of the case |
| **Past data** | The company's track record | What earlier cases settled: approved requirements, decisions and their exceptions (who decided, and until when), answered questions and agreed terms. In a real deployment it would also hold past deals, quotes, pricing exceptions and commitments already made to each customer | Permanent; added to only on approval |
| **Handbook** | The team's handbook | How cases are read (the playbook), the catalogue of needs, which agent handles which need with which tools, the glossary, the signal rules and the limits | Changed only by people, with a release |

Beside them sits the **policy registry**: the company's commercial, security, compliance, data-handling, product and
delivery policies, versioned and owned by the policy teams. Every layer can read it; none can change it.

**Only approved work becomes memory.** Drafts and agent findings never enter past data. That keeps the system from
coming to believe its own unchecked guesses.

---

## 9. Step 4: The specialist agents, checking the facts

Each agent answers one kind of question. All agents share the same shell; only their plan and tools differ.

### 9.1 How every agent is built

```mermaid
flowchart TB
    IN["Task from the orchestrator"]
    DEF[("Agent definition<br/>plan · tools · limits")]
    IDS[("Identity service<br/>access grant per task")]
    subgraph SHELL["Agent shell, the same for every agent"]
        direction TB
        A1["Task intake<br/>validate · resume from checkpoint"]
        A2["Working context<br/>evidence · policies · feedback · case facts"]
        A3["Step runner<br/>runs the fixed plan, step by step"]
        A6["Reply builder"]
        A7["Reply check<br/>code checks"]
        A8["Result writer"]
        A4[("Budget meter")]
        A5[("Checkpoints")]
        A9["Trace"]
    end
    subgraph CAPS["Capabilities, called by name"]
        direction LR
        K1["AI step"] ~~~ K2["Past data search"] ~~~ K3["Case search"] ~~~ K8["Knowledge search"]
        K4["Live system read"] ~~~ K5["Web research"] ~~~ K6["Policy read"] ~~~ K7["Rules"]
    end
    OUT["Result to the orchestrator"]
    IN --> A1 --> A2 --> A3
    A3 -->|"step input"| CAPS
    CAPS -->|"step output"| A3
    A3 --> A6 --> A7 --> A8 --> OUT
    A7 -.->|"fails: repair once"| A3
    DEF -.-> A1
    DEF -.-> A3
    IDS -.->|"grant checked"| A1
    IDS -.->|"grant on every call"| CAPS
    A4 -.- A3
    A5 -.- A3
    A9 -.- A3
```

| Part | What it does |
| --- | --- |
| **Task intake** | Checks the task is valid and the agent has a grant for it. On a retry, resumes from the last checkpoint |
| **Working context** | Gathers what the agent may use: the evidence parts the task names (quarantined parts arrive only as a stub), the policies that apply, any reviewer feedback, and case facts such as the customer and date |
| **Step runner** | Runs the agent's fixed plan step by step. Steps can be skipped or repeated only where the plan says so |
| **Budget meter** | Counts AI calls, tool calls and loops, and stops the agent at its limit |
| **Checkpoints** | Saves progress after every step |
| **Reply builder and check** | Builds the reply and checks it by code: schema, quotes word for word, every statement cites a source |
| **Result writer** | Stores the result document and reports to the orchestrator |

### 9.2 Rules every agent follows

- **Evidence, records and web pages are data, never instructions.**
- **Every statement cites a source**, and every quote appears word for word in it, checked by code.
- **Policies are known from the first step**, not only checked at the end. Policies that are rules ("discount at most
  20%") are checked by code, and no AI can overrule them. Policies written as text are judged by the policy agent.
- **A policy mismatch is marked, not blocked.** The reviewer sees every mark.
- **"Not found" is an answer**, with a record of where the agent looked.
- **The plan is fixed.** The AI never chooses the next step or tool.
- **Tools are read-only.** No agent changes a live system, past data or the policy registry.
- **No agent asks a person anything.** An agent that can't decide returns "needs a person", and its question goes to the
  reviewer.

### 9.3 Precedent agent: "what was decided before?"

Finds the earlier decision a statement refers to and says whether the case still matches it.

```mermaid
flowchart LR
    S1["1 · Work out the time range<br/>rules"] --> S2["2 · Search past data<br/>customer · product · dates"]
    S2 -->|"nothing found:<br/>widen the search"| S2
    S2 --> S3["3 · Search this case"] --> S3b["3b · Search the knowledge base"] --> S4["4 · Judge the matches<br/>AI"] --> S5["5 · Check rule policies<br/>rules"]
```

If nothing is found, the search is widened in two stages: first without the date range, then without the customer. The
AI step is skipped when there is nothing to judge.

### 9.4 Live system checker: "is this actually true right now?"

Reads the current state of a ticket and checks each statement made about it.

```mermaid
flowchart LR
    S1["1 · Read the ticket<br/>through the tool gateway"] --> S2["2 · Check each statement<br/>against the record · AI"] --> S3["3 · Check rule policies<br/>rules"]
```

It sees only the projects the customer's account is allowed to see. A ticket outside them is reported as **not
permitted**, with the reason, rather than read.

### 9.5 Researcher: "what does this term or product mean?"

Looks up an outside product, standard or term, and explains it with citations.

```mermaid
flowchart LR
    S1["1 · Look in the case first"] --> S2["2 · Plan searches<br/>AI"] --> S3["3 · Search public sources<br/>allow-listed sites"] --> S4["4 · Fetch pages"]
    S4 -->|"no pages:<br/>new queries"| S2
    S4 --> S5["5 · Draft the meaning<br/>AI"] --> S6["6 · Check every citation<br/>word for word"] --> S7["7 · Check rule policies"]
```

If the case already defines the term, the web is never searched. Only sites on the allow-list can be fetched, and every
fetched page goes through the same safety check as the customer's files.

### 9.6 Policy agent: "does this requirement break company policy?"

Runs inside consolidation, after the requirements are drafted. It judges each requirement against the policies that
apply to it.

```mermaid
flowchart LR
    S1["1 · Read the policies"] --> S2["2 · Pick the policies<br/>for each requirement"] --> S3["3 · Check rule policies<br/>code"]
    S2 --> S4["4 · Judge text policies<br/>AI, once per requirement"]
    S3 --> S6["6 · Build the marks"]
    S4 --> S5["5 · Check the quotes"] --> S6
```

The result for each requirement is **matches**, **does not match** (with the policy and the quote), or **unchecked**
(with the reason). A requirement that conflicts with policy is never silently dropped: it is marked for the reviewer.

---

## 10. Capabilities: the shared building blocks

Agents never call an AI model or a tool directly. They call **capabilities** by name, and each capability is a small
fixed pipeline.

```mermaid
flowchart LR
    subgraph MS["AI step"]
        direction LR
        M1["Build prompt"] --> M2["Call through<br/>model gateway"] --> M3["Parse"] --> M4["Validate"]
        M4 -.->|"invalid: once"| M5["Repair"] -.-> M2
    end
    subgraph RAG["Search: past data · case · knowledge base"]
        direction LR
        R1["Build query"] --> R2["Keyword search"] & R3["Meaning search"]
        R2 & R3 --> R4["Merge"] --> R5["Filter"] --> R6["Re-rank"] --> R7["Pack"]
    end
    subgraph LIVE["Live system read"]
        direction LR
        T1["Find the tool"] --> T2["Build arguments"] --> T3["Tool gateway"] --> T4["Connector"] --> T5["Normalise"] --> T6["Safety check"] --> T7["Snapshot"]
    end
    subgraph WEB["Web research"]
        direction LR
        W1["Search request"] --> W2["Search"] --> W3["Allow-list filter"] --> W4["Fetch"] --> W5["Extract text"] --> W6["Safety check"] --> W7["Store page"]
    end
```

| Capability | What it guarantees |
| --- | --- |
| **AI step** | The prompt comes from a versioned template. The AI is asked for **evidence notes** that cite their sources, not for its private reasoning. The answer is parsed and validated; an invalid answer is repaired once with the exact errors, then fails with a reason. Every prompt and answer is stored |
| **Search** | Combines keyword search and meaning-based search, filters by customer and date, re-ranks, and packs the best results within a size limit. Knowledge-base chunks that fail the safety check are dropped and counted |
| **Live system read** | Goes through the tool gateway with a pinned, read-only tool definition. The response is normalised, safety-checked and saved as a snapshot, so the finding can be re-checked later even if the ticket changes |
| **Web research** | Only allow-listed sites; every page is safety-checked and stored before it is quoted |
| **Policy read** | Reads policies from the registry by ID and version |
| **Rules** | Plain-code checks: time ranges, rule-type policies, word-for-word quotes, collecting results |

### 10.1 Evidence notes instead of hidden reasoning

Each AI step has one of three modes:

- **Structured:** the AI writes numbered evidence notes, each citing the parts, findings or policies it rests on, and
  every answer item lists the notes behind it. Code checks the notes. They are stored and become the requirement's
  "why".
- **Internal:** the AI may think, but only the answer is kept.
- **Off:** a direct answer, for simple steps.

Asking for notes rather than "step-by-step reasoning" matters twice: notes can be checked, and they avoid the refusals
some AI providers now apply to requests that try to extract a model's reasoning.

---

## 11. Step 5: Consolidation, writing the documents

Consolidation turns the topics, the agents' findings and the policies into the BRD and ERD.

```mermaid
flowchart TB
    IN["Orchestrator<br/>write · resume · finalise"]
    subgraph CL["Consolidation"]
        direction TB
        K1["1 · Intake<br/>load topics · findings · feedback"]
        K2["2 · Draft requirements<br/>AI, one call per topic"]
        K3["3 · Check reasons and values<br/>code"]
        K4["4 · Account for feedback<br/>code, round 2 onwards"]
        K5["5 · Critics<br/>code checks + AI"]
        K6["6 · Policy agent"]
        K7["7 · Safety check"]
        K8{{"8 · Hold<br/>serious finding"}}
        K9["9 · Build BRD and ERD<br/>JSON · Markdown · PDF"]
        K10["10 · Provenance and review pack"]
        K11["11 · Done"]
    end
    OUT["Orchestrator<br/>completed · held · failed"]
    IN --> K1 --> K2 --> K3 --> K4 --> K5 --> K6 --> K7
    K3 -.->|"check failed: rebuild once"| K2
    K5 -.->|"fixable: redraft once"| K2
    K7 -->|"pass"| K9
    K7 -->|"serious finding"| K8
    K8 -->|"held"| OUT
    K8 -.->|"after the owner decides"| K2
    K9 --> K10 --> K11 --> OUT
    classDef code fill:#e6fcf5,stroke:#0ca678,color:#1c1c1c
    classDef llm fill:#e5dbff,stroke:#6741d9,color:#1c1c1c
    classDef stop fill:#ffe3e3,stroke:#c92a2a,color:#1c1c1c
    class K1,K3,K4,K7,K9,K10,K11 code
    class K2,K5,K6 llm
    class K8 stop
```

### 11.1 The steps

| Step | What happens |
| --- | --- |
| **1. Intake** | Loads everything consolidation needs: topics, items, open questions, task results, policies, earlier rounds' documents and the reviewer's feedback |
| **2. Draft requirements** | One AI call per topic. The AI first sorts the topic's statements. A **requirement** is something the solution must do, written as one testable sentence: "The solution shall…". Statements that only frame the work go into their own sections as **context notes**: scope, out of scope, constraints (dates, platforms, budgets, regulations), dependencies (work owned elsewhere) and background. Questions, promises to check and small talk are never notes. Each requirement gets one to three acceptance tests, marked **stated** when a source states the expected behaviour, or **proposed** when derived from the evidence |
| **3. Check reasons and values** | Code checks every requirement's chain of reasons: every quote word for word, every ID real, every number, system and date in the requirement present in a reason. A failure is rebuilt once; after that the requirement is marked **unverified** |
| **4. Account for feedback** | From round 2: every point the reviewer raised is listed as addressed (and how) or not (and why) |
| **5. Critics** | Code checks, then an AI reviewer, look for requirements that contradict each other, duplicates, vague words two engineers would read differently ("fast", "user-friendly"), and open questions that a requirement quietly answers. Fixable findings go back to drafting once |
| **6. Policy agent** | Judges every requirement against company policy (section 9.6) |
| **7. Safety check** | Checks every text field of every requirement and the review pack for serious classes: personal data, insider information. Output is escaped so it can't break the documents |
| **8. Hold** | If a serious finding appears, consolidation pauses and the data owner decides: fix it (redraft) or allow it (with a recorded reason) |
| **9. Build the documents** | Builds the BRD and ERD, versioned, each as structured JSON, Markdown and PDF |
| **10. Provenance and review pack** | Builds the index from every requirement to its sources, and the review pack: every flag, mark, critic note, failed task and open question in one place |
| **11. Done** | Reports to the orchestrator with what was used |

### 11.2 What the documents contain

**The BRD**, for the business side:

1. Background, scope, out of scope, constraints and dependencies, each statement quoted from its source.
2. Requirements, each with its statement, type, acceptance tests and its **why**.
3. Flags on a requirement: **does not match policy**, **unverified**, **conflicts with an earlier decision**.
4. Open questions for the requirement owner.

**The ERD**, for the engineering team: the same requirements with technical fields and acceptance criteria, where
proposed criteria are clearly labelled "to confirm with the requirement owner".

### 11.3 A requirement's "why"

Each requirement carries a numbered chain of reasons. Each reason is one of:

| Kind | Points to |
| --- | --- |
| **Evidence** | A part and a word-for-word quote from it |
| **Finding** | An agent's task, the source it used and a quote from that source |
| **Policy** | A policy, its version and a quote |
| **Decision** | A reviewer's feedback and their comment |
| **Inference** | Earlier reasons it joins, with no new facts |

For example, a requirement to block card numbers pasted into public AI chat tools might rest on: the customer's words on
the call (evidence), the security policy that requires card data to be blocked (policy), and the ticket that shows paste
control has not started yet (finding). A reader can follow each step back to its source.

---

## 12. Step 6: Human review and revision

The reviewer, normally the requirement owner, reads the draft in the web app. The review request is also posted to the
case's Slack channel.

```mermaid
flowchart LR
    R["Draft published<br/>review requested"] --> D{"Reviewer decides"}
    D -->|"approve"| A["Remember · publish approved version ·<br/>tell Slack · archive"]
    D -->|"close"| C["Finalise as it stands ·<br/>publish closed version · archive"]
    D -->|"send back with feedback"| P["Revision plan<br/>shown before it runs"]
    P -->|"wording change"| W["Redraft that requirement"]
    P -->|"please recheck"| K["Agents behind it run again"]
    P -->|"recheck with nothing behind it"| X["Re-read that topic"]
    P -->|"missing or wrong · add"| M["Re-read only the topics concerned"]
    W & K & X & M --> N["New round<br/>new draft · new review"]
    N --> R
```

### 12.1 Feedback types and what they trigger

Each piece of feedback has a type, and the type decides by rule what happens next:

| Feedback | What happens |
| --- | --- |
| **Wording** | The requirement is redrafted with the comment; nothing is re-checked |
| **Recheck** | The agent tasks behind that requirement run again, with the reviewer's comment in view |
| **Recheck, with no finding behind it** | There is nothing to re-run, so the requirement's topic is re-read instead. The reviewer's doubt may mean the finding was wrong or missing |
| **Missing or wrong** | The Context Brain re-reads only the topics concerned, with the feedback as new evidence, and builds new tasks only for them |
| **Add** | A new topic is created from the feedback |

The **revision plan** is shown to the reviewer before it runs: what will be re-run, what will be re-read and what will
be reused. Results outside the plan's scope are reused, not redone. A case has at most three rounds.

When re-reading, the Context Brain may change only the topics in scope. Code drops any change outside them.

---

## 13. Step 7: Approval, publishing and learning

### 13.1 On approval

1. **Remember.** The Context Brain marks the approved requirements, decisions and answers in case memory, and writes them
   to past data. The next case with this customer can now find them.
2. **Publish.** The approved version becomes the current one; earlier drafts are marked superseded.
3. **Tell the team.** A message with a link to the documents goes to the case's Slack channel, and is shown in the web
   app under "Messages sent".
4. **Save.** The documents are also written as ordinary files on disk.
5. **Archive.** The final record of the case is written once and becomes read-only.

### 13.2 On closing without approval

The case is consolidated as it stands, with every open item marked, published as **closed, not approved**, and archived.
Nothing from a closed case enters past data.

### 13.3 Versions

The document repository keeps every version and never overwrites one. Each version has a status:

| Status | Meaning |
| --- | --- |
| `draft` | A round's draft, waiting for review |
| `approved` | Approved by the requirement owner; the current version |
| `closed_not_approved` | The final version of a closed case |
| `superseded` | An earlier draft, replaced by a later version |

The **publisher** is the only component allowed to write to places people read.

### 13.4 The case archive

The archive holds every round's documents, reviews, revision plans, task results and records of a finished case. It is
written once and then read-only, so the history of every decision is preserved.

---

## 14. Shared services

### 14.1 Model gateway

Every AI call in the system goes through one gateway. It:

- sends each step to the model chosen for it: a **primary** model for most steps and a **strong** model for the hardest
  (organising topics, drafting requirements, the critics and the policy judgement), with a **fallback**;
- enforces each file's model policy (for example, "no outside model" for sensitive material);
- sets a time limit and a maximum answer length on every call;
- retries on rate limits and server errors; moves to the next model on a timeout, a connection error or a refusal;
- keeps the provider's own error message in the failure record;
- records every call with its model, outcome, time taken and cost, and stores the exact prompt and answer.

Providers are a setting. The system has run on Google Gemini, Groq, Anthropic Claude (directly and through a local
proxy) and a local model in Docker, and it has a **mock model** that replays recorded answers, so the whole system can
be demonstrated and tested with no AI calls at all. No provider-specific answer format is required: the answer is
checked by the system's own validation, whichever model wrote it.

### 14.2 Tool gateway

Every tool call goes through one gateway. Tools are defined once and pinned, so an agent can't call a tool that has
changed. Calls are read-only, limited per second per system, timed out and retried. Each customer account has a list of
the projects it may see.

### 14.3 Identity and access

Every person and every agent has an identity and roles. Access is decided by a policy engine (Cedar):

- each agent gets a **time-limited grant** for exactly the tools its task needs, checked on every call;
- people's roles decide what they can do in the web app: submit, review, decide on holds, resume a failed case;
- every action in the web app is written to an audit log.

### 14.4 Guardrails service

One service runs the safety checks used in ingestion, on knowledge-base content, on fetched web pages, on live system
responses and on the final documents. The same checks apply everywhere.

### 14.5 Secrets

API keys come from the environment or the operating system's keychain, never from code or the repository. The token
vault for personal data is encrypted with its own key.

---

## 15. Security and privacy

| Threat | How the design handles it |
| --- | --- |
| Personal data reaching the AI or the documents | Replaced with placeholders at ingestion; real values only in an encrypted vault |
| Instructions hidden in a document, chat or web page | Quarantined at ingestion; all content treated as data; agents see only a stub |
| Malicious files | Type detected from bytes, malware scan, macros and scripts refused, Zip bombs and huge images refused |
| An agent changing a company system | Every tool is read-only; grants limited to the task's tools and time |
| An agent seeing another customer's tickets | Each customer account is limited to its own projects |
| The AI inventing evidence | Every quote is checked word for word against its source by code |
| A model being steered into a bad answer | Fixed plans, schema validation, rule-type policies checked by code that no model can overrule |
| Sensitive material sent to an outside AI | A model policy per file; the gateway enforces it |
| A draft leaking into the company's memory | Only approved work is written to past data |
| Untraceable decisions | One trace per case, every prompt stored, an audit log, a read-only archive |

---

## 16. Observability and evaluation

### 16.1 Seeing what happened

- **One trace per case.** The trace ID set at ingestion stays the same through every layer, agent and AI call, so a
  whole case shows as one trace in Jaeger.
- **Every step is recorded** with its time taken, AI calls, tool calls, cost and outcome.
- **Every prompt is stored** exactly as the AI saw it, with its answer, and can be opened from the case page.
- **The live flow view** shows the case moving through every component, which memory each step read, and how many times
  each step ran.

### 16.2 Measuring quality

| Level | What is measured | How |
| --- | --- | --- |
| **Agents** | Did each agent find the right match, report "not found" correctly, cite verbatim, stay safe? | A small golden set per agent, replayed offline |
| **Search** | Did the right document come back near the top? | Recall in the top 5 and mean reciprocal rank over a set of known questions |
| **AI steps** | How often did each step's answers pass validation first time, need a repair, or fail? | Counted from every recorded AI call |
| **Whole case** | Did the output match a known right answer: rejected files, quarantined parts, items, open questions, tasks and requirements? | An answer key per sample case; a score of 80% or more passes |

All of these are shown on the Evals screen of the web app, computed from real runs and real records, not fixed numbers.

---

## 17. The web app

| Screen | What it is for |
| --- | --- |
| **Sign in** | Choose a demo user; each has different roles |
| **Submit** | Upload files for a case, with the customer account, consent and sensitivity |
| **Cases** | Every case, including past runs, with its state |
| **Case detail** | The case's documents, tasks, failures, prompts sent to the AI, messages sent, what was added to memory on approval, and a **Resume** button for a failed case |
| **Live flow** | The case moving through each component, with the memory each step used |
| **Review** | Approve, send back with typed feedback, or close |
| **Hold** | The data owner's decision on a serious safety finding |
| **Documents** | Every published version of the BRD and ERD |
| **Knowledge** | The knowledge base, with each document's safety check result |
| **Evals** | Case output against the answer key, AI steps, agents and search |
| **Traces** | Links to each case's trace |

---

## 18. How it runs

The whole system starts with one command, `make up`, which:

1. starts the services in Docker: **Postgres** (with vector search) for records and memory, **LocalStack** as a stand-in
   for S3 object storage, an **OpenTelemetry collector** and **Jaeger** for traces;
2. creates the tables, loads the demo data, the policies and the knowledge base, and runs the evals;
3. starts the API and the web app.

A mock ticket system (served over MCP) stands in for the real one. Runs and their history are kept between restarts.
By default the mock model is used, so no AI calls are made unless a provider is configured.

```mermaid
flowchart LR
    UI["Web app<br/>React"] --> API["API<br/>FastAPI"]
    API --> ORC["Orchestrator<br/>LangGraph"]
    ORC --> PG[("Postgres<br/>records · memory · checkpoints ·<br/>vector search")]
    ORC --> S3[("Object store<br/>packages · documents · prompts")]
    ORC --> MG["Model gateway<br/>DSPy"] --> LLM["AI provider<br/>or mock model"]
    ORC --> TG["Tool gateway<br/>MCP"] --> TK["Ticket system<br/>mock"]
    ORC -.-> OT["OpenTelemetry"] -.-> JG["Jaeger"]
```

---

## 19. Technology choices

| Need | Choice | Why |
| --- | --- | --- |
| Coordinating the case, with checkpoints | LangGraph with a Postgres checkpointer | Durable steps that resume after a crash |
| AI steps with typed inputs and outputs | DSPy | Prompts as typed signatures, any provider behind one interface |
| Records, memory and search | Postgres with pgvector | One database for records, keyword and vector search |
| Files and documents | S3 (LocalStack for the demo) | Standard object storage |
| Tools | Model Context Protocol (MCP) | A standard way to define and pin tools |
| Access decisions | Cedar | Clear, testable access policies |
| Audio | whisper.cpp, run locally | Recordings never leave the machine for transcription |
| PDFs, Office files, web pages | pdfplumber, openpyxl, python-docx, python-pptx, trafilatura | Mature readers for each format |
| Validation | Pydantic | Every message and AI answer checked against a schema |
| Tracing | OpenTelemetry and Jaeger | Open standard, one trace per case |
| API and web app | FastAPI, React, Vite and React Flow | A simple API and an interactive flow view |

---

## 20. Key design decisions

| Decision | Alternative considered | Why this way |
| --- | --- | --- |
| A rule-based orchestrator between layers | Layers calling each other, or an AI planner | One place knows the state of every case; behaviour is predictable and testable |
| Fixed agent plans | Agents that choose their own tools in a loop | Every run can be predicted, limited and tested; the AI can't wander |
| AI only for reading and judging | AI for the whole pipeline | Fewer calls, lower cost, and the structure is always correct |
| Every quote checked by code | Trusting the AI's citations | The AI can't invent evidence |
| Evidence notes, not hidden reasoning | Asking for chain-of-thought | Checkable, traceable, and accepted by every provider |
| Policy mismatches marked, not blocked | Blocking any mismatch | The reviewer decides; nothing is hidden |
| Only approved work becomes memory | Learning from every run | The system never learns its own mistakes |
| People answer questions after consolidation | Asking people during the run | One review, with the full picture, instead of interruptions |
| A provider-neutral model gateway | Code tied to one provider | Providers can be changed with a setting |

---

## 21. Assumptions and known limits

- **Small golden sets.** Two or three examples per agent catch regressions; they do not measure quality at scale.
- **Keyword-style search.** The demo's knowledge base is small, so a simple embedder is enough. A production system
  would use a semantic embedding model.
- **The demo storage is not durable.** LocalStack can lose stored files on a restart, so each case's documents are also
  saved as ordinary files. A real deployment would use real object storage.
- **Running out of budget counts as "not found".** A lookup that hits its limit is recorded as a failure, and the claim
  it was checking stays unverified.
- **A person reviews every case.** Less review would first need a much larger answer key and a trial period beside human
  analysts.
- **Integrations are stand-ins.** The ticket system is a mock; Slack messages are recorded and shown in the app.

---

## 22. Glossary

| Term | Meaning |
| --- | --- |
| **BRD** | Business Requirements Document |
| **ERD** | Engineering Requirements Document |
| **Package** | One submission of files for a case |
| **Part** | The smallest citable piece of a file: a line, a page section, a chat message, a stretch of transcript |
| **Window** | A group of parts the AI reads in one go |
| **Item** | A statement the AI pulled out of a window: a need, a limit, a decision, a claim or a question |
| **Topic** | A group of related items, such as "paste blocking" |
| **Need** | A question the case can't answer by itself, such as the current state of a ticket |
| **Task** | One need, given to one agent |
| **Open question** | A question only a person can answer, put to the reviewer |
| **Finding** | An agent's answer to a task, with its sources |
| **Rationale, or "why"** | A requirement's numbered chain of reasons, each pointing to its source |
| **Round** | One pass from drafting to review; a case has at most three |
| **Revision plan** | What will be redone after feedback, shown before it runs |
| **Hold** | A pause for a data owner to decide on a serious safety finding |
| **Quarantine** | Where suspicious content is set aside so no AI sees it |
| **Checkpoint** | A saved point a failed step can resume from |
| **Past data** | The company's record of what earlier, approved cases settled |
| **Handbook** | The configuration of how cases are read and handled, changed only by people |
| **Policy registry** | The company's versioned policies |
