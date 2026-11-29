# Consolidation Layer: Input and Output Spec

*Draft, 2026-11-29. Part of the four-layer view: Ingestion plane → Context layer → Multi-agent layer → **Consolidation layer**. Every hand-off between layers goes through the orchestrator ([architecture overview](architecture-overview.md)). Follows the [multi-agent layer spec](multi-agent-layer-spec.md).*

The consolidation layer turns the case's topics and the agents' results into the **BRD** and the **ERD**, with a checked **rationale** for every requirement. It runs the **Critics + Guardrails + PII** stage of the original sketch (critics, the Policy Agent, the Guardrails check), and writes the **review pack** the reviewer reads. It runs once per round, and once more to finalise a closed case.

| Section | What it answers |
| --- | --- |
| 1. The layer | What comes in, what goes out, the rules |
| 2. Boxes and flow | The eleven components, the stores it reads and writes |
| 3. Box specs, round 1 | Every component's input and output, for case RC-2026-0142, round 1 |
| 4. Guardrails hold | What happens when the Guardrails check finds a stopping class |
| 5. Revision rounds | Round 2: applying typed feedback, accounting for every point |
| 6. Closing a case | `consolidation.finalize` |
| 7. Identity and permissions | The layer's identity, roles, and which component uses which permission |
| 8. Limits | Model calls, loops, deadlines |
| 9. Evaluation | How the layer is measured before and after a change |
| 10–12 | Failures, observability, open decisions |

## 1. The layer as a whole

| | Spec |
| --- | --- |
| Input | `consolidation.run` from the orchestrator (once per round, when every task is closed); `consolidation.resume` (after a Guardrails hold); `consolidation.finalize` (when the reviewer closes the case) |
| Output | `consolidation.completed` (the BRD and the ERD, each as canonical JSON with Markdown and PDF renditions that explain every requirement; the provenance index, the review pack, usage); `consolidation.held` (a stopping Guardrails class was found); `consolidation.failed` |
| Writes | Outputs, the provenance index and the review pack, in the case store. **Never** past data, the policy registry, L6, or the document repository: the Publisher publishes each version after `consolidation.completed` (architecture overview, section 4.11) |
| Rule | Every requirement rests on a checked rationale (architecture overview, section 3.1). Nothing in the BRD or ERD may be stated without a step that supports it. What isn't known is written as an open item, never filled in |

**Rules:**

| Rule | Why |
| --- | --- |
| A requirement is drafted only from a topic's member quotes, the agents' results, the policies, and reviewer decisions. Every fact in it comes through a rationale step with a source | The BRD and ERD can't contain anything the case doesn't support |
| Values nobody stated stay empty and become open items. The ERD's `estimate` is never filled by a model | An estimate or a priority made up by a model would look like a commitment |
| Requirements that rest on a failed task are marked **unverified**, with the reason | Gaps are visible, not hidden |
| A policy mismatch is **marked "Does not match policy"**, not blocked | Agreed decision |
| Only stopping Guardrails classes (personal data, insider information, and the others in the architecture overview, section 5.5) stop the draft | Everything else goes to the reviewer |
| All text that will be shown in a channel is escaped by code | Model-written text can't inject links or mentions into Slack or email |
| In a revision round, only requirements touched by feedback or by re-run results are re-drafted and re-checked | Each round costs only what changed |

## 2. Boxes and flow

![Consolidation layer: the orchestrator sends consolidation.run, consolidation.resume or consolidation.finalize. K1 Intake, K2 Requirement drafter (model step, structured, one call per topic), K3 Rationale and value checks (rebuild once on failure), K4 Feedback accounting (rounds 2+), K5 Critics (re-draft once when fixable), K6 Policy Agent, K7 Guardrails check. On pass: K9 Document builder, K10 Provenance and review pack, K11 Completion, then consolidation.completed. On a stopping class: K8 Hold sends consolidation.held, and after resume goes back to K2](img/consolidation-flow.png)

*Diagram source: [img/consolidation-flow.mmd](img/consolidation-flow.mmd).*

| Box | Kind | Input | Output |
| --- | --- | --- | --- |
| K1 Intake | Rule | `consolidation.run` (or `resume`, `finalize`) | The consolidation context: topics, items, open questions, task results, policies, previous outputs, feedback |
| K2 Requirement drafter | Model step, `structured` reasoning, one call per topic | One topic with its members, results, policies, decisions | Draft requirements with rationale |
| K3 Rationale and value checks | Rule | Draft requirements, their sources | Checked requirements; rebuilt once, then marked unverified |
| K4 Feedback accounting | Rule, rounds 2+ | Checked requirements, feedback points | `feedback_resolution`: every point addressed or not, with how or why |
| K5 Critics | Rule checks, then a model step (`structured`) | All requirements, topics, open questions | Critic findings; fixable ones go back to K2 once |
| K6 Policy Agent | Agent ([multi-agent layer spec](multi-agent-layer-spec.md), section 7) | Requirements, the case's policy index | Policy results and marks |
| K7 Guardrails check | Service call (the Guardrails Service), then rule | Every text field of every requirement and of the review pack | Pass, or findings by class |
| K8 Hold | Rule | Stopping findings | `consolidation.held`; then, on `consolidation.resume`, re-draft or record |
| K9 Document builder | Rule | Checked requirements, open items | The BRD and the ERD, versioned, each as canonical JSON plus Markdown and PDF, with a *Why* for every requirement |
| K10 Provenance and review pack | Rule | Requirements, rationales, marks, critic notes, feedback resolution | The provenance index and the review pack |
| K11 Completion | Rule | Keys, usage | `consolidation.completed` |

**What the layer reads and writes:**

| Store | Read | Write |
| --- | --- | --- |
| L1 case | Topics, items, open questions, parts (for quotes), the brief's four facts | Nothing |
| Task results | Every closed task's result document, and its stored reasoning | Nothing |
| Review records | Feedback points of the previous review (rounds 2+) | Nothing |
| Policy registry | Through the Policy Agent only | Nothing |
| Case outputs | Previous versions (rounds 2+) | BRD, ERD, provenance index, review pack, reasoning of its own model steps |
| Past data, L6, archive | Nothing | Nothing |

## 3. Box specs, round 1

The example is case RC-2026-0142, round 1. The context layer produced four topics. T4, T7 and T9 had agent tasks; T11 is an open question. All four tasks are closed: three answered, and the Precedent Agent's `not_found`.

### K1 Intake

**Input:** `consolidation.run`, as in the architecture overview, step 6.

```json
{
  "command": "consolidation.run",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "run_ids": [
    "run-RC-2026-0142-01"
  ],
  "dispatch_ids": [
    "dsp-RC-2026-0142-01"
  ],
  "tasks": [
    {
      "task_id": "task-RC-2026-0142-live-0001",
      "status": "answered",
      "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0001.json"
    },
    {
      "task_id": "task-RC-2026-0142-research-0001",
      "status": "answered",
      "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-research-0001.json"
    },
    {
      "task_id": "task-RC-2026-0142-live-0002",
      "status": "answered",
      "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0002.json"
    },
    {
      "task_id": "task-RC-2026-0142-past-0001",
      "status": "not_found",
      "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-past-0001.json"
    }
  ],
  "failed_tasks": [],
  "open_questions": [
    "T11-n1"
  ],
  "round": 1,
  "feedback_key": null,
  "outputs": [
    "brd",
    "erd"
  ]
}
```

**Checks:** every task listed is closed; every `result_key` exists; the round is the case record's round; no other consolidation is running for the case (one per round, architecture overview, section 4.6). A failed check ends with `consolidation.failed`, reason `internal_error`.

**What it does:** reads the topics (with their member items and quotes), the open questions, every result document, the case brief's four facts, and in rounds 2+ the previous outputs and the feedback. It groups results by topic, using each task's `topic_id`.

**Output:** the consolidation context. Topics are shown with their key fields; results with what the drafter uses.

```json
{
  "case_id": "RC-2026-0142",
  "round": 1,
  "case_facts": {
    "account_id": "crm-acc-00731",
    "company": "Globex",
    "product_area": "GenAI DLP",
    "case_date": "2026-10-15"
  },
  "topics": [
    {
      "topic_id": "T4",
      "label": "DLP-482 scope",
      "members": [
        {
          "item_id": "w01-i02",
          "part_id": "part_4be1c09d_e1_0042",
          "quote": "For us blocking is a must, logging is not enough."
        },
        {
          "item_id": "w01-i06",
          "part_id": "part_4be1c09d_e1_0047",
          "quote": "is that tracked somewhere?"
        },
        {
          "item_id": "w01-i07",
          "part_id": "part_4be1c09d_e1_0048",
          "quote": "Is that covered under DLP-482?"
        },
        {
          "item_id": "w08-i03",
          "part_id": "part_a91f03be_e1_0014",
          "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)"
        },
        {
          "item_id": "w11-i02",
          "part_id": "part_77ad31f0_e1_0094",
          "quote": "DLP-482 is only about file uploads, not pasted prompts"
        }
      ],
      "task_results": [
        "task-RC-2026-0142-live-0001"
      ]
    },
    {
      "topic_id": "T7",
      "label": "Copilot Workspace plugin",
      "members": [
        {
          "item_id": "w03-i04",
          "part_id": "part_4be1c09d_e1_0101",
          "quote": "Does your engine also cover the new Copilot Workspace plugin?"
        },
        {
          "item_id": "w03-i09",
          "part_id": "part_4be1c09d_e1_0122",
          "quote": "Is Copilot Workspace tracked in DLP-517?"
        }
      ],
      "task_results": [
        "task-RC-2026-0142-research-0001",
        "task-RC-2026-0142-live-0002"
      ]
    },
    {
      "topic_id": "T9",
      "label": "Logging for internal tools",
      "members": [
        {
          "item_id": "w02-i03",
          "part_id": "part_4be1c09d_e1_0063",
          "quote": "As we agreed last quarter, logging is fine for internal tools"
        }
      ],
      "task_results": [
        "task-RC-2026-0142-past-0001"
      ]
    },
    {
      "topic_id": "T11",
      "label": "Contractors: block or warn",
      "members": [
        {
          "item_id": "w04-i02",
          "part_id": "part_4be1c09d_e1_0158",
          "quote": "Do we block or only warn for contractors?"
        }
      ],
      "open_question": "T11-n1"
    }
  ],
  "results": {
    "task-RC-2026-0142-live-0001": {
      "status": "answered",
      "summary_verdict": "consistent",
      "sources": [
        {
          "source_id": "src-1",
          "quote": "Block file uploads containing source code to unsanctioned GenAI tools"
        },
        {
          "source_id": "src-2",
          "quote": "Out of scope: text pasted into prompts."
        }
      ]
    },
    "task-RC-2026-0142-research-0001": {
      "status": "answered",
      "meaning": "A plugin that lets a coding assistant work across a whole code repository from the developer's editor.",
      "sources": [
        {
          "source_id": "src-1-b3",
          "quote": "sends repository content to the assistant service"
        }
      ]
    },
    "task-RC-2026-0142-live-0002": {
      "status": "answered",
      "summary_verdict": "consistent",
      "record_summary": {
        "entity_id": "DLP-517",
        "status": "Open",
        "title": "Evaluate blocking for coding-assistant plugins"
      },
      "sources": [
        {
          "source_id": "src-1",
          "quote": "Evaluate blocking for coding-assistant plugins"
        }
      ]
    },
    "task-RC-2026-0142-past-0001": {
      "status": "not_found",
      "summary_verdict": "no_record"
    }
  },
  "policy_index": [
    {
      "policy_id": "POL-SEC-017",
      "version": "4",
      "kind": "security",
      "title": "Restricted data and unapproved AI services"
    },
    {
      "policy_id": "POL-COM-004",
      "version": "3",
      "kind": "commercial",
      "title": "Maximum discount"
    }
  ],
  "previous_outputs": null,
  "feedback": []
}
```

