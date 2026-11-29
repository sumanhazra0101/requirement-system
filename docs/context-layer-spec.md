# Context Layer: Input and Output Spec

*Draft, 2026-11-29. Part of the four-layer view: Ingestion plane → **Context layer** → Multi-agent layer → Consolidation layer. Every hand-off between layers goes through the orchestrator ([architecture overview](architecture-overview.md)). Follows the [ingestion layer spec](ingestion-layer-spec.md).*

This spec covers one path: what arrives from the ingestion layer, how the context layer gathers its context, and what it returns for the multi-agent layer. Both hand-offs go through the orchestrator: it starts this layer, and it sends the tasks this layer returns. How context is updated later (human answers, approved results) will be a separate spec.

## 1. The layer as a whole

| | Spec |
| --- | --- |
| Input | `context.run` from the orchestrator, carrying the ingestion layer's `package.ingested` event unchanged (box C1). In a revision round: `context.revise`, scoped by the orchestrator (section 7) |
| Output | `context.completed` to the orchestrator, carrying a **dispatch**: one `agent_task` for every need the case can't answer itself, usually for **several agents at once** (box C6). The orchestrator sends the tasks to the multi-agent layer |
| Rule | The Brain never writes evidence. Everything an agent receives as evidence is an exact part from ingestion. Everything the Brain writes is a label, a classification or a copied value, and code checks it before it is used |

Every message uses the envelope from the ingestion spec: `schema`, `message_id`, `trace_id`, `package_id`, `case_id`, `produced_by`, `produced_at` and `body`. The examples below show the `body` only.

## 2. Boxes and flow

![Context layer boxes: C1 Case loader, C2 Warm-up, C3 Prepare, C4 Brain pass 1 (extract), C5 Brain pass 2 (organise), C6 Task builder; memories L1 case, L0 working memory, L6 procedural and past data (L2, read only); input from and output to the orchestrator](img/context-flow.png)

*Diagram source: [img/context-flow.mmd](img/context-flow.mmd). Re-render with `mmdc -i context-flow.mmd -o context-flow.png -b white -s 2` from `docs/img`.*

| Box | Kind | Input | Output |
| --- | --- | --- | --- |
| C1 Case loader | Rule-based | `context.run` (carrying `package.ingested`) | Case record and parts in L1; `case.loaded` |
| C2 Warm-up | Rule-based | `case.loaded`, metadata, L6, past data | Case brief and seeded topics in L1; `case.warmed` |
| C3 Prepare | Rule-based | `case.warmed`, parts from L1, L6 rules | Window plan in L0 |
| C4 Brain pass 1: extract | Brain, once per window | Case brief, need catalogue, one window | Items for that window, checked by code, in L0 |
| C5 Brain pass 2: organise | Brain, once per case | Case brief, need catalogue, seeded topics, all items | Topics with quoted members and needs, checked by code, in L1 |
| C6 Task builder | Rule-based | Topics, L6 directory, parts from L1, policy registry | `context.completed` to the orchestrator: a dispatch record, one `agent_task` per open need an agent handles (with its policies), and open questions for the reviewer; task records in L1 |

| Memory | Holds | Written by | Read by |
| --- | --- | --- | --- |
| L1 case | Case record, parts, case brief, topics, tasks | C1, C2, C5, C6 | C2, C3, C5, C6 |
| L0 working memory | Window plan, pass 1 items, progress | C3, C4 | C4, C5 |
| L6 procedural | Playbook, need catalogue, glossary, agent directory, signal rules, limits | Releases only | Every box |
| Past data (L2) | Approved results of earlier cases | Not written by this path | C2, read only, by exact keys |
| Policy registry | The org's policies, versioned, owned by the policy teams | Never written by this layer | C2 (index) and C6 (full text), read only |

The worked example follows one thread of case RC-2026-0142: what Jira ticket DLP-482 covers. It is mentioned in the call, the PRD and Slack.

## 3. Box specs

### C1 Case loader

Turns the ingestion event into case memory. Rule-based; the Brain is not involved.

**Input:** `context.run` from the orchestrator. It carries the `package.ingested` event exactly as ingestion produced it ([architecture overview](architecture-overview.md), section 4.2). This is the event:

```json
{
  "event": "package.ingested",
  "case_id": "RC-2026-0142",
  "package_id": "pkg-2026-10-15-0007",
  "status": "partial",
  "manifest_key": "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/manifest.json",
  "occurred_at": "2026-10-15T09:14:02Z"
}
```

**What it does:** reads the manifest, then each accepted file's record from S3. It writes the case record and every part to L1, unchanged. A new `case_id` creates the case; an existing one is extended, and parts already stored (same `part_id`) are skipped.

**Output:** writes to L1 (formats in L1 below), then `case.loaded`:

```json
{
  "event": "case.loaded",
  "case_id": "RC-2026-0142",
  "package_id": "pkg-2026-10-15-0007",
  "new_case": true,
  "parts_added": 756,
  "parts_quarantined": 1,
  "files": ["call_globex_2026-10-14.mp3", "prd_v0.3.md", "CP-17_v4.pdf", "slack_proj-genai-dlp.json", "mockup_policy_editor.png"]
}
```

### C2 Warm-up

Collects what is already known before the Brain reads anything. Rule-based.

**Input:** `case.loaded`, plus three reads:

| Read | From | Key |
| --- | --- | --- |
| Metadata and file list | L1 case record (from the manifest header) | `case_id` |
| Playbook, brief size limit | L6 | `case_type` |
| Glossary | L6 | `product_area` |
| Policy index | Policy registry | `case_type`, `product_area`, `region`, `account_id` |
| History | Past data (L2) | `account_id`, `participant_id`s, `product_area` |

**What it does:** builds the case brief, capped at the size limit set in L6, keeping the most recent history items and counting the rest. Fills `known_terms` from two places: the L6 glossary for the product area, and terms approved in earlier cases. Adds a **policy index**: the ID, version, kind and title of every policy in scope for the case. Turns open questions and approved requirements from history into seeded topics with status `carried_over`.

**Output:** the case brief and seeded topics, written to L1, then `case.warmed`.

```json
{
  "case_id": "RC-2026-0142",
  "playbook": "calls_to_brd_erd@1.0.0",
  "account": { "account_id": "crm-acc-00731", "company": "Globex", "industry": "Financial services", "region": "EMEA" },
  "product_area": "GenAI DLP",
  "participants": [
    { "participant_id": "pt_51c0e9", "name": "<PERSON:p_51c0e9>", "org": "Globex", "side": "customer", "role": "CISO", "past_cases": 0 },
    { "participant_id": "pt_2b81d4", "name": "<PERSON:p_2b81d4>", "org": "Northwind Cyber", "side": "internal", "role": "Director of Product", "past_cases": 0 }
  ],
  "meetings": [
    { "meeting_id": "mtg-2026-10-14-globex", "file": "call_globex_2026-10-14.mp3", "sequence": 1,
      "speaker_proposals": { "SPEAKER_1": "pt_2b81d4 (0.71)", "SPEAKER_2": "pt_51c0e9 (0.64)" } }
  ],
  "files": [
    { "file": "call_globex_2026-10-14.mp3", "kind": "audio", "duration": "39:44", "parts": 214 },
    { "file": "prd_v0.3.md", "kind": "text", "parts": 57 },
    { "file": "CP-17_v4.pdf", "kind": "pdf", "parts": 96 },
    { "file": "slack_proj-genai-dlp.json", "kind": "chat", "parts": 388 },
    { "file": "mockup_policy_editor.png", "kind": "image", "parts": 1 }
  ],
  "known_terms": {
    "from_glossary": ["DLP", "GenAI tool", "source code upload", "block", "warn", "Jira"],
    "from_history": []
  },
  "history": { "previous_cases": [], "approved_requirements": [], "decisions": [], "open_questions": [] },
  "policy_index": [
    { "policy_id": "POL-SEC-017", "version": "4", "kind": "security", "title": "Restricted data and unapproved AI services" },
    { "policy_id": "POL-COM-004", "version": "3", "kind": "commercial", "title": "Maximum discount" }
  ],
  "seeded_topics": [],
  "notes": ["First case for this account: no past data yet."]
}
```

```json
{ "event": "case.warmed", "case_id": "RC-2026-0142", "seeded_topics": 0 }
```

### C3 Prepare

Cuts the case into windows the Brain can read, and does the cheap work first. Rule-based.

**Input:** `case.warmed`, the case's parts from L1, and from L6 the signal rules, filler rules and window settings: the maximum window size, and how many parts of the previous window to repeat as context.

**What it does:**

