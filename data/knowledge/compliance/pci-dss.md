---
doc_id: compliance-pci-dss
title: "PCI DSS v4.0.1: cardholder data controls relevant to GenAI data loss"
collection: compliance
summary: "PCI DSS v4.0.1 (published June 2024) is the only active version of the payment card security standard since v4.0 retired on 31 December 2024, and its 51 future-dated requirements became mandatory on 31 March 2025. Requirements 3, 4, 7, 10 and 12 bear directly on keeping primary account numbers out of GenAI tools, and PCI SSC published AI principles (September 2025) and AI security guidance (October 2026) that say AI systems must not receive unprotected account data."
as_of: 2026-10-07
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Just Published: PCI DSS v4.0.1", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/just-published-pci-dss-v4-0-1", date: "2024-06-11"}
  - {id: S2, title: "Now is the time for organizations to adopt the future-dated requirements of PCI DSS v4.x", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/now-is-the-time-for-organizations-to-adopt-the-future-dated-requirements-of-pci-dss-v4-x", date: "2024"}
  - {id: S3, title: "FAQ: Can unencrypted PANs be sent over e-mail, instant messaging, SMS, or chat?", publisher: "PCI Security Standards Council", url: "https://www.pcisecuritystandards.org/faq/articles/Frequently_Asked_Question/can-unencrypted-pans-be-sent-over-e-mail-instant-messaging-sms-or-chat/", date: "accessed 2026-11-29"}
  - {id: S4, title: "FAQ: Are entities allowed to request that cardholder data be provided over end-user messaging technologies?", publisher: "PCI Security Standards Council", url: "https://www.pcisecuritystandards.org/faq/articles/Frequently_Asked_Question/are-entities-allowed-to-request-that-cardholder-data-be-provided-over-end-user-messaging-technologies/", date: "accessed 2026-11-29"}
  - {id: S5, title: "A Guide to New Requirements in PCI DSS 4.0.1", publisher: "SecurityMetrics", url: "https://www.securitymetrics.com/blog/a-guide-to-new-requirements-in-pci-dss-4-0-1", date: "2024"}
  - {id: S6, title: "AI Principles: Securing the Use of AI in Payment Environments", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/ai-principles-securing-the-use-of-ai-in-payment-environments", date: "2025-09-11"}
  - {id: S7, title: "PCI SSC Publishes Additional Guidance on Securing AI in Payment Environments", publisher: "PCI Security Standards Council", url: "https://www.pcisecuritystandards.org/about_us/press_releases/pci-ssc-publishes-additional-guidance-on-securing-ai-in-payment-environments/", date: "2026-10-07"}
  - {id: S8, title: "PCI SSC calls for human approval of AI agent actions involving cardholder data", publisher: "Help Net Security", url: "https://helpnetsecurity.com/2026/10/09/pci-ssc-payment-environments-ai-security-guidance", date: "2026-10-09"}
  - {id: S9, title: "New Guidance: Integrating Artificial Intelligence into PCI Assessments", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/new-guidance-integrating-artificial-intelligence-into-pci-assessments", date: "2025-03"}
  - {id: S10, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
  - {id: S11, title: "Certifications (Trust Center)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/certifications", date: "accessed 2026-11-29"}
---

# PCI DSS v4.0.1: cardholder data controls relevant to GenAI data loss

*Informational summary for requirement analysis; not legal advice or a QSA opinion.*

## Instrument, status and who it applies to

The Payment Card Industry Data Security Standard is published by the PCI Security Standards Council (PCI SSC), an industry body founded by the card brands. It is a contractual standard, enforced through card-brand rules and acquiring-bank agreements, not a statute. It applies to any entity that stores, processes or transmits cardholder data or sensitive authentication data, or can affect the security of that environment (merchants, processors, issuers and service providers).

| Date | Event |
|---|---|
| 11 June 2024 | PCI DSS **v4.0.1** published as a limited revision: corrections and clarifications, no new or deleted requirements [S1] |
| 31 December 2024 | PCI DSS v4.0 retired; v4.0.1 becomes the only active version [S1] |
| 31 March 2025 | The **future-dated requirements** introduced in v4.0 moved from best practice to mandatory (reported as 51 requirements by secondary sources); v4.0.1 did not change this date [S1] [S2] |

Notable v4.0.1 clarifications include limiting the 30-day patching requirement to critical vulnerabilities (Req 6), notes on payment page scripts, and an MFA note for non-administrative CDE access that uses only phishing-resistant authentication (Req 8) [S1].

## Requirements most relevant to GenAI data loss

The core GenAI risk for a payments customer is an employee pasting a primary account number (PAN), a card dump or a chargeback file into a public chatbot. That moves account data outside the cardholder data environment (CDE) into an unassessed third party, and may bring the GenAI channel into PCI scope.

| Requirement | Summary | GenAI DLP relevance |
|---|---|---|
| **3 - Protect stored account data** | Keep storage to a minimum, render PAN unreadable wherever stored, and never store sensitive authentication data after authorisation. | A prompt history at a GenAI provider is "storage" outside the entity's control. |
| **3.4.2** (future-dated, now mandatory) | When remote-access technologies are used, technical controls must prevent copying or relocating PAN for all personnel except those with documented, explicit authorisation and a legitimate business need [S5]. A policy alone does not satisfy it. | The closest PCI analogue to DLP: the standard expects *technical* prevention of PAN movement, not just policy. |
| **4 - Protect data in transit over open, public networks** | Strong cryptography for PAN in transit (4.2.1). | Any approved AI integration that receives PAN must be protected in transit. |
| **4.2.2** | PAN must be secured with strong cryptography whenever sent via end-user messaging technologies [S5]. PCI SSC says email, instant messaging, SMS and **chat** are end-user messaging technologies [S3]. | A chatbot prompt is arguably a chat channel; sending clear-text PAN into it conflicts with 4.2.2. If PAN is received over such channels, those systems come into scope [S4]. |
| **7 - Restrict access by business need to know** | Least privilege for system components and cardholder data. | Limits which roles may handle PAN at all, and therefore who could leak it. |
| **10 - Log and monitor all access** | Audit logs of access to system components and cardholder data, reviewed regularly. | DLP events showing attempted PAN transfers are monitoring evidence. |
| **12 - Policies and programs** | Security policy, acceptable-use policies for end-user technologies, targeted risk analyses, security awareness, and third-party service provider (TPSP) management. | Acceptable-use rules for GenAI; a GenAI provider receiving account data would be a TPSP needing due diligence and a written agreement. |

Requirement detail above beyond 3.4.2 and 4.2.2 is summarised from the standard's structure; the full v4.0.1 text sits behind the PCI SSC document library licence and was not reproduced.

## PCI SSC guidance on AI

- **"Integrating Artificial Intelligence in PCI Assessments" (March 2025)** is aimed at assessors using AI during assessments, not at merchants' use of AI [S9].
- **AI Principles (11 September 2025).** PCI SSC states that AI systems must comply with applicable PCI SSC requirements and that using AI does not exempt an implementation from PCI DSS [S6]. Relevant principles: AI "should not be trusted" with high-impact secrets or unprotected sensitive data such as unsecured account data, credentials and keys; AI should receive account data only when suitably protected, with Requirements 3 and 4 applying to AI systems; AI should be logged and monitored with a named responsible person; AI should be treated as a potential malicious insider in threat analysis; and AI may be given protected payment data such as tokens, truncated PANs or encrypted PANs [S6].
- **"Security Considerations for AI Systems" (7 October 2026).** An information supplement on governing AI in payment environments, including access management and accountability as AI systems act with limited human involvement [S7]. Press coverage reports it recommends human approval of AI agent actions involving cardholder data and says scoping should consider an AI system's access to account data, including training data [S8]. The guidance is not mandatory; where it differs from a PCI standard, the standard prevails [S7].

## Penalties and enforcement

PCI SSC itself does not fine. Non-compliance consequences come from card brands and acquirers under contract, such as fines passed to merchants, higher transaction fees, mandatory forensic investigation after a compromise, or loss of card acceptance. Exact amounts are brand- and contract-specific and are not public in a consistent form (not verified here).

## What this means for a GenAI DLP requirement

A PCI-driven GenAI DLP requirement would typically include:

1. **Detect and block clear-text PAN** in prompts, pasted text and file uploads to any GenAI app, using checksum (Luhn) validation to cut false positives, with bulk thresholds for card dumps.
2. **Technical, not policy-only, prevention**, mirroring the intent of 3.4.2 [S5].
3. **Keep GenAI out of PCI scope** by default: no unprotected account data to AI services (AI Principles) [S6]; where an AI use case needs card data, use tokens or truncated PAN [S6].
4. **Logs of attempted transfers** retained and reviewed under Requirement 10.
5. **TPSP treatment** for any approved AI vendor that will receive account data (Requirement 12).
6. **Scope review of the DLP tool itself**: a cloud DLP service that inspects traffic containing PAN, and stores matched snippets, may itself be in scope.

## Palo Alto Networks mapping (vendor claims, not certifications)

- Enterprise DLP's predefined profiles include **Bulk CCN** (more than 100 credit card numbers), **Financial Information** (credit card numbers with strict checking, bank routing numbers and statements) and **GLBA** (card numbers, magnetic stripe data, SSN) [S10]. There is no profile literally named "PCI DSS" on the predefined list [S10].
- Palo Alto Networks lists **PCI DSS** among its own trust-centre attestations [S11]. Which services are in scope, and whether as a service provider, was not stated on the page.

## Open questions / not verified

- The full v4.0.1 requirement text was not retrieved; 3.4.2 and 4.2.2 wording comes from PCI SSC FAQs and a QSA firm summary.
- Whether PCI SSC formally considers a public GenAI chatbot an "end-user messaging technology" under 4.2.2 was not found; applying it is an interpretation.
- The full October 2026 "Security Considerations for AI Systems" supplement was not read; its recommendations are from the press release and press coverage.
- Whether a PCI DSS v5 or v4.1 is planned was not checked.
- Scope of Palo Alto Networks' own PCI DSS attestation is unknown.
