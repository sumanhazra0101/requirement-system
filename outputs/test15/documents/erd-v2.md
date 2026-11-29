# Engineering Requirements Document: security and prduct

**Case** test15 · **Document** erd-test15 · **Version** 2 · **Round** 1  
**Status: APPROVED** by Requirement owner in round 1, 29 Nov 2026, 17:45 UTC · Generated 29 Nov 2026, 17:41 UTC  
**Content hash** sha256:d9478619b469bf6cf6f73354bf2d7168a830bfc9b2ab3cbcd44942495eaa2620

## How to read this document

Each requirement gives what engineering must build, how it will be accepted, and **why** it exists. *Why* cites only the evidence listed at the end. Estimates are left empty on purpose: they come from engineering, never from the case material.

## Summary

| | |
| --- | --- |
| Requirements | 34 functional, 3 non-functional |
| With acceptance criteria | 0 of 37 (FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25, FR-26, FR-27, FR-28, FR-29, FR-30, FR-31, FR-32, FR-33, FR-34, NFR-01, NFR-04, NFR-05 have none: no source states the expected behaviour) |
| Estimates pending | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25, FR-26, FR-27, FR-28, FR-29, FR-30, FR-31, FR-32, FR-33, FR-34, NFR-01, NFR-04, NFR-05 |
| Tracked in tickets | FR-07 → DLP-517 · FR-09 → DLP-482 · FR-30 → RC-2026-0098 · FR-31 → endpoint DLP project |

## Requirements

### FR-01: Service scope: users and access paths

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The scope statement names the covered users and access paths [E1].

**Marks:** ⚠ No acceptance criteria

### FR-02: Contractor laptops via Prisma Browser

| | |
| --- | --- |
| Type | FR |
| Details | Channel: Prisma Browser · User group: Contractors on vendor-owned laptops |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** Contractors on vendor-owned laptops are reached through Prisma Browser [E2].

**Marks:** ⚠ No acceptance criteria

### FR-03: Linux developer workstations via Prisma Browser

| | |
| --- | --- |
| Type | FR |
| Details | Channel: Prisma Browser |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** Linux developer workstations are reached through Prisma Browser [E3].

**Marks:** ⚠ No acceptance criteria

### FR-04: Mobile devices to be assessed

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** Mobile devices are listed as to be assessed [E4].

**Marks:** ⚠ No acceptance criteria

### FR-05: Native desktop apps out of v0.3

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member quote excludes native desktop apps from v0.3 [E5].

### FR-06: Coverage of all GenAI apps

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** Coverage is stated as all GenAI apps [E6].

**Marks:** ⚠ No acceptance criteria

### FR-07: Coding-assistant plugin evaluation tracking

| | |
| --- | --- |
| Type | FR |
| Details | Tracked in DLP-517 |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The plugin evaluation carries the tracking ID DLP-517 [E7].

**Marks:** ⚠ No acceptance criteria

### FR-08: Detect credentials and keys

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member asks for detection of credentials and keys in uploads and prompts [E8]. The confirmed result lists credentials as Restricted data [F1].

**Marks:** ⚠ No acceptance criteria

### FR-09: Block source code uploads to GenAI tools

| | |
| --- | --- |
| Type | FR |
| Details | Tracked in DLP-482 |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member asks to block source code uploads to GenAI tools and names the tracking item [E9]. A second member names the Prisma Browser extension upload blocking under the same item [E7]. The confirmed result lists payment-service source code as Restricted data [F1].

**Marks:** ⚠ No acceptance criteria

### FR-10: Detect customer records by exact data match

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member specifies exact data match against a hashed copy of the customer master, with its size [E10]. A second member confirms the hashed form of the customer master [E11].

**Marks:** ⚠ No acceptance criteria

### FR-11: Detect card numbers

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member asks for detection of card numbers (PAN) in uploads and prompts [E12]. The confirmed result lists card numbers as Restricted data [F1].

**Marks:** ⚠ No acceptance criteria

### FR-12: Detect term sheets and credit-memo templates

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member asks for fingerprint-based detection of these documents [E13].

**Marks:** ⚠ No acceptance criteria

### FR-13: Inspect all uploads including images

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** All uploads are inspected, including images inside documents [E14]. German screenshots get the same inspection [E15].

