---
doc_id: customers-industry-retail
title: "Industry profile: retail and consumer businesses"
collection: customers
summary: "What retailers need from Palo Alto Networks: secure, low-cost store connectivity, protection of cardholder data under PCI DSS v4.0.1, IoT and branch security, and control over how customer data is used with GenAI tools. Covers PANW's retail positioning (NGFW, Prisma SD-WAN, IoT Security, Cortex XDR) and its published retail customers (AutoNation, MediaMarktSaturn)."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Retail cybersecurity (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/retail", date: "accessed 2026-11-29"}
  - {id: S2, title: "PCI DSS v4.0 Compliance with Cortex XDR (whitepaper)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/whitepapers/pci-compliance-wth-cortex-xdr", date: "2022-12"}
  - {id: S3, title: "Now is the time for organizations to adopt the future-dated requirements of PCI DSS v4.x", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/now-is-the-time-for-organizations-to-adopt-the-future-dated-requirements-of-pci-dss-v4-x", date: "2024"}
  - {id: S4, title: "Just Published: PCI DSS v4.0.1", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/just-published-pci-dss-v4-0-1", date: "2024-06"}
  - {id: S5, title: "PCI DSS future-dated controls: 7 critical changes", publisher: "Cloud Security Alliance", url: "https://cloudsecurityalliance.org/blog/2025/04/04/pci-dss-future-dated-controls-7-critical-changes-that-will-shape-your-security-strategy", date: "2025-04-04"}
  - {id: S6, title: "AutoNation (customer case study)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/autonation", date: "accessed 2026-11-29"}
  - {id: S7, title: "AutoNation Improves Performance, Saves Millions With Prisma SD-WAN", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2021/06/prisma-sd-wan-customer-spotlight-autonation/", date: "2021-06"}
  - {id: S8, title: "MediaMarktSaturn secures 'the store of the future' with Palo Alto Networks portfolio (case study)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/mediamarktsaturn-secures-the-store-of-the-future-with-palo-alto-networks-portfolio", date: "accessed 2026-11-29"}
  - {id: S9, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
  - {id: S10, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
---

# Industry profile: retail and consumer businesses

## Position of retail in PANW's base

Retail is **not** one of the industries named in PANW's FY2026 10-K. The 10-K names education, energy, financial services, government, healthcare, Internet and media, manufacturing, public sector and telecommunications [S10]. PANW does maintain a retail industry page [S1] and a retail resource library [S1]. Unlike its financial-services, healthcare and manufacturing pages, the retail page makes **no** "X of the top 10 retailers" penetration claim [S1].

## What retailers typically need

From PANW's retail page [S1]:
- "Create secure, modern environments in-store and online," with protection for fast-changing, expanding digital environments, including multi-cloud.
- **Store connectivity with better ROI and agility**, using SD-WAN instead of legacy MPLS.
- **One device for store networking and security**, to reduce risk, operating cost and **compliance scope**.
- **Automated security** across sales and supply operations, with analytics-driven dynamic policy.

The page does not discuss point-of-sale-specific threats, e-commerce attacks, hospitality, or GenAI [S1].

### The GenAI and DLP angle

- Retailers hold large volumes of payment data and customer PII, such as loyalty programs, addresses and order history. Typical GenAI uses include marketing content, customer-service drafting and analytics. The DLP requirement is to keep cardholder data and bulk customer records out of public GenAI tools, while allowing those use cases on sanctioned tools. This is analyst inference; no source here gives retail-specific GenAI leakage data.
- Across PANW's customer telemetry, GenAI-related DLP incidents rose 2.5x in early 2025 and made up 14% of SaaS data security incidents [S9].
- PCI DSS scope matters. If staff paste primary account numbers (PANs) into GenAI tools, those tools could arguably fall into cardholder-data scope. Customers therefore tend to require blocking PAN patterns in prompts and uploads. This is an inference to validate with a QSA; it is not a PCI SSC statement.

## Regulatory drivers (see compliance/pci-dss.md)

| Item | Relevance | Date | Source |
|---|---|---|---|
| PCI DSS v4.0.1 | The current standard, a "limited revision" of v4.0 with clarifications and no new requirements | Published June 2024 | [S4] |
| PCI DSS v4.x future-dated requirements | 51 of the 64 new v4.0 requirements were future-dated and became mandatory on Mar 31, 2025. They include e-commerce payment-page script controls (6.4.3, 11.6.1) | Mar 31, 2025 | [S3][S5] |
| PCI DSS breadth | PANW's retail page notes the standard has "over three hundred individual requirements" | page accessed Nov 2026 | [S1] |

Privacy laws (GDPR, CCPA and others) apply to customer PII as well, but the retail page does not discuss them [S1]. See the compliance collection.

## PANW products positioned for retail

From the retail page [S1]:
- Next-Generation Firewalls, Panorama (centralized management), VM-Series (virtual/cloud)
- WildFire (malware analysis)
- **Prisma SD-WAN** for store connectivity
- **Enterprise IoT Security** for in-store devices
- **Cortex XDR**. PANW has published a whitepaper (December 2022) mapping Cortex XDR to PCI DSS v4.0 requirements [S2].

## Named public customers (PANW-published)

| Customer | Summary | Source |
|---|---|---|
| AutoNation (U.S. automotive retailer) | Prisma SD-WAN across about 350 locations. The retail page says it "reduced telco costs by 25%". The case study cites $3.5M in annual OPEX savings and new stores online in about 30 minutes, versus 60 to 90 days for MPLS. A 2021 blog put the savings at $3M a year | [S1][S6][S7] |
| MediaMarktSaturn (European consumer-electronics retailer) | Standardized on PANW's portfolio (NGFW, PAN-OS SD-WAN, cloud-delivered security services including WildFire, Prisma Cloud) under an Enterprise License Agreement, for 1,000+ stores. Network automation teams use open APIs for store self-service apps | [S8] |

## Implications for requirement analysis

- Retail requirements often combine branch/SD-WAN modernization with security consolidation [S1][S6]. GenAI DLP can be delivered through the same SASE footprint if the retailer moves stores onto Prisma SASE.
- Store and headquarters staff need different policies. Requirements should separate store devices, which are often kiosk or shared, from knowledge workers who use GenAI.
- PCI scope reduction is a stated value point [S1]. Customers will ask how a DLP control helps keep GenAI services out of cardholder-data scope.

## Open questions / not verified

- **AutoNation savings figures differ:** $3.5M a year in the case study [S6], $3M a year in the 2021 blog [S7], and "25% telco cost reduction" on the retail page [S1]. They may refer to different periods; cite each with its source.
- I opened the MediaMarktSaturn case study only through search snippets, so outcome wording may differ from the full text.
- No PANW retail customer story about GenAI DLP was found.
- PANW does not publish a retail customer count or retail revenue share.
