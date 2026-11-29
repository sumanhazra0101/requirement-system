# Business Requirements Document: security and prduct

**Case** test15 · **Document** brd-test15 · **Version** 2 · **Round** 1  
**Status: APPROVED** by Requirement owner in round 1, 29 Nov 2026, 17:45 UTC · Generated 29 Nov 2026, 17:41 UTC  
**Content hash** sha256:d0be28e73e78484caedeb67c07019d109ba16bca45c91252f7924731c1baa7de

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 37 (35 not yet set, 2 must) |
| Open questions | 6 |
| Marks | 31, on FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-26, FR-27, FR-32, FR-34, NFR-04, NFR-05 |
| Estimates pending | 37 (from engineering) |
| Sources | PRD v0.3 |

## Requirements

### FR-01: Service scope: users and access paths

> The service covers employees and contractors of Globex Bank AG and its Pune and Mumbai units who reach GenAI tools from Globex devices or through Prisma Browser.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The scope statement names the covered users and access paths. [E1]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-02: Contractor laptops via Prisma Browser

> Contractors on vendor-owned laptops (about 2,800) are covered through Prisma Browser.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. Contractors on vendor-owned laptops are reached through Prisma Browser. [E2]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-03: Linux developer workstations via Prisma Browser

> Linux developer workstations (about 600) are covered through Prisma Browser.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. Linux developer workstations are reached through Prisma Browser. [E3]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-04: Mobile devices to be assessed

> Corporate iPhones (about 16,500) and personal phones with Outlook and Teams (about 7,000) are to be assessed.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. Mobile devices are listed as to be assessed. [E4]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-05: Native desktop apps out of v0.3

> Native desktop apps (ChatGPT for macOS and Windows) are not assessed in v0.3.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member quote excludes native desktop apps from v0.3. [E5]

**Checks**

- Not verified against a live system

### FR-06: Coverage of all GenAI apps

> Coverage extends to all GenAI apps.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. Coverage is stated as all GenAI apps. [E6]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-07: Coding-assistant plugin evaluation tracking

> The coding-assistant plugin evaluation is tracked as DLP-517.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |
| Tracked in | DLP-517 |

**Why**

1. The plugin evaluation carries the tracking ID DLP-517. [E7]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-08: Detect credentials and keys

> The system shall detect credentials and keys (API keys, passwords, private keys) in uploads and prompts.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member asks for detection of credentials and keys in uploads and prompts. [E8]
2. The confirmed result lists credentials as Restricted data. [F1]

**Therefore:** Detection of credentials and keys in uploads and prompts is required.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-09: Block source code uploads to GenAI tools

> The system shall block uploads of source code to GenAI tools, including through Prisma Browser extension upload blocking (DLP-482).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |
| Tracked in | DLP-482 |

**Why**

1. The member asks to block source code uploads to GenAI tools and names the tracking item. [E9]
2. A second member names the Prisma Browser extension upload blocking under the same item. [E7]
3. The confirmed result lists payment-service source code as Restricted data. [F1]

**Therefore:** Source code uploads are blocked, with DLP-482 as the tracking item and Prisma Browser extension upload blocking as the mechanism.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-10: Detect customer records by exact data match

> The system shall detect customer records by exact data match against a hashed copy of the customer master (9.4 million rows, 14 columns).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member specifies exact data match against a hashed copy of the customer master, with its size. [E10]
2. A second member confirms the hashed form of the customer master. [E11]

**Therefore:** Exact data match runs against a hashed copy of the customer master.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-11: Detect card numbers

> The system shall detect card numbers (PAN) in uploads and prompts.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member asks for detection of card numbers (PAN) in uploads and prompts. [E12]
2. The confirmed result lists card numbers as Restricted data. [F1]

**Therefore:** Card number (PAN) detection in uploads and prompts is required.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-12: Detect term sheets and credit-memo templates

> The system shall detect term sheets and credit-memo templates by document fingerprint.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member asks for fingerprint-based detection of these documents. [E13]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-13: Inspect all uploads including images

> The system shall inspect all uploads, including images inside documents, and shall inspect screenshots in German like any other upload.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. All uploads are inspected, including images inside documents. [E14]
2. German screenshots get the same inspection. [E15]

