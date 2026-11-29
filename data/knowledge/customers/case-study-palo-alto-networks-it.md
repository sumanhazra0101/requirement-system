---
doc_id: customers-case-study-palo-alto-networks-it
title: "Case study: Palo Alto Networks IT (customer zero) — Prisma Browser rollout to 20,000+ employees"
collection: customers
summary: "Palo Alto Networks' own IT organisation rolled out Prisma Browser to all employees and independent workers in about two months, starting with contractors on unmanaged devices. The vendor reports 20,000 endpoints onboarded and a 95% reduction in data leakage instances, with copy-paste controls blocking data movement into unsanctioned apps."
as_of: 2025-04-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Secure browser helps Palo Alto Networks IT (customer story)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/pab-panw-it", date: "2025-04"}
---

# Case study: Palo Alto Networks IT (customer zero)

## At a glance

| Field | Detail |
|---|---|
| Customer | Palo Alto Networks' internal IT team (self-deployment, "customer zero") [S1] |
| Industry | Cybersecurity / technology [S1] |
| Region | United States (global workforce) [S1] |
| Scale | 20,000+ employees [S1] |
| Products | Prisma Browser; with Advanced URL Filtering and Advanced WildFire [S1] |
| Headline outcomes (vendor-published) | 20,000 endpoints onboarded in two months; 95% reduction in data leakage instances; contractor onboarding/offboarding in minutes [S1] |
| Published | April 2025 [S1] |

**Important caveat:** this is the vendor deploying its own product. It is useful as a reference architecture and rollout pattern, but it is not independent customer evidence and should be cited as such.

## Context

Prisma Browser originated from Palo Alto Networks' acquisition of Talon Cyber Security [S1]. The story cites the company's own research that workers spend over 85% of their time in browsers [S1]. IT's goals were to protect against web threats and malware, prevent both intentional and accidental data loss, apply consistent policy to managed and unmanaged devices, and keep the user experience seamless [S1].

## Deployment approach

- **Pilot first with the riskiest population:** independent workers (contractors) on unmanaged devices [S1].
- **Expand to all employees:** the target was everyone, employees and independent workers, within two months [S1].
- **Start small on policy:** IT began with a core set of security policies and tuned them over time [S1].
- **Low user friction:** the browser is Chromium-based, so little retraining was needed; the CIO is quoted saying "There's zero learning curve." [S1]

## Controls described

| Control | What the story says |
|---|---|
| Data loss prevention | Employees cannot cut and paste data from the browser into unsanctioned apps [S1] |
| Anti-phishing | Advanced URL Filtering [S1] |
| Malware / downloads | Advanced WildFire detects malware and blocks compromised downloads [S1] |
| Visibility | Visibility into employee browser interactions across device types [S1] |
| Uploads | Not explicitly described |
| GenAI | Not mentioned |

## Stated outcomes

| Outcome (as published) | Value |
|---|---|
| Endpoints onboarded | 20,000 in two months [S1] |
| Data leakage instances | 95% reduction with Prisma Browser [S1] |
| Contractor / third-party onboarding and offboarding | Minutes [S1] |

The story does not define what counts as a "data leakage instance" or the baseline period.

## Open questions / not verified

- Definition and baseline of "95% reduction in data leakage instances" are not published.
- Whether Enterprise DLP data patterns were used in the browser policies is not stated.
- Whether GenAI sites were covered by the copy-paste controls is not stated.
- Publication month is April 2025 per the page; exact day not given.
