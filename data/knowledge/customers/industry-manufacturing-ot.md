---
doc_id: customers-industry-manufacturing-ot
title: "Industry profile: manufacturing and operational technology (OT)"
collection: customers
summary: "What manufacturers need from Palo Alto Networks: secure IT/OT convergence, protection against ransomware and downtime, third-party remote access, and protection of intellectual property, including in GenAI use. Covers why manufacturing is the most-attacked industry in IBM X-Force data, the standards in play (ISA/IEC 62443, EU NIS2), PANW's OT portfolio and private-5G partnerships, and its named manufacturing customers."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Manufacturing cybersecurity (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/manufacturing", date: "accessed 2026-11-29"}
  - {id: S2, title: "2025 X-Force Threat Intelligence Index (report page)", publisher: "IBM Institute for Business Value", url: "https://www-935.ibm.com/thought-leadership/institute-business-value/en-us/report/2025-threat-intelligence-index", date: "2025-04-16"}
  - {id: S3, title: "Manufacturing sector saw most cyberattacks in 2025: IBM X-Force", publisher: "Manufacturing Dive", url: "https://www.manufacturingdive.com/news/manufacturing-sector-saw-most-cyberattacks-in-2025-ibm-x-force/813063/", date: "2026"}
  - {id: S4, title: "X-Force Threat Intelligence Index 2026: industry trends", publisher: "IBM", url: "https://www.ibm.com/think/premium/threat-intelligence-report-industry-trends", date: "2026"}
  - {id: S5, title: "EU Cybersecurity: NIS2 Directive to be transposed into national law by October 2024", publisher: "U.S. International Trade Administration", url: "https://www.trade.gov/market-intelligence/eu-cybersecurity-nis2-directive-be-transposed-national-law-october-2024", date: "2024"}
  - {id: S6, title: "NIS2: Network and Information Systems Directive (topic hub)", publisher: "DLA Piper", url: "https://www.dlapiper.com/en/insights/topics/nis2-network-and-information-systems-directive-2", date: "2024"}
  - {id: S7, title: "Palo Alto Networks Prisma SASE 5G and expanded private 5G partner ecosystem (press release)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-prisma-sase-5g--enabling-service-providers-to-offer-best-in-class-protection-for-the-5g-era", date: "2025-03-03"}
  - {id: S8, title: "Palo Alto Networks Q4 FY2026 earnings coverage", publisher: "SDxCentral", url: "https://www.sdxcentral.com/news/palo-alto-networks-earnings-highlight-sase-and-network-security-wins/", date: "2026-09-03"}
  - {id: S9, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S10, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
---

# Industry profile: manufacturing and operational technology (OT)

## Position of manufacturing in PANW's base

Manufacturing is one of the end-customer industries named in PANW's FY2026 10-K [S9]. The 10-K describes PANW's Device Security services as covering IoT, connected medical, OT and unmanaged IT devices [S9]. PANW's manufacturing page claims, without a stated source, that it is trusted by "8 of 10 largest U.S. manufacturing companies", "8 of 10 largest global manufacturing companies" and "9 of 10 largest Japanese manufacturing companies" [S1].

OT is an explicit growth target. Coverage of the Q4 FY2026 call (September 2026) said the CEO sees the pace of OT adoption limited by customers, not by the product: "The gating factor is really the customers taking the time to understand what major changes do they need to make" [S8].

## Threat context

| Finding | Period | Source |
|---|---|---|
| Manufacturing was the most-targeted industry for the **4th year in a row**, with the most ransomware cases in 2024; IBM links this partly to outdated legacy technology | 2025 Index (2024 data) | [S2] |
| Manufacturers faced extortion (29% of cases) and data theft (24%), aimed at financial assets and intellectual property | 2025 Index | [S2] |
| Asia-Pacific accounted for 68% of manufacturing incidents and North America for 23% | 2025 Index | [S2] |
| Manufacturing was the most-attacked industry for the **5th consecutive year**, at 27.7% of incidents, with finance and insurance close behind at 27% | 2026 Index (2025 data) | [S3][S4] |

## What manufacturers typically need

PANW's framing [S1]:
- Modernize plants securely (Industry 4.0) without slowing transformation. In PANW's words, "cybersecurity can't be an afterthought".
- "Enable secure IT/OT convergence."
- "Avoid downtime due to ransomware and targeted attacks," and recover quickly after an incident.
- Secure the supply chain, including remote access for third parties and protection of IoT/IIoT devices.
- Reduce cost.

### The GenAI and DLP angle

- PANW's manufacturing page does not mention GenAI or IP theft [S1]. IBM's data does show that data theft aimed at intellectual property is a leading outcome of attacks on manufacturers [S2].
- In GenAI terms, the sensitive data is usually design files, CAD/CAM data, source code for embedded and PLC software, supplier pricing, and process recipes. Requirements typically ask for DLP fingerprinting or exact-data matching of engineering documents and source code, and controls on AI coding assistants. This is an analyst inference; no source here quantifies GenAI leakage specific to manufacturing.
- PANW telemetry across all industries shows GenAI-related DLP incidents up 2.5x in early 2025 and an average of about 66 GenAI apps per organization [S10].

## Standards and regulation (see compliance collection)

- **ISA/IEC 62443:** PANW publishes a whitepaper on simplifying adoption of the standard with a Zero Trust model [S1].
- **EU NIS2 Directive:** Member States had to transpose it by Oct 17, 2024 and apply it from Oct 18, 2024. Entities are classed as "essential" or "important" by size and sector, and manufacturing is listed among the "critical" sectors (Annex II). Maximum fines are EUR 10M or 2% of global turnover for essential entities, and EUR 7M or 1% for important entities [S5][S6]. Few Member States met the transposition deadline [S6].
- NIST frameworks are not cited on PANW's manufacturing page [S1].

## PANW products positioned for manufacturing

From the manufacturing page [S1]:
- **Industrial OT Security**, the main OT offering, plus Enterprise IoT Security and Medical IoT Security.
- **Next-Generation Firewalls**, including hardware firewalls, for segmentation between IT and OT zones.
- **Strata Cloud Manager**, **Prisma SASE** for remote and third-party access, and **Cortex XDR/XSIAM**.

The page does not mention ruggedized NGFW models [S1]. However, PANW's March 2025 private-5G announcement describes partner work on "ruggedized firewalls" for private LTE (Anterix), as well as NGFW integration for OT security with Nokia and NTT DATA [S7].

## Private 5G and OT partner ecosystem

Announced March 3, 2025 [S7]:
- **Nokia:** integrating with PANW's NGFW for OT perimeter security and Zero Trust.
- **NTT DATA:** combining NGFW with its Private 5G architecture for IT/OT visibility and threat response.
- **Anterix:** ruggedized firewalls for 900 MHz private LTE networks.
- **NVIDIA:** VM-Series firewalls on BlueField-3 DPUs for 5G and edge AI.
- **OneLayer** and **Pente:** device visibility and onboarding for private cellular networks.

## Named public customers (PANW-published)

| Customer | Summary | Source |
|---|---|---|
| Flex (electronics manufacturing services) | Consistent security policies for network and remote users, a Zero Trust posture, and faster investigations. The CISO said secure remote access was rolled out to 20,000 people in seven days | [S1] |

Coverage of the Q4 FY2026 call also mentioned large OT-related deals involving ServiceNow, Mitsubishi Electric and Accenture [S8]. The wording does not make clear whether these were PANW end-customers or partners, so treat them as unconfirmed.

## Implications for requirement analysis

- For a manufacturer, GenAI DLP requirements usually sit next to OT segmentation and third-party access requirements in the same platform discussion [S1].
- Downtime tolerance is very low [S1][S2]. Inline inspection designs, such as SASE or NGFW decryption, must specify failure modes and latency budgets for plant and engineering users.
- EU manufacturers in scope of NIS2 will expect evidence that supports risk-management and incident-reporting obligations [S5][S6].

## Open questions / not verified

- The top-manufacturer penetration claims [S1] have no stated source.
- Whether Mitsubishi Electric, ServiceNow or Accenture are PANW customers for OT [S8] is unclear from the coverage.
- I found no manufacturing-specific statistics on GenAI data leakage from a primary source.
- I did not check which NIS2 sector telecom manufacturers or specific sub-sectors fall into; check Annex II directly.
