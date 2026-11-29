---
doc_id: compliance-nist-ai-rmf
title: "NIST AI RMF 1.0 and the Generative AI Profile (NIST AI 600-1): actions relevant to GenAI data leakage"
collection: compliance
summary: "The NIST AI Risk Management Framework 1.0 (January 2023) is a voluntary US framework organised around four functions, Govern, Map, Measure and Manage. Its Generative AI Profile, NIST AI 600-1 (July 2024), names Data Privacy, Information Security, Intellectual Property and Value Chain among 12 GenAI risks and suggests actions such as approved GenAI provider lists, acceptable use policies and detecting sensitive data. NIST was revising AI RMF 1.0 under the July 2025 AI Action Plan and had a draft Cyber AI Profile (NIST IR 8596) in development as of 2026."
as_of: 2026-04-07
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "AI Risk Management Framework", publisher: "National Institute of Standards and Technology", url: "https://www.nist.gov/itl/ai-risk-management-framework", date: "accessed 2026-11-29"}
  - {id: S2, title: "AI RMF 1.0 (NIST AI 100-1) foundational information", publisher: "NIST AI Resource Center", url: "https://airc.nist.gov/airmf-resources/airmf/0-ai-rmf-1-0", date: "2023-01-26"}
  - {id: S3, title: "Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1)", publisher: "National Institute of Standards and Technology", url: "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf", date: "2024-07-26"}
  - {id: S4, title: "AI RMF Roadmap", publisher: "NIST AI Resource Center", url: "https://airc.nist.gov/airmf-resources/roadmap/", date: "accessed 2026-11-29"}
  - {id: S5, title: "White House unveils AI Action Plan", publisher: "IAPP", url: "https://iapp.org/news/a/white-house-unveils-ai-action-plan", date: "2025-07-23"}
  - {id: S6, title: "Cybersecurity Framework Profile for Artificial Intelligence (Cyber AI Profile), NIST IR 8596 initial preliminary draft", publisher: "NIST Computer Security Resource Center", url: "https://csrc.nist.gov/pubs/ir/8596/iprd", date: "2025-12-16"}
  - {id: S7, title: "NIST issues preliminary draft of Cyber AI Profile", publisher: "Wilson Elser", url: "https://www.wilsonelser.com/publications/nist-issues-preliminary-draft-of-cyber-ai-profile-a-framework-poised-to-alter-security-operations-in-the-ai-driven-threat-landscape", date: "2026-01"}
  - {id: S8, title: "Complying with OWASP Top 10 for LLM Applications and NIST AI 600-1", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/prisma-cloud/ai-application-security-owasp-llm-nist", date: "2024-12-04"}
  - {id: S9, title: "Solving the AI Black Box Problem with Prisma AIRS 2.0", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/11/ai-black-box-problem-prisma-airs-2-0/", date: "2025-11"}
  - {id: S10, title: "Executive Order 14148: Initial Rescissions of Harmful Executive Orders and Actions", publisher: "The American Presidency Project (UCSB)", url: "https://www.presidency.ucsb.edu/documents/executive-order-14148-initial-rescissions-harmful-executive-orders-and-actions", date: "2025-01-20"}
---

# NIST AI RMF 1.0 and the Generative AI Profile (NIST AI 600-1)

*Informational summary for requirement analysis; not legal advice. The AI RMF is voluntary.*

## Instruments and status

| Document | Identifier | Released | Status (as of retrieval) |
|---|---|---|---|
| AI Risk Management Framework 1.0 | NIST AI 100-1 | 26 January 2023 [S1] | In force as a voluntary framework; a revision is in progress [S1] [S4] |
| Generative AI Profile | NIST AI 600-1 | 26 July 2024 [S1] [S3] | Published companion profile |
| Cyber AI Profile (CSF 2.0 community profile) | NIST IR 8596 (initial preliminary draft) | 16 December 2025 [S6] | Draft; comments closed 30 January 2026; an initial public draft was planned for 2026 [S6] |
| AI RMF Profile on Trustworthy AI in Critical Infrastructure | concept note | 7 April 2026 [S1] | Concept stage |

The framework is **voluntary** [S2]. It is not a regulation and carries no penalties. US federal agencies, contractors and many regulated firms use it as a reference, and other regimes and vendors map to it.

The July 2025 White House AI Action Plan directed NIST to revise AI RMF 1.0, including removing references to misinformation, diversity, equity and inclusion, and climate change [S5]. NIST states the revision is under way [S1] [S4]; **no revised version had been published as of the retrieval date** (not found).

## AI RMF 1.0 structure

**Trustworthiness characteristics** (seven): valid and reliable; safe; secure and resilient; accountable and transparent; explainable and interpretable; privacy-enhanced; and fair with harmful bias managed [S2].

**Core functions** [S2]:

- **Govern**: cross-cutting; policies, roles, accountability and culture for AI risk across the organisation.
- **Map**: establish context and identify risks for a specific AI system or use.
- **Measure**: analyse, assess and track identified risks.
- **Manage**: prioritise and act on risks, including response and recovery.

Each function divides into categories and subcategories (e.g. GOVERN 6 covers third-party and supply-chain risk) [S3].

## NIST AI 600-1: the 12 GenAI risks

The profile defines 12 risks that are unique to or worsened by GenAI [S3]:

1. CBRN information or capabilities
2. Confabulation
3. Dangerous, violent or hateful content
4. **Data privacy**: leakage and unauthorised use, disclosure or de-anonymisation of personal or sensitive data
5. Environmental impacts
6. Harmful bias or homogenisation
7. Human-AI configuration (e.g. over-reliance, automation bias)
8. Information integrity
9. **Information security**: lowered barriers for offensive cyber operations and a larger attack surface, including attacks on training data, code or model weights
10. **Intellectual property**: including "eased exposure of trade secrets"
11. Obscene, degrading or abusive content
12. **Value chain and component integration**: non-transparent third-party components and weak supplier vetting

For employee use of public GenAI tools, risks 4, 9, 10 and 12 are the relevant ones. The profile's discussion of data privacy notes that models may leak, generate or correctly infer sensitive information about individuals, including via memorisation of training data [S3]. Its information security discussion describes direct and indirect prompt injection [S3].

## Suggested actions most relevant to GenAI DLP

The profile lists roughly 200 suggested actions keyed to AI RMF subcategories. Those most relevant to stopping sensitive data reaching public GenAI tools are below (wording paraphrased) [S3]:

| Action ID | Suggested action (paraphrased) | Risks tagged |
|---|---|---|
| GV-1.4-002 | Establish transparent **acceptable use policies** for GAI that address illegal use or applications | CBRN, abusive content, data privacy, civil rights |
| GV-1.6-003 | In the GAI system inventory, record special considerations for personal, privileged, proprietary or sensitive data, and the underlying models and access modes | Data privacy, IP, value chain |
| GV-1.7-002 | When decommissioning GAI, consider data retention and data leakage after decommissioning | Information security, value chain |
| **GV-6.1-007** | **Inventory all third parties with access to organisational content and establish approved GAI technology and service provider lists** | Value chain |
| GV-6.1-009 | Update due diligence and procurement vendor assessments for GAI to cover IP, data privacy and security, including ongoing monitoring and real-time reporting for third-party GAI risks | Data privacy, information security, value chain |
| GV-6.1-010 | Update GAI acceptable use policies to cover proprietary and open-source GAI, and contractors and other third-party personnel | IP, value chain |
| GV-6.2-003 | Establish incident response plans for third-party GAI, aligned with breach reporting and data protection laws | Data privacy, information security |
| GV-6.2-004 | Continuous monitoring of third-party GAI systems in deployment | Value chain |
| MP-4.1-001 | Periodically monitor AI-generated content for privacy risks and address PII or sensitive-data exposure | Data privacy |
| MP-4.1-009 | Use approaches to detect PII or sensitive data in generated text, image, video or audio | Data privacy |

All IDs and descriptions above were read from the text extracted from the PDF [S3].

## How the framework is typically applied to employee GenAI use

The AI RMF is written mainly for organisations that design, develop, deploy or use AI systems. An enterprise using third-party GenAI services sits mostly in the **Govern** function (policies, approved provider lists, third-party risk) and **Manage** (monitoring and incident response). A GenAI DLP control directly supports:

- **GV-6.1-007**: an approved-provider list only works if non-approved GenAI apps are detected and controlled at the network or browser;
- **GV-6.1-009 / GV-6.2-004**: continuous monitoring of third-party GAI use;
- **Data privacy and IP risks (4 and 10)**: preventing personal data and trade secrets in prompts;
- **GV-6.2-003**: incident records that support breach-reporting obligations under other laws.

## Draft Cyber AI Profile (NIST IR 8596)

The preliminary draft, published 16 December 2025, is a community profile on the NIST Cybersecurity Framework 2.0 covering three focus areas: securing AI systems, using AI for cyber defence, and thwarting AI-enabled attacks [S6]. NIST is also developing SP 800-53 control overlays for securing AI systems to give implementation-level guidance [S7]. It is not final.

## What this means for a GenAI DLP requirement

A NIST-aligned GenAI DLP requirement set would read, for example:

1. Maintain an inventory of GenAI apps and providers in use, including unsanctioned ones (GV-1.6, GV-6.1-007).
2. Publish and enforce a GenAI acceptable-use policy covering employees and contractors (GV-1.4-002, GV-6.1-010).
3. Restrict GenAI use to an approved provider list, with technical enforcement (GV-6.1-007).
4. Detect and prevent PII, regulated and proprietary data in prompts and uploads (data privacy and IP risks).
5. Continuously monitor third-party GenAI usage and maintain an incident response plan for GenAI data exposure (GV-6.2-003, GV-6.2-004).

## Palo Alto Networks mapping (vendor claims, not certifications)

- A December 2024 Palo Alto Networks blog states that Prisma Cloud and other Palo Alto Networks cloud security solutions "cover controls required" by the OWASP Top 10 for LLM Applications and NIST AI 600-1, and maps examples such as an AI asset without content filtering to NIST AI 600-1 risks 3, 9 and 11 [S8].
- Palo Alto Networks says Prisma AIRS red-teaming results map to frameworks including the NIST AI RMF, OWASP and MITRE [S9].
- These are vendor statements. No control-by-control crosswalk from AI Access Security or Enterprise DLP to AI 600-1 action IDs was found.

## Open questions / not verified

- Whether NIST released a revised AI RMF (1.1 or 2.0) in 2026 was not found; NIST pages say a revision is in progress.
- Whether the Cyber AI Profile initial public draft was released in 2026 was not confirmed.
- NIST AI 600-1 was developed in support of Executive Order 14110 [S3], which Executive Order 14148 revoked on 20 January 2025 [S10]; whether NIST plans to revise or withdraw AI 600-1 was not found.