1. **Duplicates:** parts with the same normalised text (quoted email replies, forwarded messages) keep one copy; the others are marked `duplicate_of`.
2. **Filler:** parts matching filler rules ("can you hear me", signatures, legal footers) are marked `noise` and not sent to the Brain.
3. **Signals:** exact patterns are attached to parts as hints, such as a Jira key, a past reference ("as we agreed") or a term that is in neither list of the brief's `known_terms`.
4. **Windows:** remaining parts are cut into windows per file, in playbook order (calls first). Each window lists its own parts and the context parts it borrows from the previous window.

Quarantined parts never enter a window.

**Output:** the window plan, written to L0.

```json
{
  "case_id": "RC-2026-0142",
  "windows": [
    { "window_id": "w01", "file": "call_globex_2026-10-14.mp3",
      "part_ids": "part_4be1c09d_e1_0001..0050", "context_part_ids": null },
    { "window_id": "w08", "file": "prd_v0.3.md",
      "part_ids": "part_a91f03be_e1_0001..0050", "context_part_ids": null },
    { "window_id": "w11", "file": "slack_proj-genai-dlp.json",
      "part_ids": "part_77ad31f0_e1_0051..0100", "context_part_ids": "part_77ad31f0_e1_0046..0050" }
  ],
  "window_count": 15,
  "excluded": {
    "duplicates": [ { "part_id": "part_77ad31f0_e1_0212", "duplicate_of": "part_77ad31f0_e1_0094" } ],
    "noise": [ { "part_id": "part_4be1c09d_e1_0040", "rule": "filler.audio_check" } ],
    "quarantined": ["part_77ad31f0_e1_0118"]
  },
  "signals": [
    { "part_id": "part_4be1c09d_e1_0048", "type": "entity_id", "value": "DLP-482", "rule": "jira_key" },
    { "part_id": "part_a91f03be_e1_0014", "type": "entity_id", "value": "DLP-482", "rule": "jira_key" },
    { "part_id": "part_77ad31f0_e1_0094", "type": "entity_id", "value": "DLP-482", "rule": "jira_key" },
    { "part_id": "part_4be1c09d_e1_0063", "type": "past_reference", "value": "last quarter", "rule": "as_we_agreed" },
    { "part_id": "part_4be1c09d_e1_0101", "type": "unknown_term", "value": "Copilot Workspace plugin", "rule": "not_in_known_terms" }
  ]
}
```

Only some windows, exclusions and signals are shown. Ranges like `0001..0050` stand for the full list of part IDs.

### C4 Brain pass 1: extract

The Brain runs once per window, and windows can run in parallel. The Brain finds the statements that matter in its window and says what information each one is missing.

**Input:**

| Field | Notes |
| --- | --- |
| `case_brief` | From C2: account, participants and their roles, known terms, history, policy index (so the Brain notices statements that touch a policy) |
| `kinds` | From L6: `need`, `constraint`, `decision`, `commitment`, `question`, `context`, `noise` |
| `need_catalogue` | From L6: each need's name, description and the copied values it requires. No agent names |
| `window` | The window's own parts and context parts as `llm_content`, with their signals |

```json
{
  "case_brief": "…the C2 brief…",
  "kinds": ["need", "constraint", "decision", "commitment", "question", "context", "noise"],
  "need_catalogue": [
    { "need": "system_state", "description": "Names something in a live system whose current state decides whether the statement is right",
      "copied_inputs": ["entity_id"] },
    { "need": "prior_decision", "description": "Refers to something decided before that must be found and checked",
      "copied_inputs": ["reference"] },
    { "need": "unknown_term", "description": "Uses a term that is not in the brief's known terms (the L6 glossary plus terms approved in earlier cases), so its meaning here is unclear",
      "copied_inputs": ["term"] },
    { "need": "external_fact", "description": "Makes a claim about a standard, regulation, vendor or product outside the company",
      "copied_inputs": ["term"] },
    { "need": "confirmation", "description": "Only a person can decide it: scope, priority, or a security choice",
      "copied_inputs": [] }
  ],
  "window": {
    "window_id": "w01",
    "file": "call_globex_2026-10-14.mp3",
    "context_parts": [],
    "parts": [
      { "part_id": "part_4be1c09d_e1_0047", "signals": [],
        "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0047\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:15:55.000-00:16:01.900\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nAnd the blocking you showed, is that tracked somewhere?\n</part>" } ] },
      { "part_id": "part_4be1c09d_e1_0048", "signals": [ { "type": "entity_id", "value": "DLP-482" } ],
        "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0048\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:16:02.100-00:16:04.800\" speaker=\"SPEAKER_1 (proposed: pt_2b81d4, Northwind Cyber, internal, Director of Product)\">\nIs that covered under DLP-482? I'll check.\n</part>" } ] }
    ]
  }
}
```

Two of the window's parts are shown.

**Output:** one result per own part (so coverage can be checked), and the items.

| Field | Notes |
| --- | --- |
| `part_results[]` | Every own part of the window: `part_id`, `kind`, and the `item_ids` it produced (empty for `context` and `noise`) |
| `reasoning` | Mode `structured`, short (300 tokens per window), and **only for items that raise a need**: numbered thoughts, each with `refs` (the part IDs it uses). Checked and stored like every `structured` step's reasoning ([multi-agent layer spec](multi-agent-layer-spec.md), section 4.3); never evidence. Items with no need carry no reasoning |
| `items[]` | `item_id`, `part_ids`, `quote` (exact words from the part), `kind`, `need` (from the catalogue, or `null`), `inputs` (copied values), `confidence`, `reasoning_steps` (why this need; only on items that raise one) |

```json
{
  "window_id": "w01",
  "part_results": [
    { "part_id": "part_4be1c09d_e1_0047", "kind": "question", "item_ids": ["w01-i06"] },
    { "part_id": "part_4be1c09d_e1_0048", "kind": "question", "item_ids": ["w01-i07"] }
  ],
  "items": [
    { "item_id": "w01-i06", "part_ids": ["part_4be1c09d_e1_0047"],
      "quote": "is that tracked somewhere?", "kind": "question",
      "need": null, "inputs": {}, "confidence": 0.8 },
    { "item_id": "w01-i07", "part_ids": ["part_4be1c09d_e1_0048"],
      "quote": "Is that covered under DLP-482?", "kind": "question",
      "need": "system_state", "inputs": { "entity_id": "DLP-482" }, "confidence": 0.95 }
  ]
}
```

**Checked by code before anything is saved:**

| Check | If it fails |
| --- | --- |
| Every own part of the window appears once in `part_results` | Window retried once, then flagged for review |
| Each `quote` occurs word for word in one of the item's parts | Item dropped and logged |
| Each copied value in `inputs` occurs word for word in the item's parts | Item dropped and logged |
| `need` is in the catalogue, `kind` is in the list | Item dropped and logged |
| `part_ids` belong to this window's own parts | Item dropped and logged |
| Every reasoning `ref` is a part of the window; quoted words in a thought occur in its refs; every item that raises a need names at least one reasoning step about its own part | Call repaired once, then the window is retried |

Valid items are saved to L0. Items from other windows, used in the rest of the example:

```json
[
  { "item_id": "w08-i03", "part_ids": ["part_a91f03be_e1_0014"],
    "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)", "kind": "need",
    "need": "system_state", "inputs": { "entity_id": "DLP-482" }, "confidence": 0.9 },
  { "item_id": "w11-i02", "part_ids": ["part_77ad31f0_e1_0094"],
    "quote": "DLP-482 is only about file uploads, not pasted prompts", "kind": "context",
    "need": "system_state", "inputs": { "entity_id": "DLP-482" }, "confidence": 0.86 },
  { "item_id": "w01-i02", "part_ids": ["part_4be1c09d_e1_0042"],
    "quote": "For us blocking is a must, logging is not enough.", "kind": "need",
    "need": null, "inputs": {}, "confidence": 0.92 },
  { "item_id": "w03-i04", "part_ids": ["part_4be1c09d_e1_0101"],
    "quote": "Does your engine also cover the new Copilot Workspace plugin?", "kind": "question",
    "need": "unknown_term", "inputs": { "term": "Copilot Workspace plugin" }, "confidence": 0.41 },
  { "item_id": "w03-i09", "part_ids": ["part_4be1c09d_e1_0122"],
    "quote": "Is Copilot Workspace tracked in DLP-517?", "kind": "question",
    "need": "system_state", "inputs": { "entity_id": "DLP-517" }, "confidence": 0.9 },
  { "item_id": "w02-i03", "part_ids": ["part_4be1c09d_e1_0063"],
    "quote": "As we agreed last quarter, logging is fine for internal tools", "kind": "decision",
    "need": "prior_decision", "inputs": { "reference": "last quarter" }, "confidence": 0.93 },
  { "item_id": "w04-i02", "part_ids": ["part_4be1c09d_e1_0158"],
    "quote": "Do we block or only warn for contractors?", "kind": "question",
    "need": "confirmation", "inputs": {}, "confidence": 0.55 }
]
```

### C5 Brain pass 2: organise

The Brain runs once per case, on items rather than text. Items are much smaller than the parts they come from, so even a large case can be organised in one pass.

