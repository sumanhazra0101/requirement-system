---
doc_id: customers-buying-drivers-and-objections
title: "Why customers buy Palo Alto Networks, and what holds them back"
collection: customers
summary: "Sourced view of the drivers behind enterprise security purchases relevant to Palo Alto Networks: vendor consolidation and platformization, tool sprawl, GenAI data risk, Zero Trust mandates and the skills gap. Also covers the objections customers and analysts raise: price, licensing rigidity, deployment complexity, migration and double-payment risk, and dependence on one vendor. Each point is tagged to who said it, whether vendor, analyst, regulator or user reviews."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "IBM and Palo Alto Networks Find Platformization is Key to Reduce Cybersecurity Complexity", publisher: "Palo Alto Networks / IBM", url: "https://www.paloaltonetworks.com/company/press/2025/ibm-and-palo-alto-networks-find-platformization-is-key-to-reduce-cybersecurity-complexity", date: "2025-01-28"}
  - {id: S2, title: "Gartner Survey Shows 75% of Organizations Are Pursuing Security Vendor Consolidation in 2022", publisher: "Gartner", url: "https://www.gartner.com/en/newsroom/press-releases/2022-09-12-gartner-survey-shows-seventy-five-percent-of-organizations-are-pursuing-security-vendor-consolidation-in-2022", date: "2022-09-12"}
  - {id: S3, title: "Gartner Survey Shows 75% of Organizations Are Pursuing Security Vendor Consolidation in 2022 (coverage)", publisher: "Dark Reading", url: "https://www.darkreading.com/cyber-risk/gartner-survey-shows-75-of-organizations-are-pursuing-security-vendor-consolidation-in-2022", date: "2022-09"}
  - {id: S4, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
  - {id: S5, title: "State of Generative AI 2025 (report page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/research/state-of-genai-2025", date: "2025"}
  - {id: S6, title: "CB Financial Services Form 8-K (Item 1.05), event date May 7, 2026", publisher: "Boardroom Alpha (EDGAR mirror)", url: "https://www.boardroomalpha.com/sec/cbfv-8-k-2026-05-11-0001605301-26-000021", date: "2026-05-11"}
  - {id: S7, title: "M-22-09: Moving the U.S. Government Toward Zero Trust Cybersecurity Principles", publisher: "Office of Management and Budget", url: "https://www.whitehouse.gov/wp-content/uploads/2022/01/M-22-09.pdf", date: "2022-01-26"}
  - {id: S8, title: "ISC2 2024 Cybersecurity Workforce Study", publisher: "ISC2", url: "https://www.isc2.org/insights/2024/10/ISC2-2024-Cybersecurity-Workforce-Study", date: "2024-10-31"}
  - {id: S9, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S10, title: "Palo Alto Networks shares drop on free incentives / platformization lull", publisher: "Cybersecurity Dive", url: "https://www.cybersecuritydive.com/news/palo-alto-networks-share-drops-free-incentives/708080/", date: "2024-02-21"}
  - {id: S11, title: "Prisma Access by Palo Alto Networks: pros and cons", publisher: "PeerSpot", url: "https://www.peerspot.com/products/prisma-access-by-palo-alto-networks-pros-and-cons", date: "accessed 2026-11-29"}
  - {id: S12, title: "Prisma Access reviews", publisher: "G2", url: "https://www.g2.com/products/prisma-access/reviews", date: "accessed 2026-11-29"}
  - {id: S13, title: "Palo Alto Networks Q1 FY2027 earnings call transcript coverage", publisher: "TradingKey", url: "https://www.tradingkey.com/news/transcripts/262311927-", date: "2026-11-18"}
  - {id: S14, title: "Palo Alto Networks Q4 FY2026 earnings coverage", publisher: "SDxCentral", url: "https://www.sdxcentral.com/news/palo-alto-networks-earnings-highlight-sase-and-network-security-wins/", date: "2026-09-03"}
---

# Why customers buy Palo Alto Networks, and what holds them back

Read this file with attention to *who is speaking*. Much of the evidence for "drivers" is vendor-sponsored, and much of the evidence for "objections" comes from user reviews. Each claim is tagged with its source type.

## Driver 1: vendor consolidation and platformization

**Analyst evidence (Gartner, 2022).** A Gartner survey of 418 respondents in North America, APAC and EMEA (March to April 2022) found that **75%** of organizations were pursuing security vendor consolidation, up from 29% in 2020 [S2][S3]. The main motive was **risk posture, not savings**: 65% expected to improve their overall risk posture, and only 29% expected lower licensing spend [S2][S3]. Gartner advised planning for **at least two years** to consolidate and taking incumbent switching costs into account. It named SASE and XDR as common starting points [S2][S3].

**Vendor-sponsored evidence (IBM IBV with PANW, January 2025).** The study surveyed 1,000 executives across 21 industries and 18 countries, July to September 2024, with Oxford Economics [S1]. It found:
- On average, organizations run **83 security solutions from 29 vendors** [S1].
- **52%** say fragmentation limits their ability to deal with threats, and **52%** call complexity the biggest impediment to security operations [S1].
- Executives estimate fragmentation and complexity cost about **5% of annual revenue** on average, and 41% say fragmentation has raised procurement costs [S1].
- **80%** face pressure to reduce security costs [S1].
- Platformized organizations report incidents identified **72 days faster** and contained **84 days faster**, and nearly **4x** better ROI on security investments [S1].

The IBM study is co-published with PANW, so treat it as supporting PANW's platformization thesis rather than as independent validation.

**PANW's own results.** In Q1 FY2027 (quarter ended Oct 31, 2026), PANW reported about 170 net new platformizations. Platformized customers accounted for two-thirds of NGS ARR, with net retention above 120% [S13]. Firewall trailing-12-month bookings rose 28%, which management linked to customers consolidating vendors [S13].

## Driver 2: GenAI adoption and data-leak risk

A request to stop sensitive data leaking into public GenAI tools falls under this driver.
- **Usage growth (vendor telemetry):** GenAI traffic grew more than **890%** in 2024 across more than 7,000 PANW customers [S4][S5].
- **App sprawl:** about **66 GenAI apps** per organization on average, of which **10%** were classed as high risk [S4][S5].
- **Data incidents:** GenAI-related DLP incidents rose **2.5x** in early 2025 and made up **14%** of all data security incidents in SaaS traffic [S4].
- **A public incident:** a U.S. community bank disclosed in an Item 1.05 Form 8-K (May 2026) an internal incident involving non-public customer information handled "using an unauthorized artificial intelligence-based software application" [S6]. See customers-industry-financial-services.
- **Urgency signal:** on the Q4 FY2026 call (September 2026), the CEO cited "growing urgency among customers to fortify their defenses as AI fundamentally redefines the security landscape" [S14]. On the Q1 FY2027 call, PANW reported Prisma AIRS at nearly **$170M ARR across 1,000+ customers** within five quarters of general availability [S13].

## Driver 3: Zero Trust mandates and frameworks

- U.S. federal: **OMB M-22-09** (January 2022) required agencies to meet specific Zero Trust goals by the end of FY2024, organized around CISA's maturity model [S7]. Federal buyers therefore treat Zero Trust architecture as a compliance requirement, not only a design preference. PANW's federal marketing is built around "Zero Trust mandates" (see customers-industry-public-sector).
- In regulated private sectors, Zero Trust is often a requirement written into frameworks. Examples include vendor and supply-chain risk management in financial services (customers-industry-financial-services) and IEC 62443 zones in OT (customers-industry-manufacturing-ot).

## Driver 4: the security skills and capacity gap

- **ISC2 (2024):** estimated global workforce gap of **4.76 million**, up 19.1% year on year. The active workforce is about 5.5M, against estimated demand of 10.2M. **90%** of respondents reported skills shortages, and for the first time **budget** (39%) overtook talent scarcity as the top cause of staffing shortfalls [S8]. These are ISC2 model estimates, not a census.
- This supports demand for automation, managed services and consolidated consoles. Examples in this corpus include Cardiff University redeploying analysts after automation (customers-industry-education) and state and local buyers' emphasis on "powerful, not complicated" (customers-industry-public-sector).

## Objection 1: price and total cost of ownership

- **PANW's own disclosure:** price and total cost of ownership are among the competitive factors PANW lists, and selling prices can fall because of competition, discounts and promotions [S9].
- **User reviews:** PeerSpot's aggregated Prisma Access reviews (4.1/5 from 64 reviews; 92% would recommend) put **pricing** at the top of the areas for improvement. One January 2026 reviewer wrote "it would be much better if the pricing were lower" [S11]. G2 review summaries also call price a significant drawback [S12].
- **Counterpoint:** some reviewers cite *lower* total spend after consolidating, for example "less spending on technologies", and one PeerSpot reviewer switched from Zscaler partly on cost [S11]. Price perception depends on how much of the stack is being replaced.

## Objection 2: licensing rigidity and complexity

- User reviews describe Prisma Access licensing as **inflexible**. Some say it is all-or-nothing per user, with modules hard to buy separately, and that the model changes often. Other reviewers found the tiers flexible [S11][S12].
- Gartner's finding that only 29% expected licensing savings from consolidation [S2][S3] suggests buyers do not assume platform deals will be cheaper.

## Objection 3: deployment complexity and operations

- **PANW's disclosure:** large enterprise deployments "are also more complex, require greater product functionality and scalability, and are resource-intensive" [S9].
- **User reviews:** setup is described as time-consuming, especially without a dedicated network or security team. Reviewers also mention a learning curve, policy pushes of 20 to 30 minutes for small changes, gaps in third-party integration (for example with CrowdStrike or SentinelOne endpoints), logging limits, and occasional latency or support complaints [S11][S12].

## Objection 4: migration, overlapping contracts and "double paying"

- Customers already under contract with other vendors face overlapping payments when they switch. In February 2024, PANW offered deferred payments until customers left their legacy contracts, and warned of a 12 to 18-month revenue-growth lull as a result [S10]. An adviser quoted by Cybersecurity Dive said customers "don't want to double pay for cyber capabilities" and fear the execution risk of consolidating [S10]. The CEO described customer "spending fatigue" during transitions [S10].
- Gartner's two-year-plus timeline and its warning about switching costs [S2][S3] support this objection from the analyst side.

## Objection 5: dependence on a single vendor (lock-in)

- Gartner's guidance on weighing incumbent switching costs [S2][S3] and the reluctance to double pay [S10] are the documented forms of this concern. I found **no** primary analyst source that explicitly calls PANW's platform "lock-in", so this corpus does not make that claim.
- Integration breadth is the usual counter-argument. On its public-sector page, PANW cites 1,000+ out-of-the-box integrations and 350+ technology partners (see customers-industry-public-sector). Reviewers still flag specific integration gaps [S11].

## How this maps to a GenAI DLP requirement

| Likely customer concern | Evidence | What the requirement should pin down |
|---|---|---|
| "We already have a DLP / CASB vendor" | consolidation driver [S1][S2]; double-pay objection [S10] | Overlap with existing tools, contract end dates, coexistence period |
| "GenAI use is growing faster than policy" | [S4][S5][S6] | Inventory of GenAI apps, sanctioned vs unsanctioned lists, incident evidence |
| "Will it be too expensive or rigid to license?" | [S11][S12] | User counts, which modules are needed (DLP, AI Access, browser), term length |
| "Can my small team run it?" | skills gap [S8]; complexity [S9][S11] | Managed service or MSSP option, automation, reporting needs |

## Open questions / not verified

- The IBM IBV figures are as published in PANW's press release [S1]. Secondary summaries disagree on the share of platformized executives who view security as a value generator (95% versus 96%), and the press release gives neither figure, so both are excluded.
- I could not open the Gartner press release directly (HTTP 403). Its figures are cross-checked through Dark Reading coverage [S3] and search excerpts of the release [S2].
- I found no newer Gartner consolidation survey after 2022.
- Claims that PANW's free-product incentives "lock in" customers come from opinion newsletters, not primary sources, and are excluded.
- User-review figures (PeerSpot, G2) are self-selected samples and shift over time. Re-check them before quoting.
- The ISC2 2025 study figures were not checked; the 2024 figures are used.