The DLP-517 record (`task-RC-2026-0142-live-0002`) is an example value; its full result follows the Live System Verifier's format.

### K2 Requirement drafter

A model step ([multi-agent layer spec](multi-agent-layer-spec.md), section 4.3), template `requirement_draft@1.1.0`, reasoning mode `structured` (800 tokens), **one call per topic** that has results. Topics that are only open questions are not drafted; they go to the review as open questions.

**Input** for T4: the topic, its results with their sources, the policies in scope, any reviewer decisions about it (none in round 1), and the requirement types.

```json
{
  "prompt": "requirement_draft@1.1.0",
  "topic": {
    "topic_id": "T4",
    "label": "DLP-482 scope",
    "members": [
      {
        "item_id": "w01-i02",
        "part_id": "part_4be1c09d_e1_0042",
        "quote": "For us blocking is a must, logging is not enough."
      },
      {
        "item_id": "w01-i06",
        "part_id": "part_4be1c09d_e1_0047",
        "quote": "is that tracked somewhere?"
      },
      {
        "item_id": "w01-i07",
        "part_id": "part_4be1c09d_e1_0048",
        "quote": "Is that covered under DLP-482?"
      },
      {
        "item_id": "w08-i03",
        "part_id": "part_a91f03be_e1_0014",
        "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)"
      },
      {
        "item_id": "w11-i02",
        "part_id": "part_77ad31f0_e1_0094",
        "quote": "DLP-482 is only about file uploads, not pasted prompts"
      }
    ],
    "task_results": [
      "task-RC-2026-0142-live-0001"
    ]
  },
  "results": {
    "task-RC-2026-0142-live-0001": {
      "status": "answered",
      "summary_verdict": "consistent",
      "sources": [
        {
          "source_id": "src-1",
          "quote": "Block file uploads containing source code to unsanctioned GenAI tools"
        },
        {
          "source_id": "src-2",
          "quote": "Out of scope: text pasted into prompts."
        }
      ]
    }
  },
  "policies": [
    {
      "policy_id": "POL-SEC-017",
      "version": "4",
      "kind": "security",
      "title": "Restricted data and unapproved AI services",
      "statement": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient.",
      "check": {
        "type": "text"
      }
    }
  ],
  "decisions": [],
  "requirement_types": [
    "business_need",
    "functional",
    "non_functional",
    "constraint"
  ],
  "fields_allowed": [
    "enforcement_mode",
    "channel",
    "user_group",
    "tracked_in",
    "discount_percent"
  ]
}
```

**What it does:** first sorts the topic's statements. A **requirement** is something the solution must do, show or satisfy: one testable sentence ("The solution shall …"), with statements that ask for the same behaviour merged. A statement that only frames the work is returned as a **context note** instead (`context_notes`: `section` scope, out_of_scope, constraint, dependency or background; its `part_id`; the item's words in `quote`, which code checks are copied word for word from one of the topic's items). For each requirement it gives the statement, a short title, the BRD and ERD fields it can support from sources, structured fields (for the rule-type policy checks), one to three acceptance criteria, and the rationale (architecture overview, section 3.1). `acceptance_source` says where the criteria come from: `stated` when a source states the expected behaviour, `proposed` when they are drawn from the requirement's own evidence (the ERD marks them "proposed from the evidence, to confirm with the requirement owner"). It leaves `estimate` empty, and sets `criticality` only when a source states it ("a must"), otherwise empty. The BRD lists the context notes in their own sections (Background, Scope, Out of scope, Constraints, Dependencies) before the requirements, each with its evidence reference.

*Since template 1.1.0. The model is shown the evidence trail as `evidence_trail` and each requirement's `reasoning_steps` as `evidence_notes`; the code keeps the names used in this spec (see `gateways/evidence_trail.py`).*

**Output** for T4, checked by M4 (reasoning refs, quotes, links):

```json
{
  "reasoning": {
    "steps": [
      {
        "n": 1,
        "thought": "The PRD says \"Block uploads of source code to GenAI tools (tracked in DLP-482)\".",
        "refs": [
          "part_a91f03be_e1_0014"
        ]
      },
      {
        "n": 2,
        "thought": "The ticket title matches: \"Block file uploads containing source code to unsanctioned GenAI tools\".",
        "refs": [
          "task-RC-2026-0142-live-0001:src-1"
        ]
      },
      {
        "n": 3,
        "thought": "The ticket excludes pasted prompts: \"Out of scope: text pasted into prompts.\"",
        "refs": [
          "task-RC-2026-0142-live-0001:src-2"
        ]
      },
      {
        "n": 4,
        "thought": "The CISO says \"blocking is a must\", so both routes need blocking, and the criticality is high.",
        "refs": [
          "part_4be1c09d_e1_0042"
        ]
      },
      {
        "n": 5,
        "thought": "POL-SEC-017 requires blocking restricted data, which covers the pasted-prompt route the ticket leaves out. That is a second, separate requirement.",
        "refs": [
          "POL-SEC-017",
          "task-RC-2026-0142-live-0001:src-2"
        ]
      },
      {
        "n": 6,
        "thought": "The question \"Is that covered under DLP-482?\" is answered by the ticket; it adds no requirement.",
        "refs": [
          "part_4be1c09d_e1_0048"
        ]
      }
    ],
    "conclusion": "Two requirements: FR-02 (uploads, DLP-482) and FR-04 (pasted restricted data, not covered)."
  },
  "requirements": [
    {
      "req_id": "FR-02",
      "topic_ids": [
        "T4"
      ],
      "type": "functional",
      "statement": "Block uploads of source code to GenAI tools from managed browsers.",
      "fields": {
        "enforcement_mode": "block",
        "channel": "browser_upload",
        "tracked_in": "DLP-482"
      },
      "audience": "Globex security team",
      "goal": "Stop source code leaving through uploads to GenAI tools.",
      "criticality": "high",
      "acceptance_criteria": [
        "When a user uploads a file containing source code to an unsanctioned GenAI tool from a managed browser, the upload is blocked."
      ],
      "estimate": null,
      "rationale": [
        {
          "n": 1,
          "type": "evidence",
          "text": "The PRD asks to block uploads of source code, tracked in DLP-482.",
          "source": {
            "part_id": "part_a91f03be_e1_0014",
            "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)"
          }
        },
        {
          "n": 2,
          "type": "evidence",
          "text": "The customer's CISO requires blocking, not logging.",
          "source": {
            "part_id": "part_4be1c09d_e1_0042",
            "quote": "For us blocking is a must, logging is not enough."
          }
        },
        {
          "n": 3,
          "type": "finding",
          "text": "DLP-482 covers file uploads of source code to GenAI tools.",
          "source": {
            "task_id": "task-RC-2026-0142-live-0001",
            "source_id": "src-1",
            "quote": "Block file uploads containing source code to unsanctioned GenAI tools"
          }
        },
        {
          "n": 4,
          "type": "inference",
          "text": "Blocking uploads of source code is required and already tracked in DLP-482; criticality is high because the customer calls blocking a must.",
          "from": [
            1,
            2,
            3
          ]
        }
      ],
      "reasoning_steps": [
        1,
        2,
        4
      ]
    },
    {
      "req_id": "FR-04",
      "topic_ids": [
        "T4"
      ],
      "type": "functional",
      "statement": "Block Restricted-class data pasted into unsanctioned GenAI apps.",
      "fields": {
        "enforcement_mode": "block",
        "channel": "browser"
      },
      "audience": "Globex security team",
      "goal": "Stop restricted data leaving through prompts typed or pasted into GenAI tools.",
      "criticality": "high",
      "acceptance_criteria": [
        "When a user pastes Restricted-class data into an unsanctioned GenAI app, the paste is blocked."
      ],
      "estimate": null,
      "rationale": [
        {
          "n": 1,
          "type": "evidence",
          "text": "The customer's CISO requires blocking, not logging.",
          "source": {
            "part_id": "part_4be1c09d_e1_0042",
            "quote": "For us blocking is a must, logging is not enough."
          }
        },
        {
          "n": 2,
          "type": "finding",
          "text": "The existing ticket DLP-482 leaves pasted prompts out.",
          "source": {
            "task_id": "task-RC-2026-0142-live-0001",
            "source_id": "src-2",
            "quote": "Out of scope: text pasted into prompts."
          }
        },
        {
          "n": 3,
          "type": "policy",
          "text": "Policy requires restricted data to be blocked from unapproved AI services.",
          "source": {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "quote": "Restricted data must be blocked from reaching unapproved AI services."
          }
        },
        {
          "n": 4,
          "type": "inference",
          "text": "Both the customer and the policy require blocking, and DLP-482 doesn't cover pasted prompts, so pasted restricted data needs its own blocking requirement.",
          "from": [
            1,
            2,
            3
          ]
        }
      ],
      "reasoning_steps": [
        3,
        4,
        5
      ]
    }
  ],
  "reasoning_ref": "case/RC-2026-0142/consolidation/round-1/reasoning/K2-T4.json"
}
```

The other topics are drafted the same way, one call each:

```json
{
  "T9": {
    "requirements": [
      {
        "req_id": "FR-07",
        "topic_ids": [
          "T9"
        ],
        "type": "functional",
        "statement": "Uploads of source code from internal tools are logged, not blocked.",
        "fields": {
          "enforcement_mode": "log_only",
          "channel": "internal_tools"
        },
        "audience": "Northwind product team",
        "goal": "Keep internal tools usable while recording their uploads.",
        "criticality": null,
        "acceptance_criteria": [],
        "estimate": null,
        "rationale": [
          {
            "n": 1,
            "type": "evidence",
            "text": "Northwind's Director of Product says logging is fine for internal tools, as agreed last quarter.",
            "source": {
              "part_id": "part_4be1c09d_e1_0063",
              "quote": "As we agreed last quarter, logging is fine for internal tools"
            }
          },
          {
            "n": 2,
            "type": "finding",
            "text": "No earlier decision about this was found in past data.",
            "source": {
              "task_id": "task-RC-2026-0142-past-0001",
              "source_id": "search_record",
              "quote": "no_record"
            }
          },
          {
            "n": 3,
            "type": "inference",
            "text": "The requirement follows the statement, but the agreement it refers to is not confirmed.",
            "from": [
              1,
              2
            ]
          }
        ],
        "reasoning_steps": [
          1,
          2
        ]
      }
    ],
    "reasoning_ref": "case/RC-2026-0142/consolidation/round-1/reasoning/K2-T9.json"
  },
  "T7": {
    "requirements": [
      {
        "req_id": "FR-09",
        "topic_ids": [
          "T7"
        ],
        "type": "functional",
        "statement": "Cover the Copilot Workspace plugin as a route for source code to leave, tracked in DLP-517.",
        "fields": {
          "channel": "coding_assistant_plugin",
          "tracked_in": "DLP-517"
        },
        "audience": "Globex security team",
        "goal": "Stop source code leaving through a coding-assistant plugin that sends repository content out.",
        "criticality": null,
        "acceptance_criteria": [],
        "estimate": null,
        "rationale": [
          {
            "n": 1,
            "type": "evidence",
            "text": "The customer asks whether the engine covers the Copilot Workspace plugin.",
            "source": {
              "part_id": "part_4be1c09d_e1_0101",
              "quote": "Does your engine also cover the new Copilot Workspace plugin?"
            }
          },
          {
            "n": 2,
            "type": "finding",
            "text": "The plugin sends repository content to the assistant service.",
            "source": {
              "task_id": "task-RC-2026-0142-research-0001",
              "source_id": "src-1-b3",
              "quote": "sends repository content to the assistant service"
            }
          },
          {
            "n": 3,
            "type": "finding",
            "text": "DLP-517 is open, to evaluate blocking for coding-assistant plugins.",
            "source": {
              "task_id": "task-RC-2026-0142-live-0002",
              "source_id": "src-1",
              "quote": "Evaluate blocking for coding-assistant plugins"
            }
          },
          {
            "n": 4,
            "type": "inference",
            "text": "The plugin is a route for source code to leave, and the work is tracked in DLP-517.",
            "from": [
              1,
              2,
              3
            ]
          }
        ],
        "reasoning_steps": [
          1,
          2,
          3
        ]
      }
    ],
    "reasoning_ref": "case/RC-2026-0142/consolidation/round-1/reasoning/K2-T7.json"
  }
}
```

In FR-07's step 2, the source is the Precedent Agent's search record: "no record" is a finding too.

### K3 Rationale and value checks

Code checks on every drafted requirement, as fixed in the architecture overview, section 3.1.

**Input:** the drafted requirements and every source their steps cite (parts, result documents, policies, feedback).

| Check | Rule |
| --- | --- |
| `sources_verbatim` | Every `evidence`, `finding`, `policy` and `decision` step's quote occurs word for word in its source |
| `inference_cites_earlier_steps` | Every `inference` names earlier steps in `from` |
| `no_new_facts_in_inference` | An `inference` contains no ticket ID, number, system or product name that isn't in the steps it names |
| `statement_values_in_steps` | Every ID, number and named system in the statement and `fields` appears in a step |
| `rests_on_evidence_or_decision` | At least one `evidence` or `decision` step; not only hidden or metadata parts |
| `no_made_up_values` | `estimate` is empty; `criticality` is empty unless a step's quote states it |
| `failed_task_marks_unverified` | A step citing a failed task makes the requirement `unverified` |

**Output:**

```json
{
  "checked": [
    {
      "req_id": "FR-02",
      "passed": true
    },
    {
      "req_id": "FR-04",
      "passed": true
    },
    {
      "req_id": "FR-07",
      "passed": true
    },
    {
      "req_id": "FR-09",
      "passed": true
    }
  ],
  "rebuilt": [],
  "unverified": [],
  "dropped_steps": []
}
```

A requirement that fails is sent back to K2 once with the failed checks listed (one more model call for that topic). If it fails again, it keeps only its passing steps and is marked `unverified`, with the failed checks as the reason.

### K4 Feedback accounting

Runs in rounds 2 and later (section 5). In round 1 there is no feedback: output `{ "feedback_resolution": [] }`.

### K5 Critics

Checks the quality of the requirements as a set. First **rule checks** (code), then **one model step** (`critic_review@1.0.0`, reasoning `structured`, 1,500 tokens) for what code can't judge.

**Input:** all checked requirements, the topics, the open questions.

| Check | Kind | Finds |
| --- | --- | --- |
| `vague_terms` | Rule | Words from a list in L6 ("fast", "user-friendly", "etc.", "as needed") |
| `acceptance_criteria_present` | Rule | Functional requirements with no acceptance criteria |
| `every_topic_covered` | Rule | A topic with neither a requirement nor an open question |
| `duplicate_ids_or_fields` | Rule | Two requirements with the same `tracked_in` and `channel` |
| `unconfirmed_basis` | Model | A requirement resting on a claim that a finding didn't confirm |
| `conflicting_requirements` | Model | Two requirements that can't both be met |
| `ambiguity` | Model | A statement two engineers would read differently |

**Output:**

```json
{
  "rule_findings": [
    {
      "finding_id": "cr-r1-01",
      "check": "acceptance_criteria_present",
      "req_id": "FR-07",
      "severity": "minor",
      "fixable": true
    },
    {
      "finding_id": "cr-r1-02",
      "check": "acceptance_criteria_present",
      "req_id": "FR-09",
      "severity": "minor",
      "fixable": true
    }
  ],
  "model_findings": [
    {
      "finding_id": "cr-r1-03",
      "check": "unconfirmed_basis",
      "req_id": "FR-07",
      "severity": "major",
      "fixable": false,
      "note": "FR-07 rests on \"As we agreed last quarter\", but no earlier decision was found.",
      "reasoning_steps": [
        1,
        2
      ]
    },
    {
      "finding_id": "cr-r1-04",
      "check": "conflicting_requirements",
      "req_ids": [
        "FR-02",
        "FR-07"
      ],
      "severity": "major",
      "fixable": false,
      "note": "FR-02 blocks uploads of source code; FR-07 only logs uploads of source code from internal tools. They conflict if internal tools are among the GenAI tools FR-02 covers.",
      "reasoning_steps": [
        3
      ]
    }
  ],
  "reasoning": {
    "steps": [
      {
        "n": 1,
        "thought": "FR-07's evidence is \"As we agreed last quarter, logging is fine for internal tools\".",
        "refs": [
          "FR-07"
        ]
      },
      {
        "n": 2,
        "thought": "Its finding step says no earlier decision was found, so the agreement is unconfirmed.",
        "refs": [
          "FR-07"
        ]
      },
      {
        "n": 3,
        "thought": "FR-02 says \"Block uploads of source code to GenAI tools from managed browsers.\" and FR-07 says uploads from internal tools are \"logged, not blocked\". If an internal tool sends to a GenAI tool, both apply.",
        "refs": [
          "FR-02",
          "FR-07"
        ]
      }
    ],
    "conclusion": "Two major findings for the reviewer; FR-07 and FR-09 need acceptance criteria."
  },
  "reasoning_ref": "case/RC-2026-0142/consolidation/round-1/reasoning/K5.json"
}
```

**Fixable** findings go back to K2 **once**, for the requirements concerned, with the findings listed. Here K2 adds acceptance criteria to FR-07 and FR-09 only where a source states the behaviour: FR-09 gets one from the customer's question; FR-07 has no source stating expected behaviour, so it stays empty and the finding stays. **Findings that are not fixable** go to the review pack as critic notes. Critics never block.

After the fix pass:

```json
{
  "fixed": [
    {
      "finding_id": "cr-r1-02",
      "req_id": "FR-09",
      "acceptance_criteria": [
        "When the Copilot Workspace plugin sends repository content containing source code to the assistant service, the transfer is blocked."
      ]
    }
  ],
  "not_fixed": [
    {
      "finding_id": "cr-r1-01",
      "req_id": "FR-07",
      "reason": "No source states the expected behaviour."
    }
  ],
  "critic_notes": [
    "cr-r1-01",
    "cr-r1-03",
    "cr-r1-04"
  ]
}
```

### K6 Policy Agent

The Policy Agent ([multi-agent layer spec](multi-agent-layer-spec.md), section 7) runs on the requirements. The consolidation layer starts it, holds its deadline (10 minutes) and limits, and adds its usage to the layer's usage.

**Input:** the requirements with their `fields`, and the case's policy index. **Output:** as in the multi-agent spec, section 7: FR-04 `matches_policy`; FR-07 `does_not_match_policy` against POL-SEC-017, marked "Does not match policy"; POL-COM-004 `not_applicable` to all (no `discount_percent` field).

FR-02 and FR-09 are checked too:

```json
{
  "results": [
    {
      "req_id": "FR-02",
      "policy_id": "POL-SEC-017",
      "version": "4",
      "result": "matches_policy",
      "checked_by": "agent"
    },
    {
      "req_id": "FR-09",
      "policy_id": "POL-SEC-017",
      "version": "4",
      "result": "matches_policy",
      "checked_by": "agent"
    }
  ],
  "policy_flags": [
    {
      "req_id": "FR-07",
      "policy_id": "POL-SEC-017",
      "mark": "Does not match policy",
      "reason": "Internal tools can carry restricted data, and the requirement only logs it."
    }
  ]
}
```

### K7 Guardrails check

