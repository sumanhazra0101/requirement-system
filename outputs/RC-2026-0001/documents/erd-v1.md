# Engineering Requirements Document: AI and security for Globex

**Case** RC-2026-0001 · **Document** erd-RC-2026-0001 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 29 Nov 2026, 20:39 UTC  
**Content hash** sha256:304df60fbca022e45c5de37c645b66baaf8586295c6790026adf3f4ae03d474a

## How to read this document

Each requirement gives what engineering must build, how it will be accepted, and **why** it exists. *Why* cites only the evidence listed at the end. Estimates are left empty on purpose: they come from engineering, never from the case material.

## Summary

| | |
| --- | --- |
| Requirements | 7 functional |
| With acceptance criteria | 7 of 7 |
| Estimates pending | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07 |
| Tracked in tickets | none |

## Requirements

### FR-01: Block card-number pastes

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- When any user pastes a card number into a public GenAI chat tool, the paste is blocked.

**Why:** The requester asks for card-number pastes into public GenAI chat tools to be blocked for everyone [E1].

### FR-02: Cover Teams desktop app

| | |
| --- | --- |
| Type | FR |
| Details | Channel: Microsoft Teams desktop app |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- Pasting a card number in the Microsoft Teams desktop app is handled by the same paste blocking as in a browser.

**Why:** The customer says the control must reach the Teams desktop app, not only browsers [E2].

### FR-03: HR warning period then block

| | |
| --- | --- |
| Type | FR |
| Details | Enforcement: warning for the first month, then block · User group: HR team |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria**

- During the first month, a card-number paste by an HR team user shows a warning instead of a block.
- After the first month, the same paste by an HR team user is blocked.

**Why:** The customer asks for a one-month warning period for the HR team only, then blocking [E3].

### FR-04: DevAssist Pune logging only

| | |
| --- | --- |
| Type | FR |
| Details | Enforcement: logging only |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- DevAssist in Pune is set to logging only (enforcement mode) until the end of March, and the year is confirmed with the owner before the end date is configured.

**Why:** The customer states the Pune setting and its end date [E4].

**Marks:** ⚠ Unconfirmed basis

### FR-05: Allow plugin for one team

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- A member of the one team can use the Codeloom Workspace plugin.
- A user who is not in that team is still blocked from using the Codeloom Workspace plugin.

**Why:** The customer asks for the plugin to be allowed for one team and kept blocked for everyone else [E5]. The plugin is currently blocked, which is the state the customer wants changed for one team only [E5].

**Marks:** ⚠ Ambiguous

### FR-06: Weekly GenAI summary content

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- Each weekly report lists the GenAI tools people use and the number of blocks.
- For each department, the report lists ten users ranked by number of blocks, highest first.

**Why:** The requester asks for a weekly summary with tool usage, block counts and the top ten users by blocks per department [E6].

### FR-07: Weekly summary recipients

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- Each time the weekly summary is sent, the requester receives it.
- Each time the weekly summary is sent, Katrin Vogel receives it.

**Why:** The requester asks for the weekly summary for themselves [E6]. The summary is to go to the requester and to the DPO, Katrin Vogel [E7].

## Open items

- Q1: For the HR team only, please start with a warning instead of a block for the first month, then switch to blocking. [E3]
- Q2: Someone needs to say which one applies to DevAssist in Pune. [E8]
- Q3: Can you allow it for that one team and keep it blocked for everyone else? [E5]
- Q4: Globex would have to sanction it on their side first. [E8]
- Estimates for all seven requirements.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > What Globex wants next, line 20 | "I want pastes of card numbers into public GenAI chat tools blocked for everyone" |
| E2 | email\_globex\_2026-11-26.md, line 10 | "Paste blocking must also cover the Microsoft Teams desktop app, not only browsers." |
| E3 | email\_globex\_2026-11-26.md, line 12 | "For the HR team only, please start with a warning instead of a block for the first month, then switch to blocking." |
| E4 | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > What Globex wants next, line 24 | "For Pune, DevAssist stays on logging only until the end of March." |
| E5 | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > What Globex wants next, line 28 | "Can you allow it for that one team and keep it blocked for everyone else?" |
| E6 | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > Reporting, line 36 | "I want a weekly summary for me: which GenAI tools people use, how many blocks, and the top ten users by blocks in each department." |
| E7 | email\_globex\_2026-11-26.md, line 16 | "the weekly summary should go to me and to our DPO, Katrin Vogel." |
| E8 | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 | "Someone needs to say which one applies to DevAssist in Pune." |
| E9 | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > Dates, line 38 | "The board review is on 31 March 2027." |