**Input:**

| Field | Notes |
| --- | --- |
| `case_brief` | From C2 |
| `need_catalogue` | From L6, as in C4 |
| `seeded_topics` | From C2: topics carried over from earlier cases |
| `items` | Every valid item from pass 1, with its quote but not the full part text |

```json
{
  "case_brief": "…the C2 brief…",
  "need_catalogue": "…as in C4…",
  "seeded_topics": [],
  "items": [
    { "item_id": "w01-i06", "quote": "is that tracked somewhere?", "kind": "question", "need": null, "inputs": {} },
    { "item_id": "w01-i07", "quote": "Is that covered under DLP-482?", "kind": "question", "need": "system_state", "inputs": { "entity_id": "DLP-482" } },
    { "item_id": "w08-i03", "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)", "kind": "need", "need": "system_state", "inputs": { "entity_id": "DLP-482" } },
    { "item_id": "w11-i02", "quote": "DLP-482 is only about file uploads, not pasted prompts", "kind": "context", "need": "system_state", "inputs": { "entity_id": "DLP-482" } },
    { "item_id": "w01-i02", "quote": "For us blocking is a must, logging is not enough.", "kind": "need", "need": null, "inputs": {} },
    { "item_id": "w03-i04", "quote": "Does your engine also cover the new Copilot Workspace plugin?", "kind": "question", "need": "unknown_term", "inputs": { "term": "Copilot Workspace plugin" } },
    { "item_id": "w03-i09", "quote": "Is Copilot Workspace tracked in DLP-517?", "kind": "question", "need": "system_state", "inputs": { "entity_id": "DLP-517" } },
    { "item_id": "w02-i03", "quote": "As we agreed last quarter, logging is fine for internal tools", "kind": "decision", "need": "prior_decision", "inputs": { "reference": "last quarter" } },
    { "item_id": "w04-i02", "quote": "Do we block or only warn for contractors?", "kind": "question", "need": "confirmation", "inputs": {} }
  ]
}
```

**What it does:** groups items about the same subject into topics, keeps a need only if the case doesn't answer it itself, and marks statements that contradict each other.

**Output:** topics. Each topic is defined by its members' quotes; its label is only a name for people. **A topic carries every open need it has, so one topic can send work to several agents.** In this example four topics carry five open needs. Four go to three agents; T7 alone needs two, the second only after the first answers. The fifth, T11, is a question only a person can answer, so it becomes an **open question** for the review after consolidation.

| Field | Notes |
| --- | --- |
| `topic_id` | Stable within the case |
| `label` | A short name for people. Never shown to an agent as fact, never saved to past data |
| `members[]` | `item_id` and its `quote`, copied from the item |
| `needs[]` | Every open need of the topic, so one topic can need several agents. Each has `need_id`, `need`, its copied `inputs`, `from_item` (the item it came from), and optionally `after`: the `need_id` of a need, on this or another topic, that must be answered first |
| `conflicts[]` | Pairs of member items that contradict each other, with a one-line `note` |
| `status` | `open`, `resolved_in_case` (with `resolved_by`: an item ID and its quote), or `carried_over` |
| `confidence` | 0 to 1 |
| `reasoning_steps` | The Brain's thoughts behind the grouping, each need, each conflict and each `resolved_in_case`. Pass 2 uses mode `structured` (1,500 tokens), with item IDs as refs |

```json
{
  "topics": [
    { "topic_id": "T4", "label": "DLP-482 scope",
      "members": [
        { "item_id": "w01-i06", "quote": "is that tracked somewhere?" },
        { "item_id": "w01-i07", "quote": "Is that covered under DLP-482?" },
        { "item_id": "w08-i03", "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)" },
        { "item_id": "w11-i02", "quote": "DLP-482 is only about file uploads, not pasted prompts" },
        { "item_id": "w01-i02", "quote": "For us blocking is a must, logging is not enough." }
      ],
      "needs": [ { "need_id": "T4-n1", "need": "system_state", "inputs": { "entity_id": "DLP-482" }, "from_item": "w08-i03" } ],
      "conflicts": [ { "between": ["w08-i03", "w11-i02"], "note": "PRD ties DLP-482 to blocking source code; Slack says it excludes pasted prompts" } ],
      "status": "open", "confidence": 0.9 },
    { "topic_id": "T7", "label": "Copilot Workspace plugin",
      "members": [
        { "item_id": "w03-i04", "quote": "Does your engine also cover the new Copilot Workspace plugin?" },
        { "item_id": "w03-i09", "quote": "Is Copilot Workspace tracked in DLP-517?" }
      ],
      "needs": [
        { "need_id": "T7-n1", "need": "unknown_term", "inputs": { "term": "Copilot Workspace plugin" }, "from_item": "w03-i04" },
        { "need_id": "T7-n2", "need": "system_state", "inputs": { "entity_id": "DLP-517" }, "from_item": "w03-i09", "after": "T7-n1" }
      ],
      "conflicts": [], "status": "open", "confidence": 0.41 },
    { "topic_id": "T9", "label": "Logging for internal tools",
      "members": [ { "item_id": "w02-i03", "quote": "As we agreed last quarter, logging is fine for internal tools" } ],
      "needs": [ { "need_id": "T9-n1", "need": "prior_decision", "inputs": { "reference": "last quarter" }, "from_item": "w02-i03" } ],
      "conflicts": [], "status": "open", "confidence": 0.93 },
    { "topic_id": "T11", "label": "Contractors: block or warn",
      "members": [ { "item_id": "w04-i02", "quote": "Do we block or only warn for contractors?" } ],
      "needs": [ { "need_id": "T11-n1", "need": "confirmation", "inputs": {}, "from_item": "w04-i02" } ],
      "conflicts": [], "status": "open", "confidence": 0.55 }
  ],
  "noise_item_ids": []
}
```

**Checked by code before anything is saved:**

| Check | If it fails |
| --- | --- |
| Every item belongs to exactly one topic, or is listed in `noise_item_ids` | Call retried once, then the unplaced items become their own topics |
| Each member's `quote` equals the item's quote | Member removed |
| Each need's `inputs` equal the `from_item`'s inputs | Need removed and logged |
| `resolved_by` names a member item, and its quote occurs in that item's part | Status set back to `open` |
| `conflicts` name member items only | Conflict removed |
| `after` names an existing `need_id`, and the `after` links never form a loop | `after` removed and logged |
| Every reasoning `ref` is an item ID; every topic, need and conflict names at least one reasoning step | Call repaired once, then retried |

Topics are saved to L1. Pass 1 items are saved to L1 with them, and L0 is cleared.

### C6 Task builder

Turns **every** open need of **every** topic into its own `agent_task`. One case therefore usually triggers several agents, and one topic can trigger more than one. Rule-based: everything here comes from the topics, L6 and L1.

**Input:** the topics from L1, the agent directory from L6, and the parts from L1.

**What it does:**

1. **Picks the agent for each need:** the directory maps each need to exactly one agent. A `confirmation` need, or a need no agent handles, becomes an **open question** instead of a task: it goes into the dispatch's `open_questions`, and the reviewer answers it after consolidation. No person is asked anything during this layer or the next.
2. **Writes the question:** fills the need's question template from L6 with the copied inputs. No Brain wording is used.
3. **Selects evidence** from the members' parts, within the directory's limits:
    - one part for each distinct statement (near-identical parts are dropped);
    - both sides of every conflict;
    - the latest statement when a speaker changed what they said;
    - the previous part as `context` when a part doesn't make sense alone.
4. **Lists the rest by ID** in `more_evidence`.
5. **Attaches the policies** in scope for the task as `policies[]`: the entries of the brief's policy index whose scope matches the task's topic and need, with their full text read from the policy registry. Never the whole registry. The agent has them in its context before it starts.
6. **Orders the tasks.** Tasks run in parallel by default. A need with `after` becomes a task that `depends_on` the task for that earlier need, and waits until it reports back.
7. **Records the dispatch, every task and every open question** in L1, then returns them all to the orchestrator in one `context.completed` event. Tasks are marked `ready` or `waiting`. The context layer decides **what** must be done; the orchestrator decides **when** each task is sent, and holds a waiting task until the tasks it depends on are final.

**Output:** a `dispatch` record listing every task and open question for the case, and one `agent_task` per task, returned to the orchestrator in `context.completed`.

In this case, five open needs across four topics: four become tasks for three agents, and one becomes an open question:

| Topic | Member quote | Open need | Agent | Runs |
| --- | --- | --- | --- | --- |
| T4 | "DLP-482 is only about file uploads, not pasted prompts" | `system_state` (DLP-482) | `live_system_verifier` | Now |
| T7 | "Does your engine also cover the new Copilot Workspace plugin?" | `unknown_term` (Copilot Workspace plugin) | `external_research` | Now |
| T7 | "Is Copilot Workspace tracked in DLP-517?" | `system_state` (DLP-517), `after` T7-n1 | `live_system_verifier` | After the research task reports back |
| T9 | "As we agreed last quarter, logging is fine for internal tools" | `prior_decision` (last quarter) | `precedent` | Now |
| T11 | "Do we block or only warn for contractors?" | `confirmation` | None: open question for the reviewer | At review, after consolidation |

