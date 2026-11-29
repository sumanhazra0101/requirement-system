---
doc_id: customers-case-study-banco-inter
title: "Case study: Banco Inter — SOC consolidation from Splunk to Cortex XSIAM"
collection: customers
summary: "Banco Inter, a 100% digital Brazilian bank, replaced its Splunk SIEM and several disconnected SOC tools with Cortex XSIAM, deployed with PwC. The vendor reports 95% faster MTTD, 98% faster case resolution and 85% of cases closed automatically, up from 30%."
as_of: 2026-01-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Banco Inter resolves cases 98% faster with Cortex XSIAM", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/banco-inter-resolves-cases-faster-with-cortex-xsiam", date: "2026-01"}
  - {id: S2, title: "Inter&Co Reaches 40 Million Clients with 53% Net Income Growth and Robust Credit Expansion in 2Q25", publisher: "Inter&Co (via FinTech Futures)", url: "https://www.fintechfutures.com/press-releases/inter-co-reaches-40-million-clients-with-53-net-income-growth-and-robust-credit-expansion-in-2q25", date: "2025-08"}
  - {id: S3, title: "Inter&Co tem lucro líquido de R$ 1,3 bilhão em 2025", publisher: "CNN Brasil", url: "https://www.cnnbrasil.com.br/economia/negocios/interco-tem-lucro-liquido-de-r-13-bilhao-em-2025/", date: "2026-02"}
---

# Case study: Banco Inter

## At a glance

| Field | Detail |
|---|---|
| Customer | Banco Inter [S1] |
| Industry | Financial services (100% digital bank) [S1] |
| Region | Brazil (LATAM) [S1] |
| Scale | "Almost 40 million customers" per the story; 34 billion banking-app activities per month; 8,000 endpoints; data volumes growing 30% a year [S1] |
| Products | Cortex XSIAM [S1] |
| Partner | PwC (architecture and deployment) [S1] |
| Replaced | Splunk SIEM plus separate attack surface management, SOAR and threat intelligence tools (not named) [S1] |
| Headline outcomes (vendor-published) | 95% faster MTTD; 98% faster MTTR; 75% higher SOC productivity; 85% of cases closed automatically vs 30% before [S1] |
| Published | January 2026 [S1] |

## Customer scale cross-check

The story describes almost 40 million customers [S1]. Inter&Co's own reporting says it passed 40 million clients in August 2025 [S2], and Brazilian press reported about 43.1 million clients at year-end 2025 [S3]. The figures are consistent given the timing; note that Inter&Co figures are group-level.

## Problem

SOC monitoring was fragmented across tools feeding the SIEM. Static correlation rules combined with rising data volumes produced inaccurate detections and more false positives, and about 70% of cases were analysed manually [S1].

## Products and deployment approach

Banco Inter moved from Splunk to Cortex XSIAM and standardised on it, consolidating SIEM, SOAR, attack surface management and threat intelligence functions into one platform [S1]. PwC, a long-term strategic partner, designed and deployed XSIAM [S1]. The story says XSIAM learns from analysts' manual actions and recommends automations [S1]. No deployment timeline is published.

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Mean time to detect | 95% faster [S1] |
| Case resolution (MTTR) | 98% faster [S1] |
| SOC productivity | +75% [S1] |
| Cases closed automatically | 85%, versus 30% previously [S1] |

The Director of Cybersecurity is quoted: "A modern, cloud-based digital bank demands a modern, cloud-based SOC." [S1]

## Open questions / not verified

- Banco Inter's employee count is not stated.
- Baselines and measurement windows for MTTD/MTTR improvements are not published.
- Whether Banco Inter uses any Palo Alto Networks network-security, SASE or DLP products is not stated in this story.