**Therefore:** Upload inspection covers images in documents and German screenshots.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-14: Detect sensitive data in prompts and answers

> The system shall detect sensitive data in prompts and answers.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member asks for detection in both prompts and answers. [E16]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-15: Warning page with justification for Confidential data

> When Confidential data is sent to a tolerated tool, the system shows a warning page on which the user enters a justification.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer describes the warning page and the justification. [E17]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-15 'sent to a tolerated tool': 'tolerated' is not defined and is not tied to sanctioned or unsanctioned.
- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-16: Action set by Purview label

> The action taken on data sent out is set by its Microsoft Purview label (Public, Internal, Confidential, Restricted), following the per-label action table under CP-17 Data Egress Control v4.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. CP-17 and the four Purview labels apply. [E18]
2. Table row for Restricted. [E19]
3. Table row for Confidential. [E19]
4. Table row for Internal. [E19]
5. Table row for Public. [E19]

**Therefore:** The action for each label is taken from the table rows, under the CP-17 control.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Ambiguous:** FR-16 'following the per-label action table': the table's three action columns are never defined in the sources, so which column applies to which tool or channel is unclear.
- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-17: Log-only default in phase 1

> In phase 1 the default action is log only. Blocking is switched on per rule once the pilot teams have reviewed the hits.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer sets the phase 1 default and how blocking is switched on. [E20]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-18: Mask sensitive data and pass the rest of the prompt

> The business asks to mask sensitive data and let the rest of the prompt through.

| | |
| --- | --- |
| User need | Users keep their prompt working while the sensitive data in it is masked. |
| Criticality | Not set (no source states it) |

**Why**

1. The business states this ask. [E21]

**Checks**

- Not verified against a live system

### FR-19: Rules apply to unsanctioned GenAI tools

> The rules apply to every GenAI tool that Globex has not sanctioned, unless a rule says otherwise.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requester states the scope of the rules. [E22]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-20: Personal accounts of sanctioned apps count as unsanctioned

> Personal accounts of sanctioned apps are treated as unsanctioned.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requester states how personal accounts of sanctioned apps are classified. [E23]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-21: Allow ChatGPT Enterprise tenant, block personal ChatGPT accounts

> The ChatGPT Enterprise tenant is allowed and personal ChatGPT accounts are blocked.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requester asks to allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts. [E24]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-22: Same tenant/personal split for other GenAI apps

> The same treatment as for ChatGPT, allowing the corporate tenant and blocking personal accounts, applies to Microsoft Copilot, Gemini and Claude, and to other similar apps.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The requirement extends the ChatGPT treatment to other named apps. [E25]
2. The ChatGPT treatment it refers to. [E24]

**Therefore:** Joining the two steps: the allow-tenant, block-personal treatment applies to Microsoft Copilot, Gemini, Claude and similar apps.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Unconfirmed basis:** FR-22 'applies to Microsoft Copilot, Gemini and Claude, and to other similar apps': no finding confirms these apps can allow the corporate tenant while blocking personal accounts.
- ⚠ **No acceptance criteria:** The re-drafted requirement failed the checks: no\_new\_facts\_in\_inference.

### FR-23: Enforcement platform

> Enforcement uses Enterprise DLP data profiles behind AI Access Security, Prisma Access and Prisma Browser, managed by Northwind.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The part states the enforcement platform and who manages it. [E26]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-24: Inline inspection of managed endpoints

> Managed Windows laptops (Edge) and macOS are inspected inline through Prisma Access, chained behind the existing Blue Coat proxy during the transition.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The part states the inline inspection path for managed endpoints. [E27]
2. The research result confirms the same source. [F2]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-25: Data-centre firewall estate

> The data-centre firewalls are PA-5400 pairs in Frankfurt and Pune, running PAN-OS 11.1 and managed by Panorama.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The source describes the existing firewall estate. [E28]

**Checks**

- Not verified against a live system

### FR-26: GenAI decryption policy

> A decryption policy for GenAI traffic is configured with non-file inspection enabled.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The part lists this decryption policy. [E11]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-27: Directory groups for contractors