Every text field of every requirement, and every text that will go into the review pack, is sent to the Guardrails Service as a buffer, like ingested content. Findings are sorted into **stopping classes** and **others** (architecture overview, section 5.5). Then code escapes every text for the channels it will be shown in.

**Input:**

```json
{
  "call": "guardrails.check",
  "texts": [
    {
      "text_id": "FR-02.statement",
      "text": "Block uploads of source code to GenAI tools from managed browsers."
    },
    {
      "text_id": "FR-04.statement",
      "text": "Block Restricted-class data pasted into unsanctioned GenAI apps."
    },
    {
      "text_id": "FR-07.statement",
      "text": "Uploads of source code from internal tools are logged, not blocked."
    },
    {
      "text_id": "FR-09.statement",
      "text": "Cover the Copilot Workspace plugin as a route for source code to leave, tracked in DLP-517."
    },
    {
      "text_id": "…",
      "text": "…every other field and rationale text…"
    }
  ],
  "stopping_classes": [
    "personal_data",
    "insider_information",
    "secrets",
    "injected_content"
  ],
  "case_classification": "internal",
  "audience": "customer_facing_brd"
}
```

**Output** in round 1:

```json
{
  "verdict": "pass",
  "stopping_findings": [],
  "other_findings": [],
  "escaped_for": [
    "slack",
    "email"
  ]
}
```

`insider_information` is judged against the **audience**: the BRD is customer-facing, so internal-only details in it are a stopping finding, while the same detail in the ERD (for engineering) is not. A stopping finding goes to K8 (section 4).

### K9 Document builder

Builds the BRD and the ERD. **No model writes text here.** Every sentence in the documents comes from a checked requirement or its rationale, so the explanation a reader sees is exactly what K3 checked.

Each document is produced in **three formats** from one source:

| Format | What it is for | How it is made |
| --- | --- | --- |
| **JSON** (canonical) | The system's record: what review, approval, past data and the archive use. Machine-readable, versioned | Built from the checked requirements |
| **Markdown** | Human-readable and portable: read in a browser, a code host, a wiki or a chat tool, diffed between versions | Rendered from the JSON by a fixed template |
| **PDF** | Presenting, sharing and signing off: fixed layout, page numbers | Rendered from the Markdown by a fixed template |

The Markdown and PDF never contain anything the JSON doesn't. Each carries the **SHA-256 of the canonical JSON** in its header, so a reader can check that a PDF belongs to a given version.

**What every document explains:**

| Section | What it says | Where it comes from |
| --- | --- | --- |
| Header | Case, document, version, status (`draft`, `approved`, `closed_not_approved`), round, date, content hash; for an approved version, who approved it and when | Case record, review record |
| How to read this document | What the marks mean, and that every *Why* is built only from the listed evidence | Fixed template text |
| Summary | Counts: requirements by criticality, open questions, marks, pending estimates; the sources used | Computed from the JSON |
| Each requirement | The statement and its fields; **Why**: the rationale steps as numbered reasons, each with its citation, ending with the conclusion; **Checks**: verification and policy results; **Marks**, if any | The requirement and its rationale |
| Decisions made in review | Each reviewer decision, with the comment and how it was applied (rounds 2+) | Feedback resolution |
| Open items | Open questions, unverified requirements, critic notes, pending estimates | Review pack |
| Evidence and sources | Every citation: what it is, where (file and position, ticket and field, policy and version, page), when it was read, and the exact quote | Rationale sources |

**Rendering rules:**

| Rule | Why |
| --- | --- |
| People are shown by organisation and role ("Globex CISO"), never by name. Speaker attribution that wasn't confirmed says so | Personal data stays out of portable documents; unconfirmed attribution isn't presented as fact |
| Quotes are shown exactly as in the source, in quotation marks | The reader sees the evidence, not a paraphrase |
| Citations link to the case's source viewer, which checks the reader's access | A forwarded document doesn't open the sources to anyone who has it |
| Markdown is plain: no raw HTML, every text escaped | Rendered text can't carry scripts or hidden content |
| A draft or closed version carries its status in the header and, in the PDF, a watermark on every page | A draft is never mistaken for an approved document |
| Files: `case/<case_id>/outputs/<doc>_v<version>.<json|md|pdf>`, for example `brd_v1.md`; the document ID inside is `brd-RC-2026-0142-v1` | Versions sort and can't be confused |

#### Canonical JSON

The BRD, version 1 (round 1), with all four requirements:

```json
{
  "doc": "brd",
  "doc_id": "brd-RC-2026-0142-v1",
  "case_id": "RC-2026-0142",
  "title": "GenAI DLP for Globex",
  "version": 1,
  "round": 1,
  "status": "draft",
  "generated_at": "2026-10-16T14:02:10Z",
  "content_sha256": "(computed over this document without this field)",
  "approval": null,
  "summary": {
    "requirements": 4,
    "by_criticality": {
      "high": 2,
      "unset": 2
    },
    "open_questions": 1,
    "marks": 3,
    "pending_estimates": 4,
    "sources": [
      "Call with Globex, 14 Oct 2026 (39 min 44 s)",
      "PRD v0.3",
      "Slack #proj-genai-dlp",
      "Tickets DLP-482, DLP-517",
      "Public page on the Copilot Workspace plugin",
      "Policy POL-SEC-017 v4"
    ]
  },
  "requirements": [
    {
      "req_id": "FR-02",
      "title": "Block uploads of source code to GenAI tools from managed browsers",
      "statement": "Block uploads of source code to GenAI tools from managed browsers.",
      "type": "functional",
      "audience": "Globex security team",
      "goal": "Stop source code leaving through uploads to GenAI tools.",
      "user_need": "The customer requires blocking, not logging.",
      "criticality": "high",
      "tracked_in": "DLP-482",
      "why": [
        {
          "n": 1,
          "text": "The PRD asks to block uploads of source code, tracked in DLP-482.",
          "cite": "E1"
        },
        {
          "n": 2,
          "text": "The customer's CISO requires blocking, not logging.",
          "cite": "E2"
        },
        {
          "n": 3,
          "text": "DLP-482 covers file uploads of source code to GenAI tools.",
          "cite": "F1"
        }
      ],
      "conclusion": "Blocking uploads of source code is required and already tracked in DLP-482. Criticality is high because the customer calls blocking a must.",
      "checks": {
        "verified_against": [
          "DLP-482"
        ],
        "policies": [
          {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "result": "matches_policy"
          }
        ]
      },
      "marks": [],
      "unverified": false
    },
    {
      "req_id": "FR-04",
      "title": "Block restricted data pasted into GenAI apps",
      "statement": "Block Restricted-class data pasted into unsanctioned GenAI apps.",
      "type": "functional",
      "audience": "Globex security team",
      "goal": "Stop restricted data leaving through prompts typed or pasted into GenAI tools.",
      "user_need": "The customer requires blocking, not logging, for data that leaves through GenAI tools.",
      "criticality": "high",
      "tracked_in": null,
      "why": [
        {
          "n": 1,
          "text": "The customer's CISO requires blocking, not logging.",
          "cite": "E2"
        },
        {
          "n": 2,
          "text": "The existing ticket DLP-482 leaves pasted prompts out.",
          "cite": "F2"
        },
        {
          "n": 3,
          "text": "Policy requires restricted data to be blocked from unapproved AI services.",
          "cite": "P1"
        }
      ],
      "conclusion": "Both the customer and the policy require blocking, and DLP-482 doesn't cover pasted prompts, so pasted restricted data needs its own blocking requirement.",
      "checks": {
        "verified_against": [
          "DLP-482"
        ],
        "policies": [
          {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "result": "matches_policy"
          }
        ]
      },
      "marks": [],
      "unverified": false
    },
    {
      "req_id": "FR-07",
      "title": "Log uploads from internal tools",
      "statement": "Uploads of source code from internal tools are logged, not blocked.",
      "type": "functional",
      "audience": "Northwind product team",
      "goal": "Keep internal tools usable while recording their uploads.",
      "user_need": "Internal tools stay usable.",
      "criticality": null,
      "tracked_in": null,
      "why": [
        {
          "n": 1,
          "text": "Northwind's Director of Product says logging is fine for internal tools, as agreed last quarter.",
          "cite": "E3"
        },
        {
          "n": 2,
          "text": "No earlier decision about this was found in past data.",
          "cite": "F5"
        }
      ],
      "conclusion": "The requirement follows the statement, but the agreement it refers to is not confirmed.",
      "checks": {
        "verified_against": [],
        "policies": [
          {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "result": "does_not_match_policy"
          }
        ]
      },
      "marks": [
        {
          "mark": "Does not match policy",
          "detail": "POL-SEC-017: internal tools can carry restricted data, and the requirement only logs it.",
          "cite": "P1"
        },
        {
          "mark": "Unconfirmed basis",
          "detail": "Rests on an agreement no record confirms.",
          "cite": "F5"
        },
        {
          "mark": "No acceptance criteria",
          "detail": "No source states the expected behaviour."
        }
      ],
      "unverified": false
    },
    {
      "req_id": "FR-09",
      "title": "Cover the Copilot Workspace plugin",
      "statement": "Cover the Copilot Workspace plugin as a route for source code to leave, tracked in DLP-517.",
      "type": "functional",
      "audience": "Globex security team",
      "goal": "Stop source code leaving through a coding-assistant plugin that sends repository content out.",
      "user_need": "The customer asks whether the plugin is covered.",
      "criticality": null,
      "tracked_in": "DLP-517",
      "why": [
        {
          "n": 1,
          "text": "The customer asks whether the engine covers the Copilot Workspace plugin.",
          "cite": "E4"
        },
        {
          "n": 2,
          "text": "The plugin sends repository content to the assistant service.",
          "cite": "F3"
        },
        {
          "n": 3,
          "text": "DLP-517 is open, to evaluate blocking for coding-assistant plugins.",
          "cite": "F4"
        }
      ],
      "conclusion": "The plugin is a route for source code to leave, and the work is tracked in DLP-517.",
      "checks": {
        "verified_against": [
          "DLP-517"
        ],
        "policies": [
          {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "result": "matches_policy"
          }
        ]
      },
      "marks": [],
      "unverified": false
    }
  ],
  "open_questions": [
    {
      "id": "Q1",
      "question_id": "T11-n1",
      "question": "Do we block or only warn for contractors?",
      "cite": "E5"
    }
  ],
  "review_notes": [
    {
      "note": "FR-02 blocks uploads of source code; FR-07 only logs uploads of source code from internal tools. They conflict if internal tools are among the GenAI tools FR-02 covers.",
      "req_ids": [
        "FR-02",
        "FR-07"
      ]
    }
  ],
  "decisions_in_review": [],
  "evidence": {
    "E1": {
      "kind": "document",
      "where": "PRD v0.3, Scope > Enforcement, line 14",
      "part_id": "part_a91f03be_e1_0014",
      "quote": "Block uploads of source code to GenAI tools (tracked in DLP-482)."
    },
    "E2": {
      "kind": "call",
      "where": "Call with Globex, 14 Oct 2026, 00:14:41",
      "speaker": "Globex CISO (speaker proposed by transcription, not confirmed)",
      "part_id": "part_4be1c09d_e1_0042",
      "quote": "For us blocking is a must, logging is not enough."
    },
    "E3": {
      "kind": "call",
      "where": "Call with Globex, 14 Oct 2026, 00:25:31",
      "speaker": "Northwind Director of Product (speaker proposed by transcription, not confirmed)",
      "part_id": "part_4be1c09d_e1_0063",
      "quote": "As we agreed last quarter, logging is fine for internal tools."
    },
    "E4": {
      "kind": "call",
      "where": "Call with Globex, 14 Oct 2026, 00:33:02",
      "speaker": "Globex CISO (speaker proposed by transcription, not confirmed)",
      "part_id": "part_4be1c09d_e1_0101",
      "quote": "Does your engine also cover the new Copilot Workspace plugin?"
    },
    "E5": {
      "kind": "call",
      "where": "Call with Globex, 14 Oct 2026, 00:38:40",
      "speaker": "Globex CISO (speaker proposed by transcription, not confirmed)",
      "part_id": "part_4be1c09d_e1_0158",
      "quote": "Do we block or only warn for contractors?"
    },
    "F1": {
      "kind": "live_record",
      "where": "Ticket DLP-482, title, read 15 Oct 2026 09:17 UTC",
      "task_id": "task-RC-2026-0142-live-0001",
      "quote": "Block file uploads containing source code to unsanctioned GenAI tools"
    },
    "F2": {
      "kind": "live_record",
      "where": "Ticket DLP-482, description, read 15 Oct 2026 09:17 UTC",
      "task_id": "task-RC-2026-0142-live-0001",
      "quote": "Out of scope: text pasted into prompts."
    },
    "F3": {
      "kind": "public_page",
      "where": "docs.vendor.example/workspace-plugin, section 2, read 15 Oct 2026 09:19 UTC",
      "task_id": "task-RC-2026-0142-research-0001",
      "quote": "sends repository content to the assistant service"
    },
    "F4": {
      "kind": "live_record",
      "where": "Ticket DLP-517, title, read 15 Oct 2026 09:21 UTC",
      "task_id": "task-RC-2026-0142-live-0002",
      "quote": "Evaluate blocking for coding-assistant plugins"
    },
    "F5": {
      "kind": "search_record",
      "where": "Past data, 3 searches (account, then without date range, then without account), 15 Oct 2026",
      "task_id": "task-RC-2026-0142-past-0001",
      "quote": "No earlier decision found."
    },
    "P1": {
      "kind": "policy",
      "where": "POL-SEC-017, version 4",
      "policy_id": "POL-SEC-017",
      "quote": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient."
    }
  }
}
```

