---
doc_id: customers-industry-public-sector
title: "Industry profile: public sector (federal, state and local government)"
collection: customers
summary: "What government customers need from Palo Alto Networks and the authorizations that gate those sales: FedRAMP High and Moderate, DoD IL5, CSfC, FIPS 140, Common Criteria, StateRAMP/GovRAMP. Covers the federal Zero Trust and AI-use mandates (OMB M-22-09, M-25-21) that shape requirements, how PANW sells to government (mostly through channel partners), the risks it discloses, and its named public-sector customers."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Public Sector cybersecurity (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/public-sector", date: "accessed 2026-11-29"}
  - {id: S2, title: "Prisma SASE Achieves FedRAMP High Authorization", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/sase/prisma-sase-achieves-fedramp-high-authorization/", date: "2024-12-19"}
  - {id: S3, title: "Palo Alto Networks Achieves DoD IL5 Provisional Authorization for Prisma Access Zero Trust Solution", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/company/press/2023/palo-alto-networks-achieves-dod-il5-provisional-authorization-for-prisma-access-zero-trust-solution", date: "2023-04-12"}
  - {id: S4, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S5, title: "M-22-09: Moving the U.S. Government Toward Zero Trust Cybersecurity Principles", publisher: "Office of Management and Budget", url: "https://www.whitehouse.gov/wp-content/uploads/2022/01/M-22-09.pdf", date: "2022-01-26"}
  - {id: S6, title: "Federal Zero Trust Strategy", publisher: "CISA / Federal CIO Council (zerotrust.cyber.gov)", url: "https://zerotrust.cyber.gov/federal-zero-trust-strategy", date: "accessed 2026-11-29"}
  - {id: S7, title: "M-25-21: Accelerating Federal Use of AI through Innovation, Governance, and Public Trust", publisher: "Office of Management and Budget", url: "https://www.whitehouse.gov/wp-content/uploads/2025/02/M-25-21-Accelerating-Federal-Use-of-AI-through-Innovation-Governance-and-Public-Trust.pdf", date: "2025-04-03"}
  - {id: S8, title: "OMB Issues Revised Policies on AI Use and Procurement by Federal Agencies", publisher: "Hunton Andrews Kurth", url: "https://www.hunton.com/privacy-and-cybersecurity-law-blog/omb-issues-revised-policies-on-ai-use-and-procurement-by-federal-agencies", date: "2025-04"}
  - {id: S9, title: "Prisma Access FedRAMP QuickStart Service (datasheet)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/prisma-access-fedramp-quickstart-service", date: "accessed 2026-11-29"}
  - {id: S10, title: "Palo Alto Networks Q4 FY2026 earnings coverage", publisher: "SDxCentral", url: "https://www.sdxcentral.com/news/palo-alto-networks-earnings-highlight-sase-and-network-security-wins/", date: "2026-09-03"}
---

# Industry profile: public sector (federal, state and local government)

Education is covered separately in `customers-industry-education`, although PANW's public-sector page groups federal, state and local, and education together [S1].

## Position of government in PANW's base

- PANW lists "government entities" as one of its three end-customer types, alongside enterprises and service providers. It also lists both "government entities" and "public sector" among its industries [S4].
- **Channel-led.** "The substantial majority of our government sales to date have been made indirectly through our channel partners" [S4]. Requirements and procurement normally run through a reseller, a systems integrator or a contract vehicle holder.
- **Disclosed risks.** Government selling is described as "highly competitive, expensive, and time-consuming", with longer sales cycles. Certification requirements may change, and failing to keep up could disqualify PANW from deals. Shutdowns and budget cycles affect funding, governments may terminate contracts for convenience, and the U.S. government may require domestic or higher-cost manufacturing [S4].
- On the Q4 FY2026 call, the CEO also pointed to a growing group of buyers in "sovereign-first" states [S10].

## What government customers need (PANW's framing)

| Segment | Stated needs | Source |
|---|---|---|
| Federal | Speed up Zero Trust adoption "to meet Federal mandates"; move securely to cloud and SaaS; protect mission-critical operations and agency data | [S1] |
| State and local | "Cybersecurity should be powerful, not complicated": stretch limited resources, detect ransomware, use AI to cut manual work and speed up response | [S1] |

### The GenAI and DLP angle

- **Federal AI governance.** OMB M-25-21 (April 3, 2025) rescinded and replaced M-24-10. It directs agencies to speed up AI adoption under a governance framework built around "high-impact" AI. The 24 CFO Act agencies must publish AI strategies within 180 days. AI in National Security Systems is excluded [S7][S8]. A companion memo, M-25-22, covers AI acquisition [S8].
- **Practical requirement pattern.** Agencies adopting GenAI need to separate sanctioned GenAI tools, ideally in authorized cloud environments, from public tools, and to prevent CUI and other sensitive data from reaching unauthorized services. Any SaaS or SASE component that inspects that traffic generally needs FedRAMP authorization at the matching impact level. This is the requirement analyst's inference from the authorization model; it is not a quoted mandate.

## Authorizations and certifications PANW claims

PANW's public-sector page lists [S1]:
- **FedRAMP High** and **FedRAMP Moderate**
- **DoD Impact Level 5 (IL5)**
- **NSA Commercial Solutions for Classified (CSfC)**
- **Common Criteria**
- **FIPS 140-2 and FIPS 140-3**
- **StateRAMP / GovRAMP** (High and Moderate), for state and local
- Also: CSA STAR, DoDIN APL, USGv6, SOC 2+

Product-specific milestones:

| Product | Authorization | Date | Source |
|---|---|---|---|
| Prisma SASE (Prisma Access, Prisma SD-WAN, ADEM) | FedRAMP High | blog dated Dec 19, 2024 | [S2] |
| Prisma Access | DoD IL5 Provisional Authorization | Apr 12, 2023 | [S3] |
| Cortex Cloud | Described as "the only CNAPP with FedRAMP High and Moderate" (vendor claim) | page accessed Nov 2026 | [S1] |
| Idira (identity security, from the CyberArk acquisition) | FedRAMP High | page accessed Nov 2026 | [S1] |

PANW says it is the only vendor named a Leader in Gartner's Single-Vendor SASE, SSE and SD-WAN Magic Quadrants that holds FedRAMP High, FedRAMP Moderate and DoD IL5 authorizations [S2]. This is a vendor comparative claim. PANW also sells a **Prisma Access FedRAMP QuickStart Service** to help customers deploy at Moderate, High and IL5 levels [S9].

Important for scoping: the FedRAMP High blog does not itemize Enterprise DLP or SaaS Security as separately authorized components [S2]. Check whether a specific DLP or GenAI control is inside a given authorization boundary on the FedRAMP Marketplace before writing it into a federal requirement.

## Federal mandates that drive requirements

- **OMB M-22-09 (Federal Zero Trust Strategy),** issued January 2022 under EO 14028. It required agencies to meet specific Zero Trust goals by the **end of FY2024**, organized around CISA's Zero Trust Maturity Model pillars (identity, devices, networks, applications, data) [S5][S6]. PANW's federal messaging is built around "Zero Trust mandates", though its page does not cite the memo by number [S1].
- **OMB M-25-21:** AI use and governance, as above [S7][S8].
- **CMMC** appears only in a PANW resource title ("Preparing for CMMC Solutions"), not as a certification PANW claims [S1].

## Products positioned for government

From the public-sector page [S1]: the Strata Network Security Platform (NGFW), Prisma Access and Prisma SASE (including IL5), Cortex Cloud and Prisma Cloud for federal, Idira identity security, and Quantum-Safe Security, which carries a FedRAMP Moderate banner. Prisma Access IL5 is promoted as letting agencies reuse existing NGFW policies and manage everything centrally [S3].

## Named public customers (PANW-published)

| Customer | Segment | Stated outcome | Source |
|---|---|---|---|
| North Dakota Information Technology (NDIT) | State | Open alerts fell 99.6%, from 16,000 to about 50, after deploying Cortex XDR | [S1] |
| Vallejo Flood and Wastewater District | Local | 70% cost reduction through automation; 85% reduction in mean time to resolve | [S1] |
| Unnamed federal agency | Federal | Unit 42 contained and eradicated ransomware in 3 days and restored critical services in 7 | [S1] |
| Los Rios Community College District | Education | 13,000 endpoints secured across 16 locations in 5 counties | [S1] |

## Implications for requirement analysis

- For a federal GenAI DLP case, the first question is the impact level (Moderate, High or IL5) and whether every component in the proposed design sits inside an authorized boundary [S2][S3].
- Expect procurement through partners and contract vehicles [S4], plus long cycles and certification checkpoints [S4].
- State and local buyers stress simplicity and limited staff [S1]. Requirements should favor managed or automated operation.

## Open questions / not verified

- I could not confirm the exact list of Prisma SASE services inside the FedRAMP High boundary, in particular Enterprise DLP, SaaS Security and AI Access Security, from a primary FedRAMP Marketplace listing.
- A February 2026 PANW "what's new" page was reported to describe IL5 support for Prisma Access and Strata Cloud Manager, but its content did not render when fetched, so it is excluded.
- I did not find whether M-22-09's FY2024 goals have been formally extended or replaced.
- GovRAMP/StateRAMP: PANW lists both names [S1]. I did not verify which PANW products hold which level.
- PANW does not disclose government revenue.
