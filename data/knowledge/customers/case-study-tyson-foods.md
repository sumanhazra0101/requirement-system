---
doc_id: customers-case-study-tyson-foods
title: "Case study: Tyson Foods — platformization across SOC (Cortex XSIAM), network (VM-Series, Strata Cloud Manager) and remote access (Prisma Access)"
collection: customers
summary: "Tyson Foods, a large US food producer, expanded a long-standing NGFW relationship into a platform deal covering Cortex XSIAM (migrating from QRadar in about three months), VM-Series NGFWs for IT/OT, Prisma Access with ADEM, Strata Cloud Manager and Unit 42 services. The vendor reports 50% faster median time to resolution, 30% fewer false positives and an 18% smaller security stack."
as_of: 2026-04-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Tyson Foods secures food production for the modern era at global scale", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/tyson-foods", date: "2026-04"}
  - {id: S2, title: "Tyson Foods Form 10-K for fiscal year ended September 27, 2025", publisher: "Tyson Foods, Inc.", url: "https://s203.q4cdn.com/483587180/files/doc_financials/2025/ar/TSN-FY25-10K.pdf", date: "2025-11-10"}
  - {id: S3, title: "Tyson Foods Reports Fourth Quarter and Fiscal 2025 Results", publisher: "Tyson Foods, Inc. (via Finviz)", url: "https://finviz.com/news/224370/tyson-foods-reports-fourth-quarter-and-fiscal-2025-results", date: "2025-11"}
  - {id: S4, title: "Driving AI Transformation (customer stories eBook)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/ebooks/driving-ai-transformation", date: "2026-03-20"}
---

# Case study: Tyson Foods

## At a glance

| Field | Detail |
|---|---|
| Customer | Tyson Foods, Inc. [S1] |
| Industry | Food manufacturing (protein) [S1] |
| Region | United States, global operations; headquartered in Springdale, Arkansas [S1][S2] |
| Scale (per vendor story) | $54 billion annual revenue; ~139,000 employees; 300+ facilities [S1] |
| Products & services | Cortex XSIAM, VM-Series NGFW, Prisma Access, ADEM, Strata Cloud Manager, Cloud-Delivered Security Services, Unit 42 Retainer and Proactive Services; Cortex Cloud referenced [S1] |
| Headline outcomes (vendor-published) | 50% faster median time to resolution; 30% fewer false positives; 40%+ more visibility into security logs and alerts; 18% smaller security stack [S1] |
| Published | April 2026 [S1] |

## Company figures cross-check

The vendor story says about 139,000 employees and $54 billion revenue [S1]. Tyson's FY2025 10-K reports approximately 133,000 team members as of 27 September 2025 [S2], and fiscal 2025 sales of $54.441 billion [S3]. Revenue agrees; the employee figures differ (139,000 vs 133,000), probably because they refer to different dates. Both are reported here.

## Problem

- **SOC:** the legacy SIEM (QRadar) needed multiday effort to onboard each log source, kept data only 90 days and relied on 57 manually maintained correlation rules; the previous endpoint tool sent only alerts, not full-fidelity logs, to the SIEM [S1].
- **Network:** visibility gaps across a distributed footprint, policy inconsistencies, labour-intensive management and the risk that security friction would disrupt plant operations [S1].
- Manual investigation and policy workflows across fragmented, ageing tools [S1].

## Products and deployment approach

The story frames this as platformization, growing from a long NGFW relationship into security operations and SASE [S1]:

- **SOC:** migration to Cortex XSIAM (including its XDR component) in about three months [S1].
- **Network and OT:** VM-Series NGFWs became the primary firewall platform for offices, distribution centres and processing plants, protecting both IT and operational technology, with IT/OT segmentation [S1].
- **Remote access:** Prisma Access with ADEM provides Zero Trust remote access for the mobile workforce [S1].
- **Management:** Strata Cloud Manager gives one pane of glass and "AI-powered network operations" [S1].
- **Services:** Unit 42 Retainer credits were used for a vCISO engagement, a compromise assessment and penetration testing [S1].

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Median time to resolution | 50% faster [S1] |
| False positives | 30% reduction [S1] |
| Visibility into security logs and alerts | 40%+ increase [S1] |
| Security technology stack | 18% reduction [S1] |
| Plant disruptions, policy deployment speed | Improved (not quantified) [S1] |

Palo Alto Networks also lists Tyson Foods among six organisations in its March 2026 "Driving AI Transformation" customer eBook [S4]. The public page does not say which AI security products Tyson uses, so no GenAI DLP deployment at Tyson is verified.

## Open questions / not verified

- Tyson's AI-security use case in the "Driving AI Transformation" eBook could not be read; the eBook body was not accessible.
- Employee count conflict: 139,000 (vendor story) vs ~133,000 (10-K, 27 Sept 2025).
- "300+ facilities" was not reconciled with Tyson's own facility tables.
- Cortex Cloud's status (deployed vs planned) is unclear.
