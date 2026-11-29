---
title: "PRD: GenAI data loss prevention for Globex Bank"
document_id: NW-PRD-GLX-007
version: 0.4 (draft, supersedes v0.3)
status: Draft for discussion, not approved
author: Leo Martins, Solutions Engineer, Northwind Cyber (u-1042)
owner: Daniel Ortiz, Director of Product, Northwind Cyber
requester: Sophie Laurent, COO Retail Banking, Globex Bank AG
customer: Globex Bank AG (account crm-acc-00731)
created: 2026-10-02
updated: 2026-10-20 (after the 14 Oct call and the 20 Oct email thread)
reviewers: Tomasz Nowak (network security, Globex), Hannah Fischer (end-user computing, Globex), Ines Carvalho (DLP engineering, Northwind)
priorities: "Must = needed for the pilot; Should = needed for the group rollout; Could = desirable"
---

# 1. Background

Globex Bank AG is a Frankfurt-headquartered universal bank (retail banking and card issuing, corporate banking, brokerage) operating in Germany, the Netherlands, Ireland and Poland, with a technology and operations centre in Pune and a branch in Mumbai. It has about 38,000 employees and 6,500 contractors; about 5,200 people write code.

Staff use public GenAI tools daily. The Blue Coat proxy saw 71 distinct GenAI apps in September 2026. Industry data puts the average at about 66 apps per organisation, with source code the largest category of GenAI data-policy violations (42%, Netskope 2026).

In September 2026 a Pune developer pasted a payment-service configuration file containing an API key into a personal ChatGPT account. It was found days later in the proxy logs. The board asked: can we prove what left?

The ChatGPT URL category has been blocked on the proxy since March 2023, with an exception group of 1,900 users. The block covers only managed laptops that use the proxy.

# 2. Goals

- G1. Stop Restricted data (bulk customer data, card numbers, credentials, payment-service source code, inside information) reaching GenAI tools that Globex has not sanctioned.
- G2. Show the CISO which GenAI tools are used, by whom and with how much data.
- G3. Keep the sanctioned tools (ChatGPT Enterprise, Microsoft 365 Copilot, GitHub Copilot Business) easy to use.

Constraints: CP-17 Data Egress Control v4 and the Microsoft Purview labels (Public, Internal, Confidential, Restricted) apply.

Success measure for the pilot: no Restricted data reaching an unsanctioned GenAI tool, and help-desk tickets about the service below 2% of pilot users per week.

# 3. Scope

The service covers employees and contractors of Globex Bank AG and its Pune and Mumbai units who reach GenAI tools from Globex devices or through Prisma Browser.

## 3.1 Enforcement

Enforcement uses Enterprise DLP data profiles behind AI Access Security, Prisma Access and Prisma Browser, managed by Northwind.

FR-01 Rules apply to every GenAI tool that Globex has not sanctioned, unless a rule says otherwise. Owner: Leo Martins. Priority: Must.

FR-02 Personal accounts of sanctioned apps count as unsanctioned. Owner: Leo Martins. Priority: Must.

FR-03 Detect credentials and keys (API keys, passwords, private keys) in uploads and prompts. Owner: Ines Carvalho. Priority: Must.

FR-04 Block uploads of source code to GenAI tools (tracked in DLP-482). Owner: Ines Carvalho. Priority: Must.

FR-05 Detect customer records by exact data match against a hashed copy of the customer master (9.4 million rows, 14 columns). Owner: Ines Carvalho, with the hashed extract from Globex data management. Priority: Should.

FR-06 Detect card numbers (PAN) in uploads and prompts. Owner: Ines Carvalho. Priority: Must.

FR-07 Detect term sheets and credit-memo templates by document fingerprint. Owner: Raj Patel (test sample), Ines Carvalho. Priority: Could.

FR-08 Inspect all uploads, including images inside documents. Owner: Ines Carvalho. Priority: Should.

FR-09 Confidential data sent to a tolerated tool shows a warning page; the user enters a justification. Owner: Leo Martins. Priority: Should.

| Data class | Sanctioned tools | Tolerated tools | Unsanctioned tools |
| --- | --- | --- | --- |
| Restricted | Allow and log | Block | Block |
| Confidential | Allow and log | Warn with justification | Block |
| Internal | Allow | Allow and log | Warn |
| Public | Allow | Allow | Allow |

## 3.2 Channels and devices

FR-10 Managed Windows laptops (Edge) and macOS: inline inspection through Prisma Access, chained behind the existing Blue Coat proxy during the transition. Owner: Tomasz Nowak (Globex). Priority: Must.

