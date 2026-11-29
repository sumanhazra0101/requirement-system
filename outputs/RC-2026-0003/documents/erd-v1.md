# Engineering Requirements Document: ai and security for Globex

**Case** RC-2026-0003 · **Document** erd-RC-2026-0003 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 29 Nov 2026, 23:40 UTC  
**Content hash** sha256:64cc0c6f95fd03035d4da0a9f7b7d984313744446010d31108f8eb12a6b9ad84

## How to read this document

Each requirement gives what engineering must build, how it will be accepted, and **why** it exists. *Why* cites only the evidence listed at the end. Estimates are left empty on purpose: they come from engineering, never from the case material.

## Summary

| | |
| --- | --- |
| Requirements | 3 functional |
| With acceptance criteria | 3 of 3 |
| Estimates pending | FR-01, FR-02, FR-03 |
| Tracked in tickets | none |

## Requirements

### FR-01: Block Restricted data

| | |
| --- | --- |
| Type | FR |
| Details | Enforcement: blocked |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- When Restricted data is submitted to an internal tool covered by the approved group requirement, the request is blocked.

**Why:** The approved group requirement for internal tools says Restricted data is blocked [E1].

**Marks:** ⚠ Ambiguous

### FR-02: Block source-code uploads

| | |
| --- | --- |
| Type | FR |
| Details | User group: everyone |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- A user in any user group who attempts to upload a source-code file is blocked.
- The block applies equally to every user, with no user excluded.

**Why:** Priya states that source-code upload blocking is live for everyone [E1].

**Marks:** ⚠ Unconfirmed basis

### FR-03: Weekly summary user ranking

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria** (proposed from the evidence, to confirm with the requirement owner)

- The weekly summary lists users in rank order.
- Each user listed in the weekly summary shows a rank position.

**Why:** The weekly summary Priya asked for ranks users [E1].

**Marks:** ⚠ Ambiguous

## Open items

- Q1: Allowing it for one team means a new rule, and Globex would have to sanction it on their side first. [E1]
- Q2: Someone needs to say which one applies to DevAssist in Pune. [E1]
- Estimates for all three requirements.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 | "The approved group requirement for internal tools says Restricted data is blocked." |