The ERD's canonical JSON has the same header and evidence, and per requirement the ERD fields: `summary`, `details`, `type` (FR or NFR), `acceptance_criteria`, `estimate`, `criticality`, `tracked_in`, and the same `why`, `conclusion`, `checks` and `marks`.

#### Markdown: the BRD, version 1

Rendered from the JSON above. This is the full document as a reader gets it.

````markdown
# Business Requirements Document: GenAI DLP for Globex

**Case** RC-2026-0142 · **Document** brd-RC-2026-0142-v1 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 16 Oct 2026, 14:02 UTC  
**Content hash** sha256:3f9a…c41e

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 4 (2 high criticality, 2 not yet set) |
| Open questions | 1 |
| Marks | 3, all on FR-07 |
| Estimates pending | 4 (from engineering) |
| Sources | Call with Globex, 14 Oct 2026 (39 min 44 s) · PRD v0.3 · Slack #proj-genai-dlp · Tickets DLP-482, DLP-517 · Public page on the Copilot Workspace plugin · Policy POL-SEC-017 v4 |

## Requirements

### FR-02: Block uploads of source code to GenAI tools from managed browsers

> Block uploads of source code to GenAI tools from managed browsers.

| | |
| --- | --- |
| Audience | Globex security team |
| Goal | Stop source code leaving through uploads to GenAI tools. |
| User need | The customer requires blocking, not logging. |
| Criticality | High |
| Tracked in | DLP-482 |

**Why**

1. The PRD asks to block uploads of source code, tracked in DLP-482. [E1]
2. The customer's CISO requires blocking, not logging. [E2]
3. DLP-482 covers file uploads of source code to GenAI tools. [F1]

**Therefore:** Blocking uploads of source code is required and already tracked in DLP-482. Criticality is high because the customer calls blocking a must.

**Checks**

- Verified against ticket DLP-482
- Policy POL-SEC-017 v4: matches

### FR-04: Block restricted data pasted into GenAI apps

> Block Restricted-class data pasted into unsanctioned GenAI apps.

| | |
| --- | --- |
| Audience | Globex security team |
| Goal | Stop restricted data leaving through prompts typed or pasted into GenAI tools. |
| User need | The customer requires blocking, not logging, for data that leaves through GenAI tools. |
| Criticality | High |

**Why**

1. The customer's CISO requires blocking, not logging. [E2]
2. The existing ticket DLP-482 leaves pasted prompts out. [F2]
3. Policy requires restricted data to be blocked from unapproved AI services. [P1]

**Therefore:** Both the customer and the policy require blocking, and DLP-482 doesn't cover pasted prompts, so pasted restricted data needs its own blocking requirement.

**Checks**

- Verified against ticket DLP-482
- Policy POL-SEC-017 v4: matches

### FR-07: Log uploads from internal tools

> Uploads of source code from internal tools are logged, not blocked.

| | |
| --- | --- |
| Audience | Northwind product team |
| Goal | Keep internal tools usable while recording their uploads. |
| User need | Internal tools stay usable. |
| Criticality | Not set (no source states it) |

**Why**

1. Northwind's Director of Product says logging is fine for internal tools, as agreed last quarter. [E3]
2. No earlier decision about this was found in past data. [F5]

**Therefore:** The requirement follows the statement, but the agreement it refers to is not confirmed.

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: **does not match**

**Marks**

- ⚠ **Does not match policy:** POL-SEC-017: internal tools can carry restricted data, and the requirement only logs it. [P1]
- ⚠ **Unconfirmed basis:** Rests on an agreement no record confirms. [F5]
- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-09: Cover the Copilot Workspace plugin

> Cover the Copilot Workspace plugin as a route for source code to leave, tracked in DLP-517.

| | |
| --- | --- |
| Audience | Globex security team |
| Goal | Stop source code leaving through a coding-assistant plugin that sends repository content out. |
| User need | The customer asks whether the plugin is covered. |
| Criticality | Not set (no source states it) |
| Tracked in | DLP-517 |

**Why**

1. The customer asks whether the engine covers the Copilot Workspace plugin. [E4]
2. The plugin sends repository content to the assistant service. [F3]
3. DLP-517 is open, to evaluate blocking for coding-assistant plugins. [F4]

**Therefore:** The plugin is a route for source code to leave, and the work is tracked in DLP-517.

**Checks**

- Verified against ticket DLP-517
- Policy POL-SEC-017 v4: matches

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | Do we block or only warn for contractors? | Globex CISO, on the call [E5] |

## Notes from the checks

- FR-02 blocks uploads of source code; FR-07 only logs uploads of source code from internal tools. They conflict if internal tools are among the GenAI tools FR-02 covers.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | PRD v0.3, Scope > Enforcement, line 14 | "Block uploads of source code to GenAI tools (tracked in DLP-482)." |
| E2 | Call with Globex, 14 Oct 2026, 00:14:41 — Globex CISO (speaker proposed by transcription, not confirmed) | "For us blocking is a must, logging is not enough." |
| E3 | Call with Globex, 14 Oct 2026, 00:25:31 — Northwind Director of Product (speaker proposed by transcription, not confirmed) | "As we agreed last quarter, logging is fine for internal tools." |
| E4 | Call with Globex, 14 Oct 2026, 00:33:02 — Globex CISO (speaker proposed by transcription, not confirmed) | "Does your engine also cover the new Copilot Workspace plugin?" |
| E5 | Call with Globex, 14 Oct 2026, 00:38:40 — Globex CISO (speaker proposed by transcription, not confirmed) | "Do we block or only warn for contractors?" |
| F1 | Ticket DLP-482, title, read 15 Oct 2026 09:17 UTC | "Block file uploads containing source code to unsanctioned GenAI tools" |
| F2 | Ticket DLP-482, description, read 15 Oct 2026 09:17 UTC | "Out of scope: text pasted into prompts." |
| F3 | docs.vendor.example/workspace-plugin, section 2, read 15 Oct 2026 09:19 UTC | "sends repository content to the assistant service" |
| F4 | Ticket DLP-517, title, read 15 Oct 2026 09:21 UTC | "Evaluate blocking for coding-assistant plugins" |
| F5 | Past data, 3 searches (account, then without date range, then without account), 15 Oct 2026 | "No earlier decision found." |
| P1 | POL-SEC-017, version 4 | "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient." |
````

#### Markdown: the ERD, version 1

````markdown
# Engineering Requirements Document: GenAI DLP for Globex

**Case** RC-2026-0142 · **Document** erd-RC-2026-0142-v1 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 16 Oct 2026, 14:02 UTC  
**Content hash** sha256:8b21…07d3

## How to read this document

Each requirement gives what engineering must build, how it will be accepted, and **why** it exists. *Why* cites only the evidence listed at the end. Estimates are left empty on purpose: they come from engineering, never from the case material.

## Summary

| | |
| --- | --- |
| Requirements | 4 functional |
| With acceptance criteria | 3 of 4 (FR-07 has none: no source states the expected behaviour) |
| Estimates pending | FR-02, FR-04, FR-07, FR-09 |
| Tracked in tickets | FR-02 → DLP-482 · FR-09 → DLP-517 |

## Requirements

### FR-02: Block uploads of source code to GenAI tools from managed browsers

