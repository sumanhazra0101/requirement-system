# Business Requirements Document: ai and security for Globex

**Case** RC-2026-0003 · **Document** brd-RC-2026-0003 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 29 Nov 2026, 23:40 UTC  
**Content hash** sha256:09d690568d8aa0923653f4aca8b4374ab636b3efea280dae3b227f4467c2ffb4

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 3 (3 not yet set) |
| Open questions | 2 |
| Marks | 3, on FR-01, FR-02, FR-03 |
| Estimates pending | 3 (from engineering) |
| Sources | internal\_note\_2026-11-25.md |

## Background

> RC-2026-0142 was approved on 29 October 2026 and set the group scope. [E1]

> The earlier case, RC-2026-0098, set the scope for the Pune entity only. [E1]

> Arjun's "logging only until the end of March" is the Pune exception from RC-2026-0098. [E1]


## Constraints

> Allowing it for one team means a new rule, and Globex would have to sanction it on their side first. [E1]


## Dependencies

> Paste control with data profiles is ticket DLP-544. [E1]


## Requirements

### FR-01: Block Restricted data

> The solution shall block Restricted data for internal tools, as set by the approved group requirement.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The approved group requirement for internal tools says Restricted data is blocked. [E1]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-01 'block Restricted data for internal tools, as set by the approved group requirement' does not say whether it covers DevAssist in Pune, which has a logging-only exception until the end of March. This is open question T1-n6.

### FR-02: Block source-code uploads

> The solution shall block source-code uploads for everyone.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. Priya states that source-code upload blocking is live for everyone. [E1]

**Therefore:** The control is described as covering everyone. It is written as a requirement without asserting that it is already live, because the lookups did not confirm the current state.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Unconfirmed basis:** FR-02 'block source-code uploads for everyone' rests on 'Priya thinks source-code upload blocking is live for everyone', and the lookups did not confirm it.

### FR-03: Weekly summary user ranking

> The solution shall rank users in the weekly summary.

| | |
| --- | --- |
| User need | Priya asked for a weekly summary that ranks users. |
| Criticality | Not set (no source states it) |

**Why**

1. The weekly summary Priya asked for ranks users. [E1]

**Therefore:** The solution shall rank users in the weekly summary, as the quoted part states. The ranking criteria are not stated and are an open item.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-03 'shall rank users in the weekly summary' gives no ranking criterion, so two engineers would rank by different measures.

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | Allowing it for one team means a new rule, and Globex would have to sanction it on their side first. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E1] |
| Q2 | Someone needs to say which one applies to DevAssist in Pune. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E1] |

## Notes from the checks

- Topic T4 has neither a requirement nor an open question.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 | "The approved group requirement for internal tools says Restricted data is blocked." |