**Marks:** ⚠ No acceptance criteria

### FR-14: Detect sensitive data in prompts and answers

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member asks for detection in both prompts and answers [E16].

**Marks:** ⚠ No acceptance criteria

### FR-15: Warning page with justification for Confidential data

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The customer describes the warning page and the justification [E17].

**Marks:** ⚠ Ambiguous · ⚠ No acceptance criteria

### FR-16: Action set by Purview label

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** CP-17 and the four Purview labels apply [E18]. Table row for Restricted [E19]. Table row for Confidential [E19]. Table row for Internal [E19]. Table row for Public [E19].

**Marks:** ⚠ Ambiguous · ⚠ No acceptance criteria

### FR-17: Log-only default in phase 1

| | |
| --- | --- |
| Type | FR |
| Details | Enforcement: log only |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The customer sets the phase 1 default and how blocking is switched on [E20].

**Marks:** ⚠ No acceptance criteria

### FR-18: Mask sensitive data and pass the rest of the prompt

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The business states this ask [E21].

### FR-19: Rules apply to unsanctioned GenAI tools

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The requester states the scope of the rules [E22].

**Marks:** ⚠ No acceptance criteria

### FR-20: Personal accounts of sanctioned apps count as unsanctioned

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The requester states how personal accounts of sanctioned apps are classified [E23].

**Marks:** ⚠ No acceptance criteria

### FR-21: Allow ChatGPT Enterprise tenant, block personal ChatGPT accounts

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The requester asks to allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts [E24].

**Marks:** ⚠ No acceptance criteria

### FR-22: Same tenant/personal split for other GenAI apps

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The requirement extends the ChatGPT treatment to other named apps [E25]. The ChatGPT treatment it refers to [E24].

**Marks:** ⚠ Unconfirmed basis · ⚠ No acceptance criteria

### FR-23: Enforcement platform

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The part states the enforcement platform and who manages it [E26].

**Marks:** ⚠ No acceptance criteria

### FR-24: Inline inspection of managed endpoints

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The part states the inline inspection path for managed endpoints [E27]. The research result confirms the same source [F2].

**Marks:** ⚠ No acceptance criteria

### FR-25: Data-centre firewall estate

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The source describes the existing firewall estate [E28].

### FR-26: GenAI decryption policy

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The part lists this decryption policy [E11].

**Marks:** ⚠ No acceptance criteria

### FR-27: Directory groups for contractors

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The part lists directory groups for contractors [E11].

**Marks:** ⚠ No acceptance criteria

### FR-28: PAN-OS upgrade for ChatGPT file inspection

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The source names the required upgrade and its purpose [E29]. The source gives the current version [E28].

### FR-29: Internal tool prompts and uploads: logged, not blocked

| | |
| --- | --- |
| Type | FR |
| Details | Enforcement: logged and not blocked |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The customer states how prompts and uploads to internal tools are handled [E30].

### FR-30: Email DLP covered by RC-2026-0098

| | |
| --- | --- |
| Type | FR |
| Details | Tracked in RC-2026-0098 |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The customer states that email DLP is covered by another case [E31].

### FR-31: USB and printing covered by the endpoint DLP project

| | |
| --- | --- |
| Type | FR |
| Details | Tracked in endpoint DLP project |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The customer states that USB and printing are covered by another project [E32].

### FR-32: Pilot with 200 developers

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The pilot size, locations and start are stated in the source [E33].

**Marks:** ⚠ No acceptance criteria

### FR-33: Group-wide rollout window in 2027

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The source states the rollout year and its two sequencing constraints [E34].

### FR-34: AI literacy training

| | |
| --- | --- |
| Type | FR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The training scope and the EU AI Act Article 4 basis are stated in the source [E35].

**Marks:** ⚠ No acceptance criteria

### NFR-01: Real-time inspection

| | |
| --- | --- |
| Type | NFR |
| Details | none |
| Criticality | Not set |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The member requires real-time inspection of prompts and uploads. No latency figure is stated [E36].

### NFR-04: Fast inspection

| | |
| --- | --- |
| Type | NFR |
| Details | none |
| Criticality | Must |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The source states speed as a must. No target value is given [E37].

**Marks:** ⚠ Vague terms