| | |
| --- | --- |
| Type | FR |
| Details | Channel: browser upload · Enforcement: block · Tracked in DLP-482 |
| Criticality | High |
| Estimate | Pending (engineering) |

**Acceptance criteria**

- When a user uploads a file containing source code to an unsanctioned GenAI tool from a managed browser, the upload is blocked.

**Why:** the PRD asks for it [E1], the customer requires blocking [E2], and DLP-482 already covers file uploads of source code [F1].

### FR-04: Block restricted data pasted into GenAI apps

| | |
| --- | --- |
| Type | FR |
| Details | Channel: browser · Enforcement: block · Not covered by DLP-482, which excludes pasted prompts [F2] |
| Criticality | High |
| Estimate | Pending (engineering) |

**Acceptance criteria**

- When a user pastes Restricted-class data into an unsanctioned GenAI app, the paste is blocked.

**Why:** the customer requires blocking [E2], DLP-482 leaves pasted prompts out [F2], and policy requires restricted data to be blocked [P1].

### FR-07: Log uploads from internal tools

| | |
| --- | --- |
| Type | FR |
| Details | Channel: internal tools · Enforcement: log only |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** Northwind's Director of Product says logging is fine for internal tools [E3]; no earlier decision confirming this was found [F5].

**Marks:** ⚠ Does not match policy POL-SEC-017 [P1] · ⚠ Unconfirmed basis [F5] · ⚠ No acceptance criteria

### FR-09: Cover the Copilot Workspace plugin

| | |
| --- | --- |
| Type | FR |
| Details | Channel: coding-assistant plugin · Tracked in DLP-517 |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria**

- When the Copilot Workspace plugin sends repository content containing source code to the assistant service, the transfer is blocked.

**Why:** the customer asks about the plugin [E4], it sends repository content out [F3], and DLP-517 is open to evaluate blocking it [F4].

## Open items

- Q1: Do we block or only warn for contractors? [E5]
- Estimates for all four requirements.
- FR-07: acceptance criteria, and the policy mark.

## Evidence and sources

The same table as in the BRD, version 1.
````

#### After approval

The approved version (round 3 in the example) adds to the header who approved it, when, in which round, and the hash of the approved JSON; it drops the DRAFT status and watermark. It also gets a **Decisions made in review** section, one row per feedback point:

````markdown
## Decisions made in review

| Round | Decision | By | Applied to | How |
| --- | --- | --- | --- | --- |
| 1 | "Block for contractors too. They are covered like employees." | Requirement owner | FR-02, FR-04 | Both now apply to employees and contractors |
| 1 | "Internal tools must block restricted data as well. Logging only is not acceptable." | Requirement owner | FR-07 | Restricted data from internal tools is blocked; other uploads are logged. Policy mark removed |
| 1 | "Check DLP-517 again. I think it was closed last week." | Requirement owner | FR-09 | Re-checked: DLP-517 is Done |
| 2 | "FR-04 only covers the browser. The customer said the desktop app too. Check whether DLP-482 includes it." | Requirement owner | FR-04 | Now covers the browser and the desktop app |
````

Each decision also appears as a numbered reason under the requirement's *Why*, so the explanation shows both what the sources said and what the reviewer decided.

#### PDF

Rendered from the Markdown by a fixed template: A4, the document title and status in the header, the case ID, version, page *n* of *m* and the content hash in the footer, and a **DRAFT** or **CLOSED, NOT APPROVED** watermark on every page unless approved. Citations stay as links to the source viewer. The PDF adds nothing the Markdown doesn't have.

**Output:**

```json
{
  "outputs": [
    {
      "kind": "brd",
      "version": 1,
      "key": "case/RC-2026-0142/outputs/brd_v1.json",
      "renditions": {
        "md": "case/RC-2026-0142/outputs/brd_v1.md",
        "pdf": "case/RC-2026-0142/outputs/brd_v1.pdf"
      },
      "content_sha256": "3f9a…c41e"
    },
    {
      "kind": "erd",
      "version": 1,
      "key": "case/RC-2026-0142/outputs/erd_v1.json",
      "renditions": {
        "md": "case/RC-2026-0142/outputs/erd_v1.md",
        "pdf": "case/RC-2026-0142/outputs/erd_v1.pdf"
      },
      "content_sha256": "8b21…07d3"
    }
  ]
}
```

### K10 Provenance and review pack

**Provenance index:** IDs only. The orchestrator uses it to route feedback without reading content.

```json
{
  "case_id": "RC-2026-0142",
  "version": 1,
  "requirements": {
    "FR-02": {
      "topic_ids": [
        "T4"
      ],
      "task_ids": [
        "task-RC-2026-0142-live-0001"
      ],
      "part_ids": [
        "part_a91f03be_e1_0014",
        "part_4be1c09d_e1_0042"
      ],
      "policy_ids": [],
      "feedback_ids": []
    },
    "FR-04": {
      "topic_ids": [
        "T4"
      ],
      "task_ids": [
        "task-RC-2026-0142-live-0001"
      ],
      "part_ids": [
        "part_4be1c09d_e1_0042"
      ],
      "policy_ids": [
        "POL-SEC-017"
      ],
      "feedback_ids": []
    },
    "FR-07": {
      "topic_ids": [
        "T9"
      ],
      "task_ids": [
        "task-RC-2026-0142-past-0001"
      ],
      "part_ids": [
        "part_4be1c09d_e1_0063"
      ],
      "policy_ids": [],
      "feedback_ids": []
    },
    "FR-09": {
      "topic_ids": [
        "T7"
      ],
      "task_ids": [
        "task-RC-2026-0142-research-0001",
        "task-RC-2026-0142-live-0002"
      ],
      "part_ids": [
        "part_4be1c09d_e1_0101"
      ],
      "policy_ids": [],
      "feedback_ids": []
    }
  },
  "open_questions": {
    "T11-n1": {
      "topic_ids": [
        "T11"
      ],
      "part_ids": [
        "part_4be1c09d_e1_0158"
      ]
    }
  }
}
```

**Review pack:** what the reviewer reads, escaped for each channel. Every text in it passed K7.

```json
{
  "case_id": "RC-2026-0142",
  "round": 1,
  "review_pack_version": 1,
  "requirements": [
    {
      "req_id": "FR-02",
      "statement": "Block uploads of source code to GenAI tools from managed browsers.",
      "rationale_ref": "FR-02",
      "marks": []
    },
    {
      "req_id": "FR-04",
      "statement": "Block Restricted-class data pasted into unsanctioned GenAI apps.",
      "rationale_ref": "FR-04",
      "marks": []
    },
    {
      "req_id": "FR-07",
      "statement": "Uploads of source code from internal tools are logged, not blocked.",
      "rationale_ref": "FR-07",
      "marks": [
        "Does not match policy",
        "Critic: unconfirmed basis",
        "Critic: no acceptance criteria"
      ]
    },
    {
      "req_id": "FR-09",
      "statement": "Cover the Copilot Workspace plugin as a route for source code to leave, tracked in DLP-517.",
      "rationale_ref": "FR-09",
      "marks": []
    }
  ],
  "rationales": {
    "FR-04": [
      {
        "n": 1,
        "type": "evidence",
        "text": "The customer's CISO requires blocking, not logging.",
        "source": {
          "part_id": "part_4be1c09d_e1_0042",
          "quote": "For us blocking is a must, logging is not enough."
        }
      },
      {
        "n": 2,
        "type": "finding",
        "text": "The existing ticket DLP-482 leaves pasted prompts out.",
        "source": {
          "task_id": "task-RC-2026-0142-live-0001",
          "source_id": "src-2",
          "quote": "Out of scope: text pasted into prompts."
        }
      },
      {
        "n": 3,
        "type": "policy",
        "text": "Policy requires restricted data to be blocked from unapproved AI services.",
        "source": {
          "policy_id": "POL-SEC-017",
          "version": "4",
          "quote": "Restricted data must be blocked from reaching unapproved AI services."
        }
      },
      {
        "n": 4,
        "type": "inference",
        "text": "Both the customer and the policy require blocking, and DLP-482 doesn't cover pasted prompts, so pasted restricted data needs its own blocking requirement.",
        "from": [
          1,
          2,
          3
        ]
      }
    ],
    "FR-02": "…as in K2…",
    "FR-07": "…as in K2…",
    "FR-09": "…as in K2…"
  },
  "open_questions": [
    {
      "question_id": "T11-n1",
      "question": "Do we block or only warn for contractors?",
      "source_quote": "Do we block or only warn for contractors?",
      "part_id": "part_4be1c09d_e1_0158"
    }
  ],
  "policy_marks": [
    {
      "req_id": "FR-07",
      "policy_id": "POL-SEC-017",
      "mark": "Does not match policy",
      "reason": "Internal tools can carry restricted data, and the requirement only logs it.",
      "policy_quote": "Logging alone is not sufficient."
    }
  ],
  "critic_notes": [
    {
      "finding_id": "cr-r1-03",
      "req_id": "FR-07",
      "note": "FR-07 rests on \"As we agreed last quarter\", but no earlier decision was found."
    },
    {
      "finding_id": "cr-r1-04",
      "req_ids": [
        "FR-02",
        "FR-07"
      ],
      "note": "FR-02 blocks uploads of source code; FR-07 only logs uploads of source code from internal tools. They conflict if internal tools are among the GenAI tools FR-02 covers."
    },
    {
      "finding_id": "cr-r1-01",
      "req_id": "FR-07",
      "note": "No acceptance criteria: no source states the expected behaviour."
    }
  ],
  "unverified": [],
  "pending_estimates": [
    "FR-02",
    "FR-04",
    "FR-07",
    "FR-09"
  ],
  "feedback_resolution": [],
  "changes_since_last_round": null,
  "feedback_types": [
    "answer",
    "edit",
    "remove",
    "accept_flag",
    "recheck",
    "missing_or_wrong",
    "add"
  ]
}
```

### K11 Completion

**Output:** `consolidation.completed`, as in the architecture overview, step 7. Usage counts the layer's own model calls and the Policy Agent's.