The `dispatch` record lists every task with **what triggered it, what it must find out, and why that agent**. A reader can see from the dispatch alone which statement in the case caused which agent to run. Nothing in it is new wording from the Brain: the label is the topic's name for people, the quote and inputs are copied from the item, and `why` is filled from the need's description in L6.

| Field (per task) | Notes |
| --- | --- |
| `task_id`, `topic_id`, `need_id` | Which task, for which topic and which need |
| `topic_label` | The topic's name for people. Not evidence |
| `triggered_by` | The item that raised the need: `item_id`, `part_id` and its exact `quote` |
| `need` | What information is missing |
| `inputs` | The copied values the agent works on, such as a ticket ID or a term |
| `why` | Filled from the need's description in L6, plus any conflict or dependency on the topic |
| `agent` | The agent the directory names for this need |
| `evidence_part_ids` | The parts the task carries as evidence or context |
| `depends_on`, `status` | Tasks it waits for; `ready` (the orchestrator can send it now) or `waiting` (it holds it until every task in `depends_on` is final) |

```json
{
  "dispatch_id": "dsp-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "created_at": "2026-10-15T09:16:41Z",
  "tasks": [
    { "task_id": "task-RC-2026-0142-live-0001",
      "topic_id": "T4", "need_id": "T4-n1", "topic_label": "DLP-482 scope",
      "triggered_by": { "item_id": "w08-i03", "part_id": "part_a91f03be_e1_0014",
                        "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)" },
      "need": "system_state",
      "inputs": { "entity_id": "DLP-482" },
      "why": "Names DLP-482, a record in a live system whose current state decides whether the statement is right. Two members disagree about it: w08-i03 and w11-i02.",
      "agent": "live_system_verifier",
      "evidence_part_ids": ["part_a91f03be_e1_0014", "part_77ad31f0_e1_0094", "part_4be1c09d_e1_0047", "part_4be1c09d_e1_0048"],
      "depends_on": [], "status": "ready" },
    { "task_id": "task-RC-2026-0142-research-0001",
      "topic_id": "T7", "need_id": "T7-n1", "topic_label": "Copilot Workspace plugin",
      "triggered_by": { "item_id": "w03-i04", "part_id": "part_4be1c09d_e1_0101",
                        "quote": "Does your engine also cover the new Copilot Workspace plugin?" },
      "need": "unknown_term",
      "inputs": { "term": "Copilot Workspace plugin" },
      "why": "Uses 'Copilot Workspace plugin', which is not in the case's known terms, so its meaning here is unclear.",
      "agent": "external_research",
      "evidence_part_ids": ["part_4be1c09d_e1_0101"],
      "depends_on": [], "status": "ready" },
    { "task_id": "task-RC-2026-0142-live-0002",
      "topic_id": "T7", "need_id": "T7-n2", "topic_label": "Copilot Workspace plugin",
      "triggered_by": { "item_id": "w03-i09", "part_id": "part_4be1c09d_e1_0122",
                        "quote": "Is Copilot Workspace tracked in DLP-517?" },
      "need": "system_state",
      "inputs": { "entity_id": "DLP-517" },
      "why": "Names DLP-517, a record in a live system whose current state decides whether the statement is right. Waits for T7-n1, because the term must be understood before the ticket can be checked.",
      "agent": "live_system_verifier",
      "evidence_part_ids": ["part_4be1c09d_e1_0122", "part_4be1c09d_e1_0101"],
      "depends_on": ["task-RC-2026-0142-research-0001"], "status": "waiting" },
    { "task_id": "task-RC-2026-0142-past-0001",
      "topic_id": "T9", "need_id": "T9-n1", "topic_label": "Logging for internal tools",
      "triggered_by": { "item_id": "w02-i03", "part_id": "part_4be1c09d_e1_0063",
                        "quote": "As we agreed last quarter, logging is fine for internal tools" },
      "need": "prior_decision",
      "inputs": { "reference": "last quarter" },
      "why": "Refers to something decided before ('last quarter') that must be found and checked.",
      "agent": "precedent",
      "evidence_part_ids": ["part_4be1c09d_e1_0063"],
      "depends_on": [], "status": "ready" }
  ],
  "open_questions": [
    { "question_id": "T11-n1", "topic_id": "T11", "topic_label": "Contractors: block or warn",
      "triggered_by": { "item_id": "w04-i02", "part_id": "part_4be1c09d_e1_0158", "quote": "Do we block or only warn for contractors?" },
      "why": "Only a person can decide it: scope, priority, or a security choice." }
  ],
  "summary": { "tasks": 4, "topics": 4, "agents": ["live_system_verifier", "external_research", "precedent"], "ready": 3, "waiting": 1, "open_questions": 1 }
}
```

Every `agent_task` has the same fields:

| Field | Notes |
| --- | --- |
| `task_id`, `topic_id`, `dispatch_id` | |
| `depends_on` | Task IDs that must report back before the orchestrator sends this one; empty for most tasks |
| `need`, `agent` | From the directory |
| `inputs` | The copied values plus `question`, filled from the template |
| `evidence[]` | `part_id`, `role` (`evidence` or `context`) and the part's `llm_content`, exactly as ingested |
| `more_evidence` | Count and IDs of member parts not included |
| `policies[]` | The policies in scope for the task, full text from the registry: `policy_id`, `version`, `kind`, `title`, `statement`, `check` |
| `tools`, `budget` | From the directory: what the agent may use, and how much evidence it may receive |
| `reply_schema` | The format the agent must answer in: one verdict per evidence part |

One of the four tasks in full, for T4:

```json
{
  "task_id": "task-RC-2026-0142-live-0001",
  "dispatch_id": "dsp-RC-2026-0142-01",
  "topic_id": "T4",
  "depends_on": [],
  "need": "system_state",
  "agent": "live_system_verifier",
  "inputs": {
    "entity_id": "DLP-482",
    "question": "Check DLP-482. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related."
  },
  "evidence": [
    { "part_id": "part_a91f03be_e1_0014", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_a91f03be_e1_0014\" kind=\"text\" source=\"prd_v0.3.md\" at=\"Scope > Enforcement, line 14\">\nBlock uploads of source code to GenAI tools (tracked in DLP-482).\n</part>" } ] },
    { "part_id": "part_77ad31f0_e1_0094", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_77ad31f0_e1_0094\" kind=\"text\" source=\"slack_proj-genai-dlp.json\" at=\"C04PROJGENAI/1697358200.000700\">\nFYI DLP-482 is only about file uploads, not pasted prompts.\n</part>" } ] },
    { "part_id": "part_4be1c09d_e1_0047", "role": "context",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0047\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:15:55.000-00:16:01.900\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nAnd the blocking you showed, is that tracked somewhere?\n</part>" } ] },
    { "part_id": "part_4be1c09d_e1_0048", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0048\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:16:02.100-00:16:04.800\" speaker=\"SPEAKER_1 (proposed: pt_2b81d4, Northwind Cyber, internal, Director of Product)\">\nIs that covered under DLP-482? I'll check.\n</part>" } ] }
  ],
  "more_evidence": { "count": 9, "part_ids": ["part_77ad31f0_e1_0031", "part_4be1c09d_e1_0177", "…"] },
  "policies": [
    { "policy_id": "POL-SEC-017", "version": "4", "kind": "security", "title": "Restricted data and unapproved AI services",
      "statement": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient.",
      "check": { "type": "text" } }
  ],
  "tools": ["live_system.read", "case.search"],
  "budget": { "max_evidence_parts": 4 },
  "reply_schema": "reqagent.agent.verdicts/1.0"
}
```

The other three tasks have the same shape. Only `need`, `agent`, `inputs`, `evidence`, `tools` and `depends_on` differ:

| Task | `inputs` |
| --- | --- |
| T7 → `external_research` | `{ "term": "Copilot Workspace plugin", "question": "What does 'Copilot Workspace plugin' mean in this case? Answer only from sources you cite." }` |
| T9 → `precedent` | `{ "reference": "last quarter", "question": "Find the earlier decision this statement refers to, and say whether it matches the evidence statements." }` |
| T7 (second need) → `live_system_verifier` | `{ "entity_id": "DLP-517", "question": "Check DLP-517. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related." }` |

## 4. Memory specs

### L1 case

Durable case memory for the life of the case.

**Inputs (writes):**

