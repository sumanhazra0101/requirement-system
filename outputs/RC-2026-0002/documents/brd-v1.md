# Business Requirements Document: ai and security for Globex

**Case** RC-2026-0002 · **Document** brd-RC-2026-0002 · **Version** 1 · **Round** 1  
**Status: DRAFT, awaiting review** · Generated 29 Nov 2026, 22:36 UTC  
**Content hash** sha256:64869b6cdf5cdf14d0fd5c691b8c3d2099a6910fa4b65afef142cfd3dfd61acd

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 2 (2 not yet set) |
| Open questions | 3 |
| Marks | 3, on FR-01, FR-02 |
| Estimates pending | 2 (from engineering) |
| Sources | internal\_note\_2026-11-25.md |

## Requirements

### FR-01: Paste control with data profiles

> The solution shall provide paste control with data profiles, tracked as ticket DLP-544.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |
| Tracked in | DLP-544 |

**Why**

1. The customer's note names paste control with data profiles as a piece of work tracked under ticket DLP-544. [E1]

**Therefore:** The topic is about DLP controls, and the ticket names paste control with data profiles as a control to deliver. So the solution is expected to provide it, with DLP-544 as its tracking reference.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Unconfirmed basis:** FR-01 'shall provide paste control with data profiles' rests on 'the solution is expected to provide it', inferred from 'Paste control with data profiles is ticket DLP-544.'

### FR-02: Weekly summary ranking users

> The solution shall provide a weekly summary that ranks users.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer says the weekly summary ranks users. [E1]

**Therefore:** A summary that ranks users must be produced every week, so the solution shall provide it. The past-case lookup found no record, so nothing more about the ranking is assumed.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-02 'ranks users' gives no ranking basis, and the acceptance criterion 'lists users in ranked order' gives no sort key or direction.
- ⚠ **Ambiguous:** FR-02 'A summary is produced once for each week' does not define a week boundary or time zone.

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | Someone needs to say which one applies to DevAssist in Pune. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E1] |
| Q2 | Globex would have to sanction it on their side first. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E1] |
| Q3 | Teams desktop is new in the email of 26 November. | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 [E1] |

## Notes from the checks

- Topic T5 has neither a requirement nor an open question.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | internal\_note\_2026-11-25.md, Internal note: Globex follow-up (Northwind Cyber only), line 8 | "Paste control with data profiles is ticket DLP-544." |