> Directory groups are provided for contractors.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The part lists directory groups for contractors. [E11]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-28: PAN-OS upgrade for ChatGPT file inspection

> PAN-OS is upgraded to 11.2.4 or later to support ChatGPT file inspection. The current version is 11.1.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The source names the required upgrade and its purpose. [E29]
2. The source gives the current version. [E28]

**Therefore:** The firewalls run 11.1 today, so reaching 11.2.4 or later requires an upgrade.

**Checks**

- Not verified against a live system

### FR-29: Internal tool prompts and uploads: logged, not blocked

> Prompts and uploads to internal tools are logged and not blocked.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The customer states how prompts and uploads to internal tools are handled. [E30]

**Checks**

- Not verified against a live system

### FR-30: Email DLP covered by RC-2026-0098

> Email DLP is out of scope for this case because it is covered by case RC-2026-0098 (Exchange Online outbound inspection).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |
| Tracked in | RC-2026-0098 |

**Why**

1. The customer states that email DLP is covered by another case. [E31]

**Checks**

- Not verified against a live system

### FR-31: USB and printing covered by the endpoint DLP project

> USB and printing are out of scope for this case because they are covered by the endpoint DLP project.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |
| Tracked in | endpoint DLP project |

**Why**

1. The customer states that USB and printing are covered by another project. [E32]

**Checks**

- Not verified against a live system

### FR-32: Pilot with 200 developers

> The solution shall be piloted with about 200 developers, half in Frankfurt and half in Pune, from the second half of November 2026.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The pilot size, locations and start are stated in the source. [E33]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-33: Group-wide rollout window in 2027

> The solution shall be rolled out group-wide in 2027, after the PAN-OS upgrade and before DPDP Phase III (May 2027).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The source states the rollout year and its two sequencing constraints. [E34]

**Checks**

- Not verified against a live system

### FR-34: AI literacy training

> An AI literacy module shall be provided to every user of a sanctioned tool (EU AI Act Article 4).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The training scope and the EU AI Act Article 4 basis are stated in the source. [E35]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### NFR-01: Real-time inspection

> The system shall inspect prompts and uploads in real time.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The member requires real-time inspection of prompts and uploads. No latency figure is stated. [E36]

**Checks**

- Not verified against a live system

### NFR-04: Fast inspection

> Inspection must be fast.

| | |
| --- | --- |
| Criticality | Must |

**Why**

1. The source states speed as a must. No target value is given. [E37]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Vague terms:** NFR-04 uses vague terms: "fast"

### NFR-05: User-friendly block page

> The block page must be user-friendly.

| | |
| --- | --- |
| Criticality | Must |

**Why**

1. The source states a user-friendly block page as a must. No measure of 'user-friendly' is given. [E37]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **Vague terms:** NFR-05 uses vague terms: "user-friendly"

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | Corporate iPhones (about 16,500) and personal phones with Outlook and Teams (about 7,000): to be assessed. | PRD v0.3, Scope > Channels and devices, line 75 [E4] |
| Q2 | Contractors on vendor laptops: block or warn? | PRD v0.3, Open questions, line 133 [E38] |
| Q3 | Coding-assistant plugins in the IDE: in scope? | PRD v0.3, Open questions, line 143 [E39] |
| Q4 | Prompts longer than the inspection limit are handled as needed. | PRD v0.3, Scope > Channels and devices, line 77 [E40] |
| Q5 | Works council: is a works agreement needed before the pilot? | PRD v0.3, Open questions, line 137 [E41] |
| Q6 | Retention of logs and snippets: DPO and Legal to agree. | PRD v0.3, Open questions, line 139 [E42] |

## Notes from the checks

- Topic T1 has neither a requirement nor an open question.
- FR-06 'Coverage extends to all GenAI apps' vs FR-05 'Native desktop apps (ChatGPT for macOS and Windows) are not assessed in v0.3'.
- FR-09 'shall block uploads of source code' (and FR-21 'personal ChatGPT accounts are blocked') vs FR-17 'In phase 1 the default action is log only'. FR-09 and FR-21 do not say they apply only after blocking is switched on.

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
