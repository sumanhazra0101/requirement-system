# Business Requirements Document: AI and security for Globex

**Case** RC-2026-0001 · **Document** brd-RC-2026-0001 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 29 Nov 2026, 20:39 UTC  
**Content hash** sha256:dcc1677704aa9a6f426dd3bb6ee88a052065e7eedc54bee715a5b424c2effab3

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 7 (7 not yet set) |
| Open questions | 4 |
| Marks | 2, on FR-04, FR-05 |
| Estimates pending | 7 (from engineering) |
| Sources | call\_notes\_globex\_2026-11-24.md · internal\_note\_2026-11-25.md · email\_globex\_2026-11-26.md |

## Background

> Teams desktop is new in the email of 26 November. [E8]

> RC-2026-0142 was approved on 29 October 2026 and set the group scope. [E8]

> The earlier case, RC-2026-0098, set the scope for the Pune entity only. [E8]

> The approved group requirement for internal tools says Restricted data is blocked. [E8]

> The Codeloom Workspace plugin has been blocked since October [E5]

> The weekly summary Priya asked for ranks users. [E8]


## Constraints

> The board review is on 31 March 2027. [E9]

> Paste blocking has to be live before that. [E9]


## Dependencies

> Globex would have to sanction it on their side first. [E8]


## Requirements

### FR-01: Block card-number pastes

> The solution shall block pastes of card numbers into public GenAI chat tools for all users.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requester asks for card-number pastes into public GenAI chat tools to be blocked for everyone. [E1]

**Checks**

- Not verified against a live system

### FR-02: Cover Teams desktop app

> The solution shall apply paste blocking in the Microsoft Teams desktop app as well as in browsers.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer says the control must reach the Teams desktop app, not only browsers. [E2]

**Checks**

- Not verified against a live system

### FR-03: HR warning period then block

> The solution shall, for the HR team only, show a warning instead of a block for the first month and then switch to blocking.

| | |
| --- | --- |
| Audience | HR team |
| Criticality | Not set (no source states it) |

**Why**

1. The customer asks for a one-month warning period for the HR team only, then blocking. [E3]

**Checks**

- Not verified against a live system

### FR-04: DevAssist Pune logging only

> The solution shall keep DevAssist in Pune on logging only until the end of March, the year of which the source does not state.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer states the Pune setting and its end date. [E4]

**Therefore:** The source names no year for the end of March, so the requirement repeats the source wording and the year is left as an open item and not guessed.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Unconfirmed basis:** FR-04 'keep DevAssist in Pune on logging only' rests on the Pune exception from RC-2026-0098, but group case RC-2026-0142 blocks Restricted data and nobody has said which applies (T4-n6).

### FR-05: Allow plugin for one team

> The solution shall allow the Codeloom Workspace plugin for one team and keep it blocked for everyone else.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer asks for the plugin to be allowed for one team and kept blocked for everyone else. [E5]
2. The plugin is currently blocked, which is the state the customer wants changed for one team only. [E5]

**Therefore:** The request is for a team-scoped exception to an existing block, so the plugin must be usable by that team and remain blocked for all other users.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-05 'allow the Codeloom Workspace plugin for one team' does not say which team, and the Globex sanctioning prerequisite (T5-n3) is not captured.

### FR-06: Weekly GenAI summary content

> The solution shall produce a weekly summary report showing which GenAI tools people use, how many blocks occurred, and the top ten users by blocks in each department.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requester asks for a weekly summary with tool usage, block counts and the top ten users by blocks per department. [E6]

**Checks**

- Not verified against a live system

### FR-07: Weekly summary recipients

> The solution shall send the weekly summary to the requester and to the DPO, Katrin Vogel.

| | |
| --- | --- |
| Audience | The requester and the DPO, Katrin Vogel |
| Criticality | Not set (no source states it) |

**Why**

1. The requester asks for the weekly summary for themselves. [E6]
2. The summary is to go to the requester and to the DPO, Katrin Vogel. [E7]

**Therefore:** The two statements together give the recipients of the weekly summary: the requester and Katrin Vogel.

**Checks**

- Not verified against a live system

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | For the HR team only, please start with a warning instead of a block for the first month, then switch to blocking. | email\_globex\_2026-11-26.md, line 12 [E3] |
| Q2 | Someone needs to say which one applies to DevAssist in Pune. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E8] |
| Q3 | Can you allow it for that one team and keep it blocked for everyone else? | call\_notes\_globex\_2026-11-24.md, Globex follow-up call: GenAI data protection after the pilot start > What Globex wants next, line 28 [E5] |
| Q4 | Globex would have to sanction it on their side first. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E8] |

## Notes from the checks

- Topic T1 has neither a requirement nor an open question.
- Topic T2 has neither a requirement nor an open question.
- Topic T6 has neither a requirement nor an open question.
- FR-01 'block ... for all users' conflicts with FR-03 'show a warning instead of a block' for the HR team in the first month.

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