Data-centre firewalls: PA-5400 pairs in Frankfurt and Pune, PAN-OS 11.1, Panorama-managed.

FR-11 Contractors on vendor-owned laptops (about 2,800): Prisma Browser. Owner: Hannah Fischer (Globex). Priority: Should.

FR-12 Linux developer workstations (about 600): Prisma Browser. Owner: Hannah Fischer (Globex). Priority: Should.

FR-13 Mobile: corporate iPhones (about 16,500) are in scope for the ChatGPT and Copilot apps. Personal phones with Outlook and Teams (about 7,000) are out of scope. Owner: Hannah Fischer (Globex). Priority: Should.

FR-14 Prompts longer than the inspection limit are handled as needed. Owner: Ines Carvalho. Priority: Must.

## 3.3 Accounts and tenants

FR-15 Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts. Owner: Leo Martins. Priority: Must.

FR-16 The same for Microsoft Copilot, Gemini, Claude, etc. Owner: Leo Martins. Priority: Should.

## 3.4 Exclusions and references

FR-17 Screenshots in German are inspected like any other upload. Owner: Raj Patel. Priority: Should.

FR-19 Native desktop apps (ChatGPT for macOS and Windows) are in scope: the customer said the desktop app too (call, 14 Oct). Coverage to be confirmed by Northwind. Owner: Ines Carvalho. Priority: Must.

Internal tools: see section 4.

# 4. Internal tools

Internal tools are GlobexGPT, DevAssist and similar tools that Globex teams run for their own staff.

FR-18 Prompts and uploads to internal tools are logged and not blocked. Owner: Marco Bianchi (Globex). Priority: Must.

To be confirmed with the CISO before the pilot.

# 5. Non-functional requirements

NFR-01 Real-time inspection of prompts and uploads. Owner: Ines Carvalho. Priority: Must.

NFR-02 Logs and incident data stay in the EU or India, as each entity requires. Owner: Lukas Brandt (third-party risk, Globex). Priority: Must.

NFR-03 Coverage: all GenAI apps. Owner: Leo Martins. Priority: Should.

NFR-04 Block, warn and failed-inspection events are forwarded to the Globex SOC's SIEM within 5 minutes. Owner: Raj Patel. Priority: Should.

NFR-05 All devices, including mobile. Owner: Hannah Fischer (Globex). Priority: Could.

NFR-06 Responses: GenAI responses are inspected for Restricted data (CP-17 section 3.3). Owner: Ines Carvalho. Priority: Must.

NFR-07 Block notifications explain, in German and English, which rule stopped the action and why, and link to CP-17 (works council, 20 Oct). Owner: Ines Carvalho, with the Globex works council. Priority: Must.

NFR-08 Configuration changes go through the Globex change board, with a rollback plan for each rule. Owner: Tomasz Nowak (Globex). Priority: Must.

# 6. Out of scope

Email DLP: covered by case RC-2026-0098 (Exchange Online outbound inspection).

USB and printing: covered by the endpoint DLP project.

# 7. Rollout

Pilot: about 200 developers, half in Frankfurt and half in Pune, from the second half of November 2026. Owner: Daniel Ortiz.

Default action in phase 1: log only. Blocking is switched on per rule once the pilot teams have reviewed the hits.

Pilot users get a one-page guide and a support line. Inspection must be fast, and the block page must be user-friendly.

Sophie Laurent's condition for moving beyond the pilot: No impact on users.

Group-wide rollout in 2027, after the PAN-OS upgrade and before DPDP Phase III (May 2027).

Training: an AI literacy module for every user of a sanctioned tool (EU AI Act Article 4). Owner: Globex HR learning team.

# 8. Open questions

OQ-1 Contractors on vendor laptops: block or warn?

OQ-2 Works council: is a works agreement needed before the pilot?

OQ-3 Retention of logs and snippets: DPO and Legal to agree.

OQ-4 Which apps support allowing the corporate tenant while blocking personal accounts?

OQ-5 Coding-assistant plugins in the IDE: in scope?

OQ-6 Mask instead of block: the business asks to mask sensitive data and let the rest of the prompt through.

# 9. Dependencies

Globex: decryption policy for GenAI traffic with non-file inspection enabled; directory groups for contractors; hashed customer master; pilot user list.

Globex legal: a data protection impact assessment before content inspection starts.

Globex network security: PAN-OS upgrade to 11.2.4 or later (ChatGPT file inspection) and 12.1.7 or later (Copilot and Perplexity prompts).

Northwind: Prisma Browser extension upload blocking (DLP-482); coding-assistant plugin evaluation (DLP-517); configuration workshop.