| Write | From | Record |
| --- | --- | --- |
| `put_case` | C1 | Case record: `case_id`, `status`, `created_from`, `classification`, `metadata`, `packages[]`, `l6_version` |
| `put_parts` | C1 | Parts exactly as ingested, plus `package_id` and `index: { keyword, vector, index_version }` |
| `put_brief` | C2 | The case brief |
| `put_topics` | C2 (seeded), C5 | Topics as in C5, and their items |
| `put_task` | C6 | `task_id`, `topic_id`, `need`, `agent`, `evidence part_ids`, `status`, `attempts`, `sent_at` |

**Outputs (reads):**

| Read | Used by | Returns |
| --- | --- | --- |
| `get_case` | C2 | The case record |
| `get_parts(ids)` or `get_parts(file, from, to)` | C3, C6 | Parts with their `llm_content` |
| `search(query, k)` | C6, and agents through `case.search` | Best-matching parts, never quarantined ones |
| `get_brief`, `get_topics` | C3, C5, C6 | The brief; the topics |

```json
{ "op": "get_parts", "case_id": "RC-2026-0142", "part_ids": ["part_a91f03be_e1_0014"] }
```

```json
{ "parts": [ { "part_id": "part_a91f03be_e1_0014", "kind": "text", "source": "prd_v0.3.md",
               "text": "Block uploads of source code to GenAI tools (tracked in DLP-482).",
               "llm_content": [ { "type": "text", "text": "<part id=\"part_a91f03be_e1_0014\" kind=\"text\" source=\"prd_v0.3.md\" at=\"Scope > Enforcement, line 14\">\nBlock uploads of source code to GenAI tools (tracked in DLP-482).\n</part>" } ] } ] }
```

### L0 working memory

The Brain's scratch space while the case is being read. It is checkpointed so a crash resumes where it stopped, and cleared when C5's topics are saved.

**Inputs:** the window plan from C3; each window's checked items from C4.

**Outputs:** the window plan to C4; all items to C5; progress to the operator.

```json
{
  "case_id": "RC-2026-0142",
  "stage": "pass_1",
  "windows": { "total": 15, "done": 12, "failed": 0 },
  "items": { "count": 118, "dropped_by_checks": 2 },
  "checkpoint_at": "2026-10-15T09:15:20Z"
}
```

### L6 procedural

Configuration written by people and loaded at start. It is never written by this path, and it must exist before the first case. The agent directory holds one definition per agent ([multi-agent layer spec](multi-agent-layer-spec.md), section 3); C6 reads a view of it keyed by need, one entry per need, as shown below.

**Input:** a release bundle with a version.

**Outputs:**

| Output | Used by | Example |
| --- | --- | --- |
| Playbook | C2, C3 | `calls_to_brd_erd@1.0.0`: file reading order, window size |
| Brief size limit | C2 | Maximum size of the case brief |
| Glossary | C2 | `genai_dlp@1.0.0`: the product area's terms and their meanings |
| Filler and signal rules | C3 | `filler.audio_check`, `jira_key` = `[A-Z]+-[0-9]+`, `as_we_agreed` |
| Kinds and need catalogue | C4, C5 | As in C4's input |
| Agent directory | C6 | Below |

```json
{
  "need": "system_state",
  "handled_by": "live_system_verifier",
  "copied_inputs": ["entity_id"],
  "question_template": "Check {entity_id}. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related.",
  "evidence_limits": { "max_parts": 4 },
  "tools": ["live_system.read", "case.search"]
}
```

Glossary entry, read by C2 by `product_area`:

```json
{
  "glossary": "genai_dlp@1.0.0",
  "product_area": "GenAI DLP",
  "terms": [
    { "term": "DLP", "meaning": "Data loss prevention: stopping sensitive data from leaving the company" },
    { "term": "GenAI tool", "meaning": "A generative AI service that employees use, such as a chat assistant" },
    { "term": "source code upload", "meaning": "Sending a file or snippet of source code to an outside service" },
    { "term": "block", "meaning": "Stop the action and tell the user" },
    { "term": "warn", "meaning": "Allow the action after showing a warning" },
    { "term": "Jira", "meaning": "The internal ticket system; keys look like DLP-482" }
  ]
}
```

### Past data (L2), read only

On this path it is only read, by C2, by exact keys. Searching it for similar requirements is the Precedent Agent's job, and writing it belongs to the later update spec.

**Input:**

```json
{ "account_id": "crm-acc-00731", "participant_ids": ["pt_51c0e9", "pt_2b81d4"], "product_area": "GenAI DLP" }
```

**Output** on the first case for this account:

```json
{ "previous_cases": [], "approved_requirements": [], "decisions": [], "open_questions": [], "known_terms": [], "participant_profiles": [] }
```

On a later case the same lists are filled with approved records, each citing its source part IDs, and C2 copies them into the brief's `history` and `known_terms.from_history`.

## 5. Settings in L6

These values shape the flow. They live in L6, so they can change without changing any box.

| Setting | Used by | What it controls |
| --- | --- | --- |
| Brief size limit | C2 | How much history the case brief keeps |
| Window size and context overlap | C3 | How much of a file the Brain sees at once, and how much of the previous window it sees again |
| Confidence threshold | C4 | Below it, an item gets the need `unknown_term` or `confirmation` instead of no need, so uncertainty always reaches an agent or a person |
| Evidence limits per need | C6 | How many evidence parts a task carries |

## 6. First run: what goes in, what comes out

The first case the system ever sees. Nothing has been learned yet: no past cases, no terms approved in earlier cases, no topics to carry over.

The layer's input has **the same format as on every run**, and so does its output. This section writes both out in full for the first case:

- §6.1: what goes into the layer.
- §6.2: what it returns to the orchestrator for the multi-agent layer.
- §6.3: how the empty memory changes what happens in between.

### 6.1 Input to the context layer on the first run

The layer receives one message, `context.run`, from the orchestrator. It reads three things through it, and reads its own memories, which are empty except for L6.

| # | Input | Where it comes from | First run |
| --- | --- | --- | --- |
| 1 | `context.run`, carrying the `package.ingested` event | Orchestrator, which received the event from the ingestion layer | Same as every run |
| 2 | `manifest.json` | Read by C1 at the event's `manifest_key` | Same as every run |
| 3 | One record per accepted file, with its parts | Read by C1 at each file's `record_key` | Same as every run |
| 4 | L6 release bundle | Context layer's own memory | **Filled**: written by people before go-live |
| 5 | Past data lookup | Past data (L2) | **Empty** |
| 6 | Existing case in L1 | Context layer's own memory | **Not found** |

**1. `context.run`, with its full envelope.** This is the only message the layer receives. The orchestrator wraps the ingestion layer's `package.ingested` event in it unchanged. No content is copied into it; it only points to the manifest.

```json
{
  "schema": "reqagent.orch.context_run/1.0",
  "message_id": "msg-d3a90b51",
  "trace_id": "tr-4f1c2a9e",
  "package_id": "pkg-2026-10-15-0007",
  "case_id": "RC-2026-0142",
  "produced_by": "orchestrator@1.0.0",
  "produced_at": "2026-10-15T09:14:03Z",
  "body": {
    "command": "context.run",
    "run_id": "run-RC-2026-0142-01",
    "case_id": "RC-2026-0142",
    "event": {
      "event": "package.ingested",
      "case_id": "RC-2026-0142",
      "package_id": "pkg-2026-10-15-0007",
      "status": "partial",
      "manifest_key": "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/manifest.json",
      "occurred_at": "2026-10-15T09:14:02Z"
    },
    "deadline": "2026-10-15T10:14:02Z"
  }
}
```

**2. The manifest.** C1 reads it first. The header's `metadata` is what C2 builds the brief from, because on the first run nothing else is known about the account or the people.

