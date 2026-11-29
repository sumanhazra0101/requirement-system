---
doc_id: customers-case-study-globalgig
title: "Case study: Globalgig — SASE-first architecture and GenAI guardrails for a 100% remote workforce"
collection: customers
summary: "Globalgig, a telecom-sector managed intelligence provider with a fully remote global workforce, standardised on Prisma Access, Prisma Browser, SaaS Security and Strata Cloud Manager, and is implementing Prisma AIRS. The story explicitly cites preventing proprietary data leaking into public GenAI platforms, making it the closest published analogue to a GenAI DLP requirement."
as_of: 2026-05-13
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Globalgig unifies fragmented security stack and enables AI across a global workforce (customer story PDF)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/content/dam/pan/en_US/assets/pdf/customers/globalgig-unifies-fragmented-security-stack-and-enables-ai-across-a-global-workforce.pdf", date: "2026-05"}
---

# Case study: Globalgig

## At a glance

| Field | Detail |
|---|---|
| Customer | Globalgig [S1] |
| Industry (as tagged by vendor) | Telecom [S1] |
| Region | Global; workforce is 100% remote and globally distributed [S1] |
| Products & services | Prisma Access, Prisma Browser, Prisma AIRS, SaaS Security, Strata Cloud Manager [S1] |
| Headline outcomes (vendor-published) | 100% visibility into user activity; 75% reduction in vendor/platform requirements for desktop and mobile security management; 30% improvement in audit readiness with 45 hours saved [S1] |
| Publication | Vendor customer-story PDF; file metadata indicates creation in May 2026 [S1] |

All outcome figures are as published by Palo Alto Networks in a vendor-authored story; they have not been independently verified.

## Company profile

Globalgig describes itself as a "managed intelligence provider" working at the intersection of global connectivity, identity and security [S1]. Its entire workforce is remote and spread across many countries, so a consistent security posture is described as a foundational business requirement rather than an IT preference [S1]. Globalgig first encountered the Palo Alto Networks platform as a reseller and then adopted it internally [S1]. That reseller relationship is worth noting when weighing the story: the customer is also a channel partner.

## Problem

The story lists five pre-existing challenges [S1]:

- **Fragmented visibility** across users, devices and traffic because several security tools were not tightly integrated.
- **High operational overhead** from managing inconsistent controls across a highly distributed workforce.
- **Unmanaged devices and BYOD** in a fully remote company, where user experience still had to be smooth; third-party contractors also needed access.
- **Compliance reporting bottlenecks**, with evidence gathered manually from different platforms.
- **Emerging AI risk**: data leakage and "shadow AI" as employees increasingly used public GenAI platforms.

## Products used and deployment approach

### Prisma Access as the access backbone

Prisma Access delivers connectivity for the global team and enforces consistent policy wherever users work. Standardising on a "SASE-first" architecture let Globalgig replace manual VPN management and endpoint exceptions [S1].

### Prisma Browser for BYOD, contractors and GenAI guardrails

To handle BYOD and contractor access, Globalgig moved enforcement into the browser with Prisma Browser, avoiding full device management on unmanaged endpoints [S1]. The story says the browser captures audit trails, session logs and session recordings, eliminates local data storage, and gives granular control over web use [S1]. Critically for GenAI DLP, it says the browser establishes guardrails that let the team monitor GenAI usage patterns and "prevent proprietary data from being leaked into public AI platforms" [S1].

### SaaS Security for data protection

Globalgig uses SaaS Security as a layered control to protect proprietary information such as pricing models and network designs. It enforces granular SaaS and GenAI access policies and monitors risky exposures of sensitive data in real time [S1]. The vendor ties this to supporting privacy and regulatory compliance through visibility, enforced data-handling policies and reduced unauthorised sharing [S1].

### Strata Cloud Manager for unified management and audit evidence

Strata Cloud Manager provides a single dashboard for Prisma Access and Prisma Browser. The team downloads real-time dashboards as audit evidence for external auditors [S1]. An SVP of Operations is quoted saying it lets them show that all users are onboarded and compliant with the standards needed for their security accreditations [S1].

### Prisma AIRS (in implementation)

Globalgig is implementing Prisma AIRS as part of an "agentic security roadmap" because its software development arm is building a platform on agentic AI and needs to monitor what agents do and how they are created [S1]. The story describes runtime protection for AI workloads and resilience against adversarial attacks as the intended outcome; this is forward-looking, not a reported result [S1].

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Visibility into user activity | 100% [S1] |
| Reduction in vendor/platform requirements for all desktop and mobile security management | 75% [S1] |
| Improvement in audit readiness for compliance | 30%, with 45 hours saved [S1] |

Qualitative claims: a cohesive zero trust architecture replacing a patchwork of tools; simplified compliance; faster remediation; and guardrails for adopting AI [S1]. The Director of IT, Cybersecurity & Data is quoted saying Prisma Browser "helped us identify risks that were already in play" [S1].

## Open questions / not verified

- Globalgig's size (employees, revenue) and headquarters are not stated in the story and were not verified.
- The publication date is inferred from PDF metadata (created 2026-05-13); no date is printed on the page.
- Globalgig is also a Palo Alto Networks reseller; the story does not say whether the deployment was discounted or co-marketed.
- Whether "SaaS Security" here includes the Enterprise DLP or AI Access Security add-ons is not stated.
- Prisma AIRS outcomes are planned, not reported.