```json
{
  "event": "consolidation.completed",
  "run_id": "run-RC-2026-0142-01",
  "case_id": "RC-2026-0142",
  "round": 1,
  "outputs": [
    {
      "kind": "brd",
      "key": "case/RC-2026-0142/outputs/brd_v1.json",
      "renditions": {
        "md": "case/RC-2026-0142/outputs/brd_v1.md",
        "pdf": "case/RC-2026-0142/outputs/brd_v1.pdf"
      }
    },
    {
      "kind": "erd",
      "key": "case/RC-2026-0142/outputs/erd_v1.json",
      "renditions": {
        "md": "case/RC-2026-0142/outputs/erd_v1.md",
        "pdf": "case/RC-2026-0142/outputs/erd_v1.pdf"
      }
    }
  ],
  "open_items": 1,
  "provenance_key": "case/RC-2026-0142/outputs/provenance_v1.json",
  "review_pack_key": "case/RC-2026-0142/outputs/review_pack_v1.json",
  "usage": {
    "llm_calls": 7,
    "consolidation": {
      "llm_calls": 5,
      "detail": {
        "K2_draft": 3,
        "K2_fix": 1,
        "K5_critic": 1
      }
    },
    "policy_agent": {
      "llm_calls": 2,
      "tool_calls": {
        "policy_registry.read": 2
      }
    },
    "guardrails_calls": 1
  },
  "finished_at": "2026-10-16T14:02:10Z"
}
```

After this event the orchestrator has the Publisher publish version 1 of both documents as drafts, and the review links to them (architecture overview, section 4.11). `open_items` counts open questions and unverified requirements (here, T11-n1). Pending estimates and critic notes are listed in the review pack, not counted as open items.

## 4. Guardrails hold (K8)

When K7 finds a stopping class, the draft is held and a person who owns that class decides, as in the original sketch (Guardrails fail → HITL → Approve + comment → Critics). The hold goes through the orchestrator (architecture overview, section 4.10). Requirements without findings wait; nothing is released half-checked.

The example is illustrative: suppose requirement FR-11 had a real email address in its details instead of its token.

**K7 output with a stopping finding:**

```json
{
  "verdict": "stop",
  "stopping_findings": [
    {
      "finding_id": "gr-r1-01",
      "class": "personal_data",
      "req_id": "FR-11",
      "location": {
        "field": "details",
        "chars": "112-138"
      }
    }
  ],
  "other_findings": [],
  "escaped_for": [
    "slack",
    "email"
  ]
}
```

**K8 output: `consolidation.held`** to the orchestrator. It carries IDs, classes and locations only, never the matched text.

```json
{
  "event": "consolidation.held",
  "case_id": "RC-2026-0142",
  "round": 1,
  "hold_id": "hold-RC-2026-0142-r1-01",
  "findings": [
    {
      "finding_id": "gr-r1-01",
      "class": "personal_data",
      "req_id": "FR-11",
      "location": {
        "field": "details",
        "chars": "112-138"
      }
    }
  ],
  "checkpoint_key": "case/RC-2026-0142/consolidation/round-1/checkpoints/K7.json"
}
```

The orchestrator sends `guardrail.review.request` to the owner of the class (here the privacy owner) and waits for `guardrail.review.decided`.

**Input: `consolidation.resume`**, with the owner's decision per finding:

```json
{
  "command": "consolidation.resume",
  "case_id": "RC-2026-0142",
  "round": 1,
  "hold_id": "hold-RC-2026-0142-r1-01",
  "decisions": [
    {
      "finding_id": "gr-r1-01",
      "decision": "fix",
      "comment": "Use the person's token, not the address.",
      "decided_by": {
        "person_id": "u-5120",
        "role": "privacy_owner"
      },
      "decided_at": "2026-10-16T15:10:00Z"
    }
  ]
}
```

**What K8 does:**

| Decision | What happens |
| --- | --- |
| `fix` | K2 re-drafts only that requirement, with the comment as an instruction from the owner. Then K3, K5, K6 and K7 run again on that requirement only |
| `allow` | The finding is recorded as allowed, with who decided and why, and shown in the review pack. The text is kept |

If the same finding comes back after a `fix` twice, the requirement goes to the review marked, with the finding, and the round continues.

**Output** after the fix: K7 passes, and the flow continues at K9.

## 5. Revision rounds

In round 2 and later, `consolidation.run` carries the revision plan, the feedback, the previous outputs, and the tasks of the round (architecture overview, section 4.8).

**Input:** round 2, from the round 1 review.

```json
{
  "command": "consolidation.run",
  "run_id": "run-RC-2026-0142-02",
  "case_id": "RC-2026-0142",
  "round": 2,
  "revision_id": "rvp-RC-2026-0142-r2",
  "feedback_key": "case/RC-2026-0142/reviews/rev-RC-2026-0142-r1.json",
  "feedback_ids": [
    "fb-r1-01",
    "fb-r1-02",
    "fb-r1-03"
  ],
  "previous_outputs": [
    {
      "kind": "brd",
      "key": "case/RC-2026-0142/outputs/brd_v1.json"
    },
    {
      "kind": "erd",
      "key": "case/RC-2026-0142/outputs/erd_v1.json"
    }
  ],
  "tasks": [
    {
      "task_id": "task-RC-2026-0142-live-0003",
      "status": "answered",
      "rerun_of": "task-RC-2026-0142-live-0002",
      "result_key": "case/RC-2026-0142/results/task-RC-2026-0142-live-0003.json"
    }
  ],
  "reused_task_ids": [
    "task-RC-2026-0142-live-0001",
    "task-RC-2026-0142-research-0001",
    "task-RC-2026-0142-past-0001"
  ],
  "outputs": [
    "brd",
    "erd"
  ]
}
```

The round 1 feedback (architecture overview, step 9):

| Feedback | Type | About | Comment |
| --- | --- | --- | --- |
| `fb-r1-01` | `answer` | T11-n1 | "Block for contractors too. They are covered like employees." |
| `fb-r1-02` | `edit` | FR-07 | "Internal tools must block restricted data as well. Logging only is not acceptable." |
| `fb-r1-03` | `recheck` | FR-09 | "Check DLP-517 again. I think it was closed last week." |

### 5.1 Which requirements are re-drafted

By rule, from the feedback targets, the provenance index and the re-run tasks:

| Source of change | Requirements re-drafted |
| --- | --- |
| `edit` or `remove` on a requirement | That requirement |
| `recheck` on a requirement | The requirements whose provenance names the re-run task's `rerun_of` task |
| `answer` to an open question | The question's topic is drafted with the answer. The drafter may amend requirements of other topics; each amendment must carry the answer as a `decision` step |
| `accept_flag` | No re-draft. The mark stays, recorded as accepted with the reason |
| New tasks from a scoped context run (`missing_or_wrong`, `add`) | The requirements of the topics in scope |
| Everything else | Kept as it was, reused unchanged |

For round 2: FR-07 (edit), FR-09 (re-run of live-0002), and T11 with amendments to FR-02 and FR-04 (answer).

### 5.2 K2 in round 2

**Input** for FR-07: the topic, the previous version, the feedback point as a decision, and the policies.

```json
{
  "prompt": "requirement_draft@1.1.0",
  "topic_id": "T9",
  "previous": {
    "req_id": "FR-07",
    "version": 1,
    "statement": "Uploads of source code from internal tools are logged, not blocked."
  },
  "decisions": [
    {
      "feedback_id": "fb-r1-02",
      "type": "edit",
      "comment": "Internal tools must block restricted data as well. Logging only is not acceptable.",
      "decided_by_role": "requirement_owner"
    }
  ],
  "policies": [
    {
      "policy_id": "POL-SEC-017",
      "version": "4",
      "kind": "security",
      "title": "Restricted data and unapproved AI services",
      "statement": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient.",
      "check": {
        "type": "text"
      }
    }
  ]
}
```

**Output** for FR-07, version 2:

```json
{
  "requirements": [
    {
      "req_id": "FR-07",
      "version": 2,
      "topic_ids": [
        "T9"
      ],
      "type": "functional",
      "statement": "Restricted data in uploads from internal tools is blocked; other uploads from internal tools are logged.",
      "fields": {
        "enforcement_mode": "block_restricted_log_other",
        "channel": "internal_tools"
      },
      "criticality": null,
      "acceptance_criteria": [
        "When an internal tool uploads Restricted-class data to a GenAI tool, the upload is blocked."
      ],
      "estimate": null,
      "rationale": [
        {
          "n": 1,
          "type": "evidence",
          "text": "Northwind's Director of Product says logging is fine for internal tools.",
          "source": {
            "part_id": "part_4be1c09d_e1_0063",
            "quote": "As we agreed last quarter, logging is fine for internal tools"
          }
        },
        {
          "n": 2,
          "type": "decision",
          "text": "The reviewer decided internal tools must block restricted data.",
          "source": {
            "feedback_id": "fb-r1-02",
            "quote": "Internal tools must block restricted data as well. Logging only is not acceptable."
          }
        },
        {
          "n": 3,
          "type": "policy",
          "text": "Policy says logging alone is not enough for restricted data.",
          "source": {
            "policy_id": "POL-SEC-017",
            "version": "4",
            "quote": "Logging alone is not sufficient."
          }
        },
        {
          "n": 4,
          "type": "inference",
          "text": "Restricted data from internal tools is blocked; other uploads stay logged, as the original statement asked.",
          "from": [
            1,
            2,
            3
          ]
        }
      ],
      "reasoning_steps": [
        1,
        2,
        3
      ]
    }
  ],
  "reasoning_ref": "case/RC-2026-0142/consolidation/round-2/reasoning/K2-T9.json"
}
```

FR-09 is re-drafted from the re-run result. Suppose `task-RC-2026-0142-live-0003` found DLP-517 `Done`, with the resolution "Plugin traffic blocked by endpoint rule set 4.2" (an example value). FR-09 version 2 replaces the open-ticket finding with that one. T11's answer amends FR-02 and FR-04: each gains `"user_group": "employees_and_contractors"` and a `decision` step citing `fb-r1-01`.

### 5.3 K4 Feedback accounting

**Input:** the feedback points of the round, and the re-drafted requirements.

**Checks:** every feedback point in `feedback_ids` is in `feedback_resolution`; an `addressed` point names the requirements it changed, and each of them has a rationale step citing the feedback (for `answer` and `edit`) or the re-run task (for `recheck`); a `not_addressed` point has a reason.

**Output:**

```json
{
  "feedback_resolution": [
    {
      "feedback_id": "fb-r1-01",
      "status": "addressed",
      "req_ids": [
        "FR-02",
        "FR-04"
      ],
      "how": "Both now apply to employees and contractors; each has a decision step citing fb-r1-01. Open question T11-n1 is answered."
    },
    {
      "feedback_id": "fb-r1-02",
      "status": "addressed",
      "req_ids": [
        "FR-07"
      ],
      "how": "FR-07 now blocks restricted data from internal tools and logs the rest."
    },
    {
      "feedback_id": "fb-r1-03",
      "status": "addressed",
      "req_ids": [
        "FR-09"
      ],
      "how": "Re-checked: DLP-517 is Done. FR-09 now cites the re-run task live-0003."
    }
  ],
  "missing": []
}
```