### NFR-05: User-friendly block page

| | |
| --- | --- |
| Type | NFR |
| Details | none |
| Criticality | Must |
| Estimate | Pending (engineering) |

**Acceptance criteria:** none yet (no source states the expected behaviour).

**Why:** The source states a user-friendly block page as a must. No measure of 'user-friendly' is given [E37].

**Marks:** ⚠ Vague terms

## Open items

- Q1: Corporate iPhones (about 16,500) and personal phones with Outlook and Teams (about 7,000): to be assessed. [E4]
- Q2: Contractors on vendor laptops: block or warn? [E38]
- Q3: Coding-assistant plugins in the IDE: in scope? [E39]
- Q4: Prompts longer than the inspection limit are handled as needed. [E40]
- Q5: Works council: is a works agreement needed before the pilot? [E41]
- Q6: Retention of logs and snippets: DPO and Legal to agree. [E42]
- Estimates for all 37 requirements.
- FR-01: acceptance criteria.
- FR-02: acceptance criteria.
- FR-03: acceptance criteria.
- FR-04: acceptance criteria.
- FR-06: acceptance criteria.
- FR-07: acceptance criteria.
- FR-08: acceptance criteria.
- FR-09: acceptance criteria.
- FR-10: acceptance criteria.
- FR-11: acceptance criteria.
- FR-12: acceptance criteria.
- FR-13: acceptance criteria.
- FR-14: acceptance criteria.
- FR-15: acceptance criteria.
- FR-16: acceptance criteria.
- FR-17: acceptance criteria.
- FR-19: acceptance criteria.
- FR-20: acceptance criteria.
- FR-21: acceptance criteria.
- FR-22: acceptance criteria.
- FR-23: acceptance criteria.
- FR-24: acceptance criteria.
- FR-26: acceptance criteria.
- FR-27: acceptance criteria.
- FR-32: acceptance criteria.
- FR-34: acceptance criteria.

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | PRD v0.3, Scope, line 32 | "The service covers employees and contractors of Globex Bank AG and its Pune and Mumbai units who reach GenAI tools from Globex devices or through Prisma Browser." |
| E2 | PRD v0.3, Scope > Channels and devices, line 71 | "Contractors on vendor-owned laptops (about 2,800): Prisma Browser." |
| E3 | PRD v0.3, Scope > Channels and devices, line 73 | "Linux developer workstations (about 600): Prisma Browser." |
| E4 | PRD v0.3, Scope > Channels and devices, line 75 | "Corporate iPhones (about 16,500) and personal phones with Outlook and Teams (about 7,000): to be assessed." |
| E5 | PRD v0.3, Scope > Exclusions and references, line 89 | "Native desktop apps (ChatGPT for macOS and Windows) are not assessed in v0.3." |
| E6 | PRD v0.3, Non-functional requirements, line 105 | "Coverage: all GenAI apps." |
| E7 | PRD v0.3, Dependencies, line 155 | "coding-assistant plugin evaluation (DLP-517)" |
| E8 | PRD v0.3, Scope > Enforcement, line 44 | "Detect credentials and keys (API keys, passwords, private keys) in uploads and prompts." |
| E9 | PRD v0.3, Scope > Enforcement, line 46 | "Block uploads of source code to GenAI tools (tracked in DLP-482)." |
| E10 | PRD v0.3, Scope > Enforcement, line 48 | "Detect customer records by exact data match against a hashed copy of the customer master (9.4 million rows, 14 columns)." |
| E11 | PRD v0.3, Dependencies, line 147 | "hashed customer master" |
| E12 | PRD v0.3, Scope > Enforcement, line 50 | "Detect card numbers (PAN) in uploads and prompts." |
| E13 | PRD v0.3, Scope > Enforcement, line 52 | "Detect term sheets and credit-memo templates by document fingerprint." |
| E14 | PRD v0.3, Scope > Enforcement, line 54 | "Inspect all uploads, including images inside documents." |
| E15 | PRD v0.3, Scope > Exclusions and references, line 85 | "Screenshots in German are inspected like any other upload." |
| E16 | PRD v0.3, Non-functional requirements, line 111 | "Detect sensitive data in prompts and answers." |
| E17 | PRD v0.3, Scope > Enforcement, line 56 | "Confidential data sent to a tolerated tool shows a warning page; the user enters a justification." |
| E18 | PRD v0.3, Goals, line 28 | "CP-17 Data Egress Control v4 and the Microsoft Purview labels (Public, Internal, Confidential, Restricted) apply." |
| E19 | PRD v0.3, Scope > Enforcement, line 58 | "Restricted \| Allow and log \| Block \| Block" |
| E20 | PRD v0.3, Rollout, line 127 | "Default action in phase 1: log only. Blocking is switched on per rule once the pilot teams have reviewed the hits." |
| E21 | PRD v0.3, Open questions, line 145 | "the business asks to mask sensitive data and let the rest of the prompt through" |
| E22 | PRD v0.3, Scope > Enforcement, line 40 | "Rules apply to every GenAI tool that Globex has not sanctioned, unless a rule says otherwise." |
| E23 | PRD v0.3, Scope > Enforcement, line 42 | "Personal accounts of sanctioned apps count as unsanctioned." |
| E24 | PRD v0.3, Scope > Accounts and tenants, line 79 | "Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts." |
| E25 | PRD v0.3, Scope > Accounts and tenants, line 83 | "The same for Microsoft Copilot, Gemini, Claude, etc." |
| E26 | PRD v0.3, Scope > Enforcement, line 36 | "Enforcement uses Enterprise DLP data profiles behind AI Access Security, Prisma Access and Prisma Browser, managed by Northwind." |
| E27 | PRD v0.3, Scope > Channels and devices, line 65 | "Managed Windows laptops (Edge) and macOS: inline inspection through Prisma Access, chained behind the existing Blue Coat proxy during the transition." |
| E28 | PRD v0.3, Scope > Channels and devices, line 69 | "Data-centre firewalls: PA-5400 pairs in Frankfurt and Pune, PAN-OS 11.1, Panorama-managed." |
| E29 | PRD v0.3, Dependencies, line 153 | "PAN-OS upgrade to 11.2.4 or later (ChatGPT file inspection)" |
| E30 | PRD v0.3, Internal tools, line 97 | "Prompts and uploads to internal tools are logged and not blocked." |
| E31 | PRD v0.3, Out of scope, line 117 | "Email DLP: covered by case RC-2026-0098 (Exchange Online outbound inspection)." |
| E32 | PRD v0.3, Out of scope, line 121 | "USB and printing: covered by the endpoint DLP project." |
| E33 | PRD v0.3, Rollout, line 123 | "Pilot: about 200 developers, half in Frankfurt and half in Pune, from the second half of November 2026." |
| E34 | PRD v0.3, Rollout, line 129 | "Group-wide rollout in 2027, after the PAN-OS upgrade and before DPDP Phase III (May 2027)." |
| E35 | PRD v0.3, Rollout, line 131 | "Training: an AI literacy module for every user of a sanctioned tool (EU AI Act Article 4)." |
| E36 | PRD v0.3, Non-functional requirements, line 101 | "Real-time inspection of prompts and uploads." |
| E37 | PRD v0.3, Non-functional requirements, line 113 | "Inspection must be fast, and the block page must be user-friendly." |
| E38 | PRD v0.3, Open questions, line 133 | "Contractors on vendor laptops: block or warn?" |
| E39 | PRD v0.3, Open questions, line 143 | "Coding-assistant plugins in the IDE: in scope?" |
| E40 | PRD v0.3, Scope > Channels and devices, line 77 | "Prompts longer than the inspection limit are handled as needed." |
| E41 | PRD v0.3, Open questions, line 137 | "Works council: is a works agreement needed before the pilot?" |
| E42 | PRD v0.3, Open questions, line 139 | "Retention of logs and snippets: DPO and Legal to agree." |
| F1 | PRD v0.3, Goals, line 22, read 29 Nov 2026 17:34 UTC | "Stop Restricted data (bulk customer data, card numbers, credentials, payment-service source code, inside information) reaching GenAI tools that Globex has not sanctioned." |
| F2 | PRD v0.3, Scope > Channels and devices, line 65 | "Managed Windows laptops (Edge) and macOS: inline inspection through Prisma Access, chained behind the existing Blue Coat proxy during the transition." |