```json
{
  "package_id": "pkg-2026-10-15-0007",
  "case_id": "RC-2026-0142",
  "status": "partial",
  "header": {
    "source": "upload", "submitted_by": "u-1042", "submitted_at": "2026-10-15T09:12:44Z",
    "consent": { "recording_consent": true, "external_model_allowed": true },
    "classification": "internal",
    "model_policy": "external_allowed",
    "metadata": {
      "account": { "account_id": "crm-acc-00731", "company": "Globex", "industry": "Financial services", "region": "EMEA" },
      "case_type": "customer_requirements",
      "product_area": "GenAI DLP",
      "participants": [
        { "participant_id": "pt_51c0e9", "name": "<PERSON:p_51c0e9>", "email": "<EMAIL:e_19bd04>",
          "org": "Globex", "side": "customer", "role": "CISO", "source": "calendar" },
        { "participant_id": "pt_2b81d4", "name": "<PERSON:p_2b81d4>", "email": "<EMAIL:e_7c2e10>",
          "org": "Northwind Cyber", "side": "internal", "role": "Director of Product", "source": "calendar" }
      ],
      "meetings": [
        { "meeting_id": "mtg-2026-10-14-globex", "file": "call_globex_2026-10-14.mp3",
          "series_id": "series-globex-genai-dlp", "sequence": 1,
          "title": "Globex x Northwind: GenAI DLP requirements", "scheduled_at": "2026-10-14T16:00:00Z",
          "platform": "zoom", "participant_ids": ["pt_51c0e9", "pt_2b81d4"] }
      ]
    }
  },
  "counts": { "accepted": 5, "quarantined": 0, "rejected": 1, "incomplete_coverage": 0 },
  "files": [
    { "artifact_id": "sha256:a91f…03be", "file_name": "prd_v0.3.md", "status": "accepted",
      "coverage_complete": true, "record_key": "parts/sha256-a91f…03be.json" },
    { "artifact_id": "sha256:5c2d…e7a4", "file_name": "CP-17_v4.pdf", "status": "accepted",
      "coverage_complete": true, "record_key": "parts/sha256-5c2d…e7a4.json" },
    { "artifact_id": "sha256:4be1…c09d", "file_name": "call_globex_2026-10-14.mp3", "status": "accepted",
      "coverage_complete": true, "record_key": "parts/sha256-4be1…c09d.json" },
    { "artifact_id": "sha256:d03e…18f2", "file_name": "mockup_policy_editor.png", "status": "accepted",
      "coverage_complete": true, "record_key": "parts/sha256-d03e…18f2.json" },
    { "artifact_id": "sha256:77ad…31f0", "file_name": "slack_proj-genai-dlp.json", "status": "accepted",
      "coverage_complete": true, "record_key": "parts/sha256-77ad…31f0.json" },
    { "artifact_id": "sha256:e620…9b11", "file_name": "pricing_calc.xlsm", "status": "rejected",
      "reason": "unsafe_content" }
  ],
  "storage": "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/",
  "ingested_at": "2026-10-15T09:14:02Z",
  "pipeline_version": "ingest-1.0.0"
}
```

**3. The file records.** There is one per accepted file, holding all of that file's parts: 756 parts across the five files. These are the parts of the call recording that the example follows. Each part's `llm_content` is built from these fields as described in the ingestion spec, and is shown in full in the output in §6.2.

```json
{
  "artifact_id": "sha256:4be1…c09d",
  "file_name": "call_globex_2026-10-14.mp3",
  "status": "accepted",
  "coverage": { "unit": "seconds", "expected": 2384, "covered": 2361, "unexplained_gaps": 0, "complete": true },
  "parts": [
    { "part_id": "part_4be1c09d_e1_0047", "kind": "audio_clip",
      "text": "And the blocking you showed, is that tracked somewhere?",
      "locator": { "start": "00:15:55.000", "end": "00:16:01.900" },
      "speaker": { "label": "SPEAKER_2", "proposed_participant": "pt_51c0e9", "side": "customer", "role": "CISO", "confidence": 0.64, "status": "proposed" },
      "flags": [] },
    { "part_id": "part_4be1c09d_e1_0048", "kind": "audio_clip",
      "text": "Is that covered under DLP-482? I'll check.",
      "locator": { "start": "00:16:02.100", "end": "00:16:04.800" },
      "speaker": { "label": "SPEAKER_1", "proposed_participant": "pt_2b81d4", "side": "internal", "role": "Director of Product", "confidence": 0.71, "status": "proposed" },
      "flags": [] },
    { "part_id": "part_4be1c09d_e1_0063", "kind": "audio_clip",
      "text": "As we agreed last quarter, logging is fine for internal tools.",
      "locator": { "start": "00:25:31.000", "end": "00:25:35.600" },
      "speaker": { "label": "SPEAKER_1", "proposed_participant": "pt_2b81d4", "side": "internal", "role": "Director of Product", "confidence": 0.71, "status": "proposed" },
      "flags": [] },
    { "part_id": "part_4be1c09d_e1_0101", "kind": "audio_clip",
      "text": "Does your engine also cover the new Copilot Workspace plugin?",
      "locator": { "start": "00:33:02.000", "end": "00:33:06.500" },
      "speaker": { "label": "SPEAKER_2", "proposed_participant": "pt_51c0e9", "side": "customer", "role": "CISO", "confidence": 0.64, "status": "proposed" },
      "flags": [] },
    { "part_id": "part_4be1c09d_e1_0122", "kind": "audio_clip",
      "text": "Is Copilot Workspace tracked in DLP-517?",
      "locator": { "start": "00:35:18.200", "end": "00:35:21.900" },
      "speaker": { "label": "SPEAKER_2", "proposed_participant": "pt_51c0e9", "side": "customer", "role": "CISO", "confidence": 0.64, "status": "proposed" },
      "flags": [] },
    { "part_id": "part_4be1c09d_e1_0158", "kind": "audio_clip",
      "text": "Do we block or only warn for contractors?",
      "locator": { "start": "00:38:40.000", "end": "00:38:43.700" },
      "speaker": { "label": "SPEAKER_2", "proposed_participant": "pt_51c0e9", "side": "customer", "role": "CISO", "confidence": 0.64, "status": "proposed" },
      "flags": [] }
  ]
}
```

The PRD and Slack records have the same shape. Their example parts are `part_a91f03be_e1_0014` ("Block uploads of source code to GenAI tools (tracked in DLP-482).") and `part_77ad31f0_e1_0094` ("FYI DLP-482 is only about file uploads, not pasted prompts."). The quarantined Slack part `part_77ad31f0_e1_0118` arrives with only its stub in `llm_content`.

**4. The L6 release bundle.** This is the only memory that is filled on the first run. Its glossary and directory are shown in §4.

```json
{
  "l6_version": "2026.11.0",
  "released_by": "u-0007",
  "released_at": "2026-11-01T10:00:00Z",
  "playbook": "calls_to_brd_erd@1.0.0",
  "kinds": ["need", "constraint", "decision", "commitment", "question", "context", "noise"],
  "need_catalogue": "needs@1.0.0",
  "glossaries": ["genai_dlp@1.0.0"],
  "signal_rules": ["jira_key", "as_we_agreed", "not_in_known_terms"],
  "filler_rules": ["filler.audio_check", "filler.signature", "filler.legal_footer"],
  "agent_directory": "directory@1.0.0",
  "settings": { "brief_max_items": 40, "window_max_parts": 50, "window_context_parts": 5, "confidence_threshold": 0.6 }
}
```

**5. Past data, read by exact keys.** It returns empty lists.

```json
{ "account_id": "crm-acc-00731", "participant_ids": ["pt_51c0e9", "pt_2b81d4"], "product_area": "GenAI DLP" }
```

```json
{ "previous_cases": [], "approved_requirements": [], "decisions": [], "open_questions": [], "known_terms": [], "participant_profiles": [] }
```

**6. L1, asked whether the case exists.** It is not found, so C1 creates it.

```json
{ "op": "get_case", "case_id": "RC-2026-0142" }
```

```json
{ "found": false }
```

### 6.2 Output to the orchestrator on the first run

The layer returns **one dispatch record and one `agent_task` per open need that an agent handles** to the orchestrator. Needs only a person can answer are listed in the dispatch as `open_questions`. Both go together in one `context.completed` event ([architecture overview](architecture-overview.md), section 4.2). They are shown below as separate messages so that each can be seen in full. The orchestrator sends the `ready` tasks to their agents at once, and holds a `waiting` task until the tasks it depends on are final. On the first run that means:

| # | Message | When the orchestrator sends it on |
| --- | --- | --- |
| 1 | `dispatch` for the case | Once, before the tasks |
| 2 | `agent_task` T4 → `live_system_verifier` | Now |
| 3 | `agent_task` T7 → `external_research` | Now |
| 4 | `agent_task` T9 → `precedent` | Now |
| 5 | `agent_task` T7 → `live_system_verifier` (DLP-517) | When task 3 reports back |
| — | Open question T11-n1, inside the dispatch | Not sent to anyone now. It goes to the reviewer with the draft, after consolidation |

Each is wrapped in the same envelope, and the `trace_id` stays the one from ingestion, so the whole run shows as one trace.

**1. The dispatch.** One line per task, giving what triggered it, what it must find out, and why that agent.

