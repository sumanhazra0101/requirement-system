---
doc_id: company-platforms-and-portfolio
title: "Palo Alto Networks: Platforms and Product Portfolio Map"
collection: company
summary: "A map of Palo Alto Networks' portfolio as described in the FY2026 10-K: Network & AI Security (Strata/Prisma), Cortex and Idira, plus Unit 42 services. Covers brand names and renames, and where the GenAI data-protection products sit. Deep product detail is in the products/ collection."
as_of: 2026-09-10
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026 (Item 1 Business)", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S2, title: "Palo Alto Networks Form 10-Q for quarter ended October 31, 2026 (Note 18 Segment Information)", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000033/panw-20261031.htm", date: "2026-11-19"}
  - {id: S3, title: "Palo Alto Networks homepage (platform sections)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/", date: "2026-11-29"}
  - {id: S4, title: "Platformization (Why Palo Alto Networks)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/why-paloaltonetworks/platformization", date: "undated (retrieved 2026-11-29)"}
  - {id: S5, title: "Palo Alto Networks Introduces Idira, the Next-Generation Identity Security Platform Built for the AI Enterprise", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-introduces-idira--the-next-generation-identity-security-platform-built-for-the-ai-enterprise", date: "2026-05-12"}
---

# Palo Alto Networks: Platforms and Product Portfolio Map

This file is the top-level map of the portfolio. For capabilities, limits and licensing, see the `products/` collection, especially `products-enterprise-dlp`, `products-ai-access-security`, `products-prisma-access-sase`, `products-prisma-access-browser`, `products-prisma-airs` and `products-saas-security`.

## Brand architecture

| Layer | Names in use | Notes |
|---|---|---|
| Platforms / segments (FY2027) | Network & AI Security; Cortex; Idira | These three are the reportable segments from Q1 FY2027 [S2] |
| Product brands | Strata (network security, Strata Cloud Manager); Prisma (SASE, Prisma Access, Prisma SD-WAN, Prisma Browser, Prisma AIRS); Cortex (XSIAM, XDR, XSOAR, Xpanse, Cortex Cloud, XCOR); Idira (identity); Unit 42 (services) | The homepage still says "Strata Network Security Platform" [S3] |
| Technology umbrella | "Precision AI" | Used across the CDSS and marketing pages [S1][S3] |

### Renames to recognise in sources

| Older name | Current name | Source |
|---|---|---|
| Prisma Cloud | Cortex Cloud ("the next generation of Prisma Cloud"); Prisma Cloud customers can keep using it while they upgrade | [S1] |
| Talon enterprise browser, then Prisma Access Browser | Prisma Browser (the 10-K uses both "Prisma Browser" and "Prisma Access Browser") | [S1] |
| CyberArk Identity Security Platform | Idira ("built on CyberArk's legacy"), launched May 12, 2026 | [S5] |
| Chronosphere | Chronosphere platform and telemetry pipeline inside Cortex observability; the 10-Q also names "XCOR" as an observability offering | [S1][S2] |

## Network & AI Security

The 10-K says this platform is "designed to deliver complete zero trust solutions" [S1]. Its components are:

- **SASE**: Prisma Access is cloud-delivered security for remote networks and mobile users, in "more than 100 locations around the world." It inspects all traffic across all ports [S1]. Prisma SD-WAN handles branch connectivity. Prisma Browser extends zero-trust and data protection "to the browser," on managed or unmanaged devices [S1].
- **Next-Generation Firewalls**: hardware (PA-400 up to PA-7500), VM-Series virtual, CN-Series container, and Cloud NGFW, which is managed on AWS and Azure. All run PAN-OS; PAN-OS 12.1 "Orion" shipped in FY2026 [S1].
- **Cloud-Delivered Security Services (CDSS)**: these are subscription add-ons that run on NGFW and SASE. They are Advanced Threat Prevention, Advanced WildFire, Advanced URL Filtering, Advanced DNS Security, Device Security, Quantum Security, Next-Gen Trust Protection (NGTS), GlobalProtect, Prisma Access Agent, **Enterprise DLP**, **SaaS Security** (API and Inline CASB) and **AI Access Security** [S1].
- **Prisma AIRS**: the AI security platform for AI agents, applications, models and data that enterprises build and run. It bundles AI Gateway, Agent Security, AI Red Teaming, AI Runtime Security, AI Model Security and AI Posture Management. Prisma AIRS 2.0 and 3.0 were released in FY2026 [S1].
- **Strata Cloud Manager (SCM)**: cloud management for NGFW and SASE, with Strata Copilot (natural language) and ADEM, which monitors digital experience. **Panorama** remains in use for many existing deployments. The 10-K says new deployments "benefit from using SCM" [S1].

### Where GenAI data protection sits

The 10-K describes several overlapping capabilities that bear on stopping sensitive data reaching public GenAI tools [S1]:

| Capability | 10-K description (paraphrased) | Primary use |
|---|---|---|
| Enterprise DLP | Cloud-delivered service to "discover, classify, monitor, and protect sensitive data" for all traffic types, apps and users | Shared detection engine for data patterns, used across enforcement points |
| AI Access Security | Classifies and prioritises GenAI apps by risk, detects anomalies, and "prevents sensitive data loss" | Employee use of third-party GenAI apps (ChatGPT etc.) |
| SaaS Security Inline / API | CASB: visibility and control over sanctioned and unsanctioned SaaS; data discovery in SaaS | Shadow SaaS and SaaS data at rest |
| Prisma Browser | Zero-trust and data protection in the browser, incl. unmanaged devices | BYOD and contractor access to GenAI |
| Prisma AIRS AI Runtime Security / AI Gateway | Real-time protection for live AI apps and agents, incl. "enterprise-grade" DLP across prompts and outputs; the gateway inspects AI traffic to prevent data leakage | Enterprise-built AI apps, agents, AI coding tools |
| AI Posture Management (part of AIRS) | Discovers chatbots and agents, maps data flows, and enforces policies aligned with frameworks such as the EU AI Act and the OWASP LLM Top 10 | Shadow AI inventory and governance |

The 10-K does not explain how these overlap or how they are licensed against each other. The `products/` collection covers that.

## Cortex

The 10-K calls Cortex an AI-powered platform for security operations and observability [S1]. It includes:
- **Cortex XSIAM**: AI-driven SOC platform that replaces traditional SIEM. It consolidates SIEM, XDR, SOAR, ASM, TIM, ITDR and CDR [S1].
- **Cortex XDR**, in Prevent and Pro tiers, with Koi Agentic Endpoint Security. **Cortex XSOAR** handles SOAR and **Cortex Xpanse** handles attack surface management [S1].
- **Cortex Cloud**: CNAPP plus cloud detection and response. It covers CSPM, CIEM, CWP, IaC, CI/CD, secrets scanning, API security and more [S1].
- **Observability**: the Chronosphere platform and telemetry pipeline. The pipeline also feeds XSIAM [S1].

For GenAI DLP, Cortex is where DLP incidents and logs can be correlated and automated. The integration specifics are in `products-deployment-licensing-integration`.

## Idira (identity security)

Idira secures "human, agentic, and machine identities" [S1]. It covers workforce identity (SSO, MFA, secure browsing), privileged access management with zero standing privilege, machine identity and secrets, identity governance, and AI agent security, which discovers AI agents, applies short-lived permissions and keeps audit trails [S1]. The homepage claims 10K Idira customers and "55% of the Fortune 500" [S3].

## Threat Intelligence and Advisory Services

Unit 42 provides threat research, incident response, consulting, MDR and managed threat hunting. In April 2026 it launched "Frontier AI Defense" services [S1]. Customer support comes in Standard, Premium and Platinum tiers, and level-one and level-two support can be delivered by partner Authorized Support Centers [S1].

## Open questions / not verified

- The dates of the Prisma Access Browser to Prisma Browser rename and the Prisma Cloud to Cortex Cloud transition were not pinned down. The 10-K uses both browser names.
- "XCOR" appears in the 10-Q and on the vendor platformization page as an observability offering [S2][S4]. Its relationship to the Chronosphere branding is not explained in the documents retrieved.
- NGTS ("Next-Gen Trust Protection" in CDSS; "Next-Generation Trust Security" in the 10-Q segment note) was not researched further.
- The 10-K says nothing on the licensing boundary between AI Access Security and Prisma AIRS for employee GenAI use.