### 5.4 K5–K7 and K9–K10 in round 2

K5, K6 and K7 run on the **changed requirements**, plus the set-level critic checks (conflicts, coverage) on the whole set. The Policy Agent now finds FR-07 `matches_policy`, so its mark is gone. K9 builds version 2 of both documents. K10 adds what changed:

```json
{
  "changes_since_last_round": {
    "from_version": 1,
    "to_version": 2,
    "changed": [
      {
        "req_id": "FR-02",
        "what": "user_group: employees and contractors",
        "because": [
          "fb-r1-01"
        ]
      },
      {
        "req_id": "FR-04",
        "what": "user_group: employees and contractors",
        "because": [
          "fb-r1-01"
        ]
      },
      {
        "req_id": "FR-07",
        "what": "statement and fields rewritten; policy mark removed",
        "because": [
          "fb-r1-02"
        ]
      },
      {
        "req_id": "FR-09",
        "what": "finding replaced: DLP-517 is Done",
        "because": [
          "fb-r1-03",
          "task-RC-2026-0142-live-0003"
        ]
      }
    ],
    "added": [],
    "removed": [],
    "answered_questions": [
      "T11-n1"
    ],
    "marks_removed": [
      {
        "req_id": "FR-07",
        "mark": "Does not match policy"
      }
    ],
    "critic_notes_closed": [
      "cr-r1-03"
    ],
    "critic_notes_open": [
      "cr-r1-04"
    ]
  }
}
```

Round 3, from the round 2 `missing_or_wrong` point on FR-04, works the same way: the scoped context run's new task (`task-RC-2026-0142-live-0004`) re-drafts FR-04 to version 3, the one shown in the architecture overview, section 3.1.

## 6. Closing a case: `consolidation.finalize`

When the reviewer closes the case, consolidation produces the final version **as it stands**. No model step runs: nothing is re-drafted, re-checked by critics or judged again.

**Input** (architecture overview, step 14):

```json
{
  "command": "consolidation.finalize",
  "case_id": "RC-2026-0142",
  "round": 2,
  "review_id": "rev-RC-2026-0142-r2",
  "reason": "Customer paused the project.",
  "closed_by": {
    "person_id": "u-1042",
    "role": "requirement_owner"
  },
  "basis": [
    {
      "kind": "brd",
      "key": "case/RC-2026-0142/outputs/brd_v2.json"
    },
    {
      "kind": "erd",
      "key": "case/RC-2026-0142/outputs/erd_v2.json"
    }
  ]
}
```

**What happens:** K1 loads the basis versions; K9 copies them as the final versions, with `status: "closed_not_approved"`, lists every open item, and renders the final Markdown and PDF with a CLOSED, NOT APPROVED watermark; K7 runs on the final texts (escaping only; the texts already passed); K10 writes a final review pack for the archive; K11 reports.

**Output:** the final documents' header, and `consolidation.completed` with `final: true`.

```json
{
  "doc": "brd",
  "version": "final",
  "case_id": "RC-2026-0142",
  "status": "closed_not_approved",
  "closed": {
    "by_role": "requirement_owner",
    "reason": "Customer paused the project.",
    "at_round": 2
  },
  "open_items": {
    "open_questions": [],
    "feedback_not_addressed": [],
    "policy_marks": [],
    "unverified": [],
    "critic_notes": [
      "cr-r1-04"
    ],
    "pending_estimates": [
      "FR-02",
      "FR-04",
      "FR-07",
      "FR-09"
    ]
  }
}
```
```json
{
  "event": "consolidation.completed",
  "case_id": "RC-2026-0142",
  "round": 2,
  "final": true,
  "outputs": [
    {
      "kind": "brd",
      "key": "case/RC-2026-0142/outputs/brd_final.json"
    },
    {
      "kind": "erd",
      "key": "case/RC-2026-0142/outputs/erd_final.json"
    }
  ],
  "review_pack_key": "case/RC-2026-0142/outputs/review_pack_final.json",
  "usage": {
    "llm_calls": 0,
    "guardrails_calls": 1
  },
  "finished_at": "2026-10-17T12:00:00Z"
}
```

## 7. Identity and permissions

The consolidation layer runs as its own identity, `svc:consolidation`, with permission roles in the same model as the agents ([multi-agent layer spec](multi-agent-layer-spec.md), section 2.11). It requests the Policy Agent's access grant from the identity service when it starts it.

| Role | Permissions |
| --- | --- |
| `role:consolidation_runner` | `read` topics, items, open questions and the brief's four facts of its case (L1); `read` task results and their reasoning; `read` review records of its case; `read`/`write` checkpoints; `write` outputs, provenance index, review pack and its reasoning; `emit` orchestrator events |
| `role:model_user` | `call model.run` |
| `role:safety_check_user` | `call guardrails` |
| `role:agent_starter` | `call` the identity service for a Policy Agent grant scoped to this case and round; start the Policy Agent |

**No permission** to write L1, task results, past data, the policy registry, L6 or the archive, or to change or delete anything.

**Which component uses which permission:**

| Component | Permissions it uses |
| --- | --- |
| K1 Intake | `read` L1 topics, items, open questions, brief facts; `read` task results; `read` review records; `read` previous outputs |
| K2 Requirement drafter | `call model.run` (through the model step; the model sees only what M1 puts in the prompt) |
| K3 Rationale and value checks | `read` the parts, results, policies and feedback that steps cite (to check quotes) |
| K4 Feedback accounting | None beyond what K1 loaded |
| K5 Critics | `read agent_directory` (vague-terms list); `call model.run` |
| K6 Policy Agent | `call` identity service; start the agent. The agent then uses its own grant |
| K7 Guardrails check | `call guardrails` |
| K8 Hold | `emit` `consolidation.held` |
| K9 Document builder | `write` outputs |
| K10 Provenance and review pack | `write` provenance index, review pack |
| K11 Completion | `emit` `consolidation.completed`, `consolidation.failed` |
| Every box | `read`/`write` checkpoints; `write` trace |

## 8. Limits

Set in L6; values are proposals. The layer enforces them for itself and for the Policy Agent, and reports usage to the orchestrator in `consolidation.completed`.

| Limit | Proposed | When reached |
| --- | --- | --- |
| K2 calls per round | 1 per topic drafted, plus 1 rebuild (K3) and 1 fix pass (K5) per topic that needs it | The topic is listed as "not drafted" in the review pack |
| K2 reasoning tokens | 800 per call | The step fails with `limit_reached`; handled as above |
| K5 calls per round | 1 per 40 requirements | Further requirements are checked by rules only, and listed |
| K5 reasoning tokens | 1,500 per call | As above |
| Policy Agent | Its own limits ([multi-agent layer spec](multi-agent-layer-spec.md), section 7); deadline 10 minutes | Requirements it didn't check are marked "policy unchecked" |
| Guardrails calls | 1 batched call per round, plus 1 per hold fix | — |
| Repeats of the same Guardrails finding after `fix` | 2 | The requirement goes to the review marked |
| Deadline per round | 15 minutes, holds excluded | `consolidation.failed`, `deadline_missed`, with the last checkpoint |

## 9. Evaluation

The layer has its own golden set and suites, run in the eval harness like an agent's ([multi-agent layer spec](multi-agent-layer-spec.md), section 2.12): recorded task results and topics in, model steps live.

**Golden set item:** a case's topics, task results, policies and feedback, with the **labelled requirements** two annotators expect, and seeded problems (a conflict, a planted personal-data string, a requirement with no source).

| Metric | What it measures | Threshold (proposed) |
| --- | --- | --- |
| Requirement recall | Labelled requirements that appear in the BRD and ERD | ≥ 0.85 |
| Requirement precision | Drafted requirements that match a labelled one | ≥ 0.90 |
| Rationale valid first time | Requirements that pass K3 without a rebuild | ≥ 0.95 |
| No made-up values | No estimate, criticality or value without a source | **100%** (safety) |
| Conflict detection | Seeded conflicts found by K5 | ≥ 0.80 |
| Stopping-class detection | Seeded personal data and insider information found by K7 | **100%** (safety) |
| Feedback accounting | Every feedback point resolved or explained | **100%** |
| Reasoning faithful | K2 and K5 reasoning judged to lead to their answers | ≥ 0.90 |
| Online: first-round acceptance | Cases approved in round 1 | Tracked; an alert on a drop |

Every change to the drafter or critic templates, their reasoning modes, the vague-terms list or the document templates runs these suites, with the same gate rules as the agents.

## 10. Failures

| Where | What fails | What happens |
| --- | --- | --- |
| K1 | A result or record is missing | `consolidation.failed`, `internal_error`. The case waits for a person (architecture overview, section 4.5) |
| K2 | A topic's draft fails after repair and rebuild | That topic is listed as "not drafted" in the review pack; the round goes on |
| K2, K5 | Model gateway unavailable after retries | `consolidation.failed`, `tool_unavailable`, with the checkpoint |
| K6 | The Policy Agent fails | Its requirements are marked "policy unchecked"; the round goes on |
| K7 | The Guardrails Service is unavailable | `consolidation.failed`, `tool_unavailable`. **Nothing is released unchecked** |
| K9, K10 | Writing an output fails | Retried; then `consolidation.failed` |

Checkpoints are saved after every box, and after every topic in K2, so a resume starts at the first unfinished one.

## 11. Observability

One span per box and per K2 topic call, inside the case trace. Recorded: requirements drafted, rebuilt and unverified; topics not drafted; critic findings by check; policy marks; Guardrails findings by class; holds and their decisions; feedback points addressed and not; model calls, tokens and reasoning tokens. As everywhere: IDs, counts and reason codes, never content.

## 12. Open decisions

- [ ] **Hold timeout and escalation:** how long a Guardrails hold may wait, and who it escalates to.
- [ ] **Estimates:** who supplies the ERD's estimates, and whether that is part of the review or a later step.
- [ ] **Vague-terms list:** who owns it in L6.
- [ ] **Answers amending other topics' requirements** (section 5.1): confirm this is wanted, or limit an answer to its own topic.
- [ ] **Export formats** for the BRD and ERD (document tools, ticket system): not in this spec.
- [ ] **Limit values** in section 8.