```json
{
  "schema": "reqagent.context.dispatch/1.0",
  "message_id": "msg-5b0e7d13",
  "trace_id": "tr-4f1c2a9e",
  "package_id": "pkg-2026-10-15-0007",
  "case_id": "RC-2026-0142",
  "produced_by": "task_builder@1.0.0",
  "produced_at": "2026-10-15T09:16:41Z",
  "body": {
    "dispatch_id": "dsp-RC-2026-0142-01",
    "case_id": "RC-2026-0142",
    "first_run": true,
    "l6_version": "2026.11.0",
    "tasks": [
      { "task_id": "task-RC-2026-0142-live-0001", "topic_id": "T4", "need_id": "T4-n1", "topic_label": "DLP-482 scope",
        "triggered_by": { "item_id": "w08-i03", "part_id": "part_a91f03be_e1_0014", "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)" },
        "need": "system_state", "inputs": { "entity_id": "DLP-482" },
        "why": "Names DLP-482, a record in a live system whose current state decides whether the statement is right. Two members disagree about it: w08-i03 and w11-i02.",
        "agent": "live_system_verifier", "depends_on": [], "status": "ready" },
      { "task_id": "task-RC-2026-0142-research-0001", "topic_id": "T7", "need_id": "T7-n1", "topic_label": "Copilot Workspace plugin",
        "triggered_by": { "item_id": "w03-i04", "part_id": "part_4be1c09d_e1_0101", "quote": "Does your engine also cover the new Copilot Workspace plugin?" },
        "need": "unknown_term", "inputs": { "term": "Copilot Workspace plugin" },
        "why": "Uses 'Copilot Workspace plugin', which is not in the brief's known terms (the L6 glossary plus terms approved in earlier cases), so its meaning here is unclear.",
        "agent": "external_research", "depends_on": [], "status": "ready" },
      { "task_id": "task-RC-2026-0142-live-0002", "topic_id": "T7", "need_id": "T7-n2", "topic_label": "Copilot Workspace plugin",
        "triggered_by": { "item_id": "w03-i09", "part_id": "part_4be1c09d_e1_0122", "quote": "Is Copilot Workspace tracked in DLP-517?" },
        "need": "system_state", "inputs": { "entity_id": "DLP-517" },
        "why": "Names DLP-517, a record in a live system whose current state decides whether the statement is right. Waits for T7-n1, because the term must be understood before the ticket can be checked.",
        "agent": "live_system_verifier", "depends_on": ["task-RC-2026-0142-research-0001"], "status": "waiting" },
      { "task_id": "task-RC-2026-0142-past-0001", "topic_id": "T9", "need_id": "T9-n1", "topic_label": "Logging for internal tools",
        "triggered_by": { "item_id": "w02-i03", "part_id": "part_4be1c09d_e1_0063", "quote": "As we agreed last quarter, logging is fine for internal tools" },
        "need": "prior_decision", "inputs": { "reference": "last quarter" },
        "why": "Refers to something decided before ('last quarter') that must be found and checked.",
        "agent": "precedent", "depends_on": [], "status": "ready" }
    ],
    "open_questions": [
      { "question_id": "T11-n1", "topic_id": "T11", "topic_label": "Contractors: block or warn",
        "triggered_by": { "item_id": "w04-i02", "part_id": "part_4be1c09d_e1_0158", "quote": "Do we block or only warn for contractors?" },
        "why": "Only a person can decide it: scope, priority, or a security choice." }
    ],
    "summary": { "tasks": 4, "topics": 4, "agents": ["live_system_verifier", "external_research", "precedent"], "ready": 3, "waiting": 1, "open_questions": 1 }
  }
}
```

`first_run` tells the orchestrator and the agents that past data was empty when the case was read. An agent's "not found" is then expected, not an error.

**2. `agent_task` T4 → `live_system_verifier`**, with its envelope. The other tasks use the same envelope with their own `message_id`; only their `body` is shown below.

```json
{
  "schema": "reqagent.context.agent_task/1.0",
  "message_id": "msg-5b0e7d14",
  "trace_id": "tr-4f1c2a9e",
  "package_id": "pkg-2026-10-15-0007",
  "case_id": "RC-2026-0142",
  "produced_by": "task_builder@1.0.0",
  "produced_at": "2026-10-15T09:16:41Z",
  "body": {
    "task_id": "task-RC-2026-0142-live-0001",
    "dispatch_id": "dsp-RC-2026-0142-01",
    "topic_id": "T4",
    "depends_on": [],
    "need": "system_state",
    "agent": "live_system_verifier",
    "inputs": {
      "entity_id": "DLP-482",
      "question": "Check DLP-482. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related."
    },
    "evidence": [
      { "part_id": "part_a91f03be_e1_0014", "role": "evidence",
        "llm_content": [ { "type": "text", "text": "<part id=\"part_a91f03be_e1_0014\" kind=\"text\" source=\"prd_v0.3.md\" at=\"Scope > Enforcement, line 14\">\nBlock uploads of source code to GenAI tools (tracked in DLP-482).\n</part>" } ] },
      { "part_id": "part_77ad31f0_e1_0094", "role": "evidence",
        "llm_content": [ { "type": "text", "text": "<part id=\"part_77ad31f0_e1_0094\" kind=\"text\" source=\"slack_proj-genai-dlp.json\" at=\"C04PROJGENAI/1697358200.000700\">\nFYI DLP-482 is only about file uploads, not pasted prompts.\n</part>" } ] },
      { "part_id": "part_4be1c09d_e1_0047", "role": "context",
        "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0047\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:15:55.000-00:16:01.900\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nAnd the blocking you showed, is that tracked somewhere?\n</part>" } ] },
      { "part_id": "part_4be1c09d_e1_0048", "role": "evidence",
        "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0048\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:16:02.100-00:16:04.800\" speaker=\"SPEAKER_1 (proposed: pt_2b81d4, Northwind Cyber, internal, Director of Product)\">\nIs that covered under DLP-482? I'll check.\n</part>" } ] }
    ],
    "more_evidence": { "count": 9, "part_ids": ["part_77ad31f0_e1_0031", "part_4be1c09d_e1_0177", "…"] },
    "policies": [
      { "policy_id": "POL-SEC-017", "version": "4", "kind": "security", "title": "Restricted data and unapproved AI services",
        "statement": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient.",
        "check": { "type": "text" } }
    ],
    "tools": ["live_system.read", "case.search"],
    "budget": { "max_evidence_parts": 4 },
    "reply_schema": "reqagent.agent.verdicts/1.0"
  }
}
```

**3. `agent_task` T7 → `external_research`** (body)

```json
{
  "task_id": "task-RC-2026-0142-research-0001",
  "dispatch_id": "dsp-RC-2026-0142-01",
  "topic_id": "T7",
  "depends_on": [],
  "need": "unknown_term",
  "agent": "external_research",
  "inputs": {
    "term": "Copilot Workspace plugin",
    "question": "What does 'Copilot Workspace plugin' mean in this case? Answer only from sources you cite."
  },
  "evidence": [
    { "part_id": "part_4be1c09d_e1_0101", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0101\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:33:02.000-00:33:06.500\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nDoes your engine also cover the new Copilot Workspace plugin?\n</part>" } ] }
  ],
  "more_evidence": { "count": 0, "part_ids": [] },
  "policies": [],
  "tools": ["public_sources.search", "public_sources.fetch", "case.search"],
  "budget": { "max_evidence_parts": 2 },
  "reply_schema": "reqagent.agent.term_meaning/1.0"
}
```

**4. `agent_task` T9 → `precedent`** (body)

```json
{
  "task_id": "task-RC-2026-0142-past-0001",
  "dispatch_id": "dsp-RC-2026-0142-01",
  "topic_id": "T9",
  "depends_on": [],
  "need": "prior_decision",
  "agent": "precedent",
  "inputs": {
    "reference": "last quarter",
    "question": "Find the earlier decision this statement refers to, and say whether it matches the evidence statements."
  },
  "evidence": [
    { "part_id": "part_4be1c09d_e1_0063", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0063\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:25:31.000-00:25:35.600\" speaker=\"SPEAKER_1 (proposed: pt_2b81d4, Northwind Cyber, internal, Director of Product)\">\nAs we agreed last quarter, logging is fine for internal tools.\n</part>" } ] }
  ],
  "more_evidence": { "count": 0, "part_ids": [] },
  "tools": ["past_data.search", "case.search"],
  "budget": { "max_evidence_parts": 3 },
  "reply_schema": "reqagent.agent.verdicts/1.0"
}
```

**5. `agent_task` T7 → `live_system_verifier` for DLP-517** (body). This task is built now and marked `waiting`. The orchestrator holds it, and sends it unchanged when the research task reports back.

```json
{
  "task_id": "task-RC-2026-0142-live-0002",
  "dispatch_id": "dsp-RC-2026-0142-01",
  "topic_id": "T7",
  "depends_on": ["task-RC-2026-0142-research-0001"],
  "need": "system_state",
  "agent": "live_system_verifier",
  "inputs": {
    "entity_id": "DLP-517",
    "question": "Check DLP-517. For each evidence statement, say whether the live record supports it, contradicts it, does not address it, or is not related."
  },
  "evidence": [
    { "part_id": "part_4be1c09d_e1_0122", "role": "evidence",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0122\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:35:18.200-00:35:21.900\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nIs Copilot Workspace tracked in DLP-517?\n</part>" } ] },
    { "part_id": "part_4be1c09d_e1_0101", "role": "context",
      "llm_content": [ { "type": "text", "text": "<part id=\"part_4be1c09d_e1_0101\" kind=\"audio_clip\" source=\"call_globex_2026-10-14.mp3\" at=\"00:33:02.000-00:33:06.500\" speaker=\"SPEAKER_2 (proposed: pt_51c0e9, Globex, customer, CISO)\">\nDoes your engine also cover the new Copilot Workspace plugin?\n</part>" } ] }
  ],
  "more_evidence": { "count": 0, "part_ids": [] },
  "policies": [],
  "tools": ["live_system.read", "case.search"],
  "budget": { "max_evidence_parts": 4 },
  "reply_schema": "reqagent.agent.verdicts/1.0"
}
```

