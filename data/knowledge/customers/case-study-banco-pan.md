---
doc_id: customers-case-study-banco-pan
title: "Case study: Banco PAN — replacing VPN with Prisma Access and NGFW-based Zero Trust"
collection: customers
summary: "Banco PAN, a Brazilian digital bank controlled by Banco BTG Pactual, replaced a legacy VPN with Prisma Access for more than 3,000 employees and unified policy across Prisma Access and Next-Generation Firewalls under Panorama. The vendor reports 100% automated onboarding and an 83% reduction in operational overhead."
as_of: 2025-01-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Banco PAN modernizes security using SASE powered by artificial intelligence", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/banco-pan-modernizes-security-using-sase", date: "2025-01"}
---

# Case study: Banco PAN

## At a glance

| Field | Detail |
|---|---|
| Customer | Banco PAN [S1] |
| Industry | Financial services (digital bank: banking, credit, payments, insurance, investments) [S1] |
| Region | Brazil (LATAM) [S1] |
| Ownership | Controlled by Banco BTG Pactual [S1] |
| Scale | More than 3,000 employees using Prisma Access [S1] |
| Products | Prisma Access, Advanced Threat Prevention, Advanced URL Filtering, Advanced WildFire, hardware firewalls (PA-Series), VM-Series, Panorama [S1] |
| Headline outcomes (vendor-published) | 100% automated new-employee onboarding; 83% reduction in operational overhead; 205K threats blocked in 30 days [S1] |
| Published | January 2025 [S1] |

## Problem

Banco PAN's VPN platform could not keep pace with business expansion and growing remote and hybrid work [S1]. The legacy architecture could not support Zero Trust, lacked visibility into and protection against sophisticated threats, and needed day-to-day intervention, raising operational overhead [S1].

## Products and deployment approach

- **Prisma Access** is the access layer for all staff, whether at home, in the office or travelling; staff log on with single sign-on [S1].
- The design delivers least-privilege access at the application layer, continuous trust verification and continuous security inspection [S1].
- **NGFWs** (PA-Series and VM-Series) are managed from a single pane of glass (**Panorama**), giving unified Zero Trust policy across the Prisma Access and firewall estate [S1].
- **Cloud-delivered security services** in use: Advanced Threat Prevention, Advanced URL Filtering and Advanced WildFire [S1].
- Tenure: the solution section says Banco PAN has been a Prisma Access customer for three years; a quoted infrastructure manager refers to two years without a performance complaint [S1]. Both statements are on the same page and are not necessarily contradictory (complaint-free period versus total tenure), but the start date is not stated.

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Automation of new-employee onboarding | 100% [S1] |
| Threats blocked (past 30 days at time of writing) | 205K [S1] |
| Non-critical threat alerts (past 30 days) | 153K [S1] |
| Reduction in operational overhead | 83% [S1] |

Qualitatively, the bank reports complete insight into network and user traffic through logs, alerts and dashboards, and the ability to restrict access instantly [S1]. The Infrastructure Manager also notes it is easy to hire engineers who already know Prisma Access despite the skills shortage [S1], a talent-availability argument sometimes used as a buying driver.

## Open questions / not verified

- Prisma Access start date (two vs three years) is not stated precisely.
- Whether Banco PAN licenses Enterprise DLP, SaaS Security or AI Access Security is unknown.
- "205K threats blocked" refers to an unspecified 30-day window before publication.
- Employee figure (3,000+) is the Prisma Access user count from the vendor story and was not cross-checked against Banco PAN filings.