**What is different from a later run.** The format is the same. What differs is which tasks appear, and what the agents will find:

| | First run | A later case for the same account |
| --- | --- | --- |
| `dispatch.first_run` | `true` | `false` |
| `unknown_term` tasks | One for every term outside the glossary | Only for terms not approved in earlier cases. If "Copilot Workspace plugin" was approved before, T7-n1 is not created and T7-n2 is sent at once |
| `precedent` tasks | Sent; the result is `not_found` with its search record, and consolidation shows the gap in the draft for the reviewer | Sent; the agent may find the earlier decision |
| Topics carried over | None | Open questions from earlier cases come back as topics, and can raise tasks of their own |

### 6.3 Between input and output: how the empty memory changes things

| Box | On the first run |
| --- | --- |
| C1 Case loader | `get_case` returns not found, so a new case is created and all 756 parts are written to L1 |
| C2 Warm-up | The brief is built from the metadata alone. `known_terms.from_glossary` comes from L6; `from_history`, `history` and `seeded_topics` are empty |
| C3 Prepare | Windows, duplicates and filler are the same as on any run. More `unknown_term` signals, because only the glossary's terms count as known |
| C4 Brain pass 1 | Classifies from the need catalogue, the signals and the brief. No examples from past cases (table below) |
| C5 Brain pass 2 | Every topic is built from this case; none is `carried_over` |
| C6 Task builder | Same directory and same routing as on every run |

How C4 classifies the example statements on the first run:

| Item | Quote | What decided it | `need` | `inputs` |
| --- | --- | --- | --- | --- |
| w01-i06 | "is that tracked somewhere?" | Names nothing to check. The next part says what it means | `null` | `{}` |
| w01-i07 | "Is that covered under DLP-482?" | Signal DLP-482, plus the `system_state` description | `system_state` | `{ "entity_id": "DLP-482" }` |
| w08-i03 | "Block uploads of source code to GenAI tools (tracked in DLP-482)" | Signal DLP-482. "GenAI tool" is in the glossary, so it is not an unknown term | `system_state` | `{ "entity_id": "DLP-482" }` |
| w03-i04 | "Does your engine also cover the new Copilot Workspace plugin?" | Signal `unknown_term`, and no history that explains it | `unknown_term` | `{ "term": "Copilot Workspace plugin" }` |
| w02-i03 | "As we agreed last quarter, logging is fine for internal tools" | Signal `past_reference`, plus the `prior_decision` description. Nothing in the case records the decision | `prior_decision` | `{ "reference": "last quarter" }` |
| w04-i02 | "Do we block or only warn for contractors?" | A security choice only a person can make. "block" and "warn" are in the glossary, so the problem isn't the words | `confirmation` | `{}` |

The code checks are the same as on every run. An empty memory doesn't loosen any check.

**Memory after the first run:**

| Memory | State |
| --- | --- |
| L1 case | The case record, 756 parts, the brief, 4 topics, the dispatch, 4 tasks and 1 open question |
| L0 working memory | Cleared |
| Past data (L2) | Still empty. It is filled only when people approve results (update spec) |
| L6 procedural | Unchanged |

From the second case on, past data fills the brief's `history` and `known_terms.from_history`, open questions become seeded topics, and fewer terms count as unknown. Nothing else in the flow changes.

## 7. Revision round: `context.revise`

When the reviewer rejects a draft with comments, the feedback goes to the **orchestrator**, not to the Brain. The orchestrator builds a revision plan from the type of each feedback point ([architecture overview](architecture-overview.md), section 4.8). Most feedback never reaches the context layer: an answer, an edit or a removal goes straight to consolidation, and a "check again" re-runs an agent task. **The context layer is started only for feedback that needs the case to be re-read**, and only for the topics that feedback concerns.

### 7.1 Input

`context.revise` from the orchestrator, one per revision plan action of type `revise_context`.

| Field | Notes |
| --- | --- |
| `command` | Always `context.revise` |
| `run_id`, `case_id`, `round` | A new run for the round |
| `revision_id`, `action_id` | The revision plan and the action this command carries out |
| `feedback_ids`, `feedback_key` | The feedback points to consider, and where the review record is stored |
| `scope` | `topic_ids` (existing topics the feedback concerns, from the requirement's provenance) and `req_ids`. `new_topic: true` when the feedback adds something the draft doesn't have |

```json
{
  "command": "context.revise",
  "run_id": "run-RC-2026-0142-03",
  "case_id": "RC-2026-0142",
  "round": 3,
  "revision_id": "rvp-RC-2026-0142-r3",
  "action_id": "a1",
  "feedback_ids": ["fb-r2-01"],
  "feedback_key": "case/RC-2026-0142/reviews/rev-RC-2026-0142-r2.json",
  "scope": { "topic_ids": ["T4"], "req_ids": ["FR-04"], "new_topic": false },
  "task_ids_in_use": ["task-RC-2026-0142-live-0001", "task-RC-2026-0142-live-0002", "task-RC-2026-0142-live-0003",
                      "task-RC-2026-0142-past-0001", "task-RC-2026-0142-research-0001"]
}
```

`task_ids_in_use` lists every task ID the case already uses, the orchestrator's re-runs included (round 2 re-ran `live-0002` as `live-0003`), so a new task never reuses one; here the new live task becomes `live-0004`. The context layer learns these IDs only from this command, never from the orchestrator's records.

In the example, the round 2 reviewer wrote, with type `missing_or_wrong` on FR-04: *"FR-04 only covers the browser. The customer said the desktop app too. Check whether DLP-482 includes it."*

### 7.2 What each box does in a revision round

| Box | In a revision round |
| --- | --- |
| C1 | Reads the feedback points named in `feedback_ids`. Turns each into a part of kind `review_comment`, with the feedback ID as its part ID (such as `fb-r2-01`). These are the only parts not created by ingestion, and the only part kind not in the ingestion spec's list. Each has the reviewer's role as its speaker and the review as its source. Runs them through the same buffer checks as ingested content (the Guardrails Service) before anything else sees them |
| C2 | Skipped. The brief already exists; only `round` is updated |
| C3 | Builds windows from the feedback parts plus the member parts of the topics in `scope`. Nothing outside the scope is read |
| C4 | The Brain extracts items from the feedback parts, as from any part. A feedback item has the reviewer as its source |
| C5 | The Brain organises the new items **only into the topics in `scope`**, or into a new topic when `new_topic` is true. It may reopen those topics and add needs to them. It can't change any other topic: code drops any change outside the scope |
| C6 | Builds tasks only for the new or reopened needs in scope, with their policies. Results from earlier rounds outside the scope are reused, not redone |

### 7.3 Checks in a revision round

| Check | If it fails |
| --- | --- |
| Every feedback point in `feedback_ids` produced at least one item, or is listed in `no_action` with a reason | Call retried once, then the feedback point is returned to the orchestrator as `not_addressed`, and the reviewer sees it in the next review |
| Every topic changed is in `scope` (or is the new topic) | Change dropped and logged |
| Every task built belongs to a topic in `scope` | Task dropped and logged |

### 7.4 Output

`context.completed`, as in a first pass, with `round` and only the new tasks. In the example, the Brain reads the feedback item *"Check whether DLP-482 includes it"* with T4's members, reopens T4, and raises `system_state` for DLP-482 again. The new task carries the desktop-app question:

```json
{
  "event": "context.completed",
  "run_id": "run-RC-2026-0142-03",
  "case_id": "RC-2026-0142",
  "round": 3,
  "revision_id": "rvp-RC-2026-0142-r3",
  "action_id": "a1",
  "dispatch": {
    "dispatch_id": "dsp-RC-2026-0142-03",
    "tasks": [
      { "task_id": "task-RC-2026-0142-live-0004", "topic_id": "T4", "need_id": "T4-n2", "agent": "live_system_verifier",
        "triggered_by": { "item_id": "r3-i01", "part_id": "fb-r2-01", "quote": "Check whether DLP-482 includes it." },
        "depends_on": [], "status": "ready" }
    ],
    "open_questions": [],
    "reopened_topics": ["T4"],
    "no_action": [],
    "summary": { "tasks": 1, "topics": 1, "ready": 1, "waiting": 0, "open_questions": 0 }
  },
  "agent_tasks": ["…one agent_task body…"]
}
```
