---
doc_id: customers-industry-financial-services
title: "Industry profile: financial services (banking, insurance, capital markets)"
collection: customers
summary: "What banks, insurers and broker-dealers typically need from Palo Alto Networks, with emphasis on data protection and GenAI use. Covers the regulators whose expectations shape requirements (NYDFS Part 500 and its 2024 AI letter, FINRA Notice 24-09, EU DORA, PCI DSS, privacy laws), PANW's financial-services positioning and published customers, and a 2026 SEC-disclosed bank incident involving an unauthorized AI tool."
as_of: 2026-11-18
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Financial Services cybersecurity (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/financial-services", date: "accessed 2026-11-29"}
  - {id: S2, title: "Industry Letter: Cybersecurity Risks Arising from Artificial Intelligence and Strategies to Combat Related Risks", publisher: "New York State Department of Financial Services", url: "https://www.dfs.ny.gov/industry-guidance/industry-letters/il20241016-cyber-risks-ai-and-strategies-combat-related-risks", date: "2024-10-16"}
  - {id: S3, title: "NYDFS Issues Letter Highlighting Cybersecurity Risks of AI (summary)", publisher: "McDermott Will & Emery", url: "https://www.mwe.com/?p=291881", date: "2024-10"}
  - {id: S4, title: "Regulatory Notice 24-09: FINRA Reminds Members of Regulatory Obligations When Using Generative AI and LLMs", publisher: "FINRA", url: "https://www.finra.org/rules-guidance/notices/24-09", date: "2024-06-27"}
  - {id: S5, title: "FINRA Reminds Members of Regulatory Obligations When Using Generative AI (legal update)", publisher: "Mayer Brown", url: "https://www.mayerbrown.com/en/insights/publications/2024/07/finra-reminds-members-of-regulatory-obligations-when-using-generative-artificial-intelligence-ai-and-large-language-models", date: "2024-07-01"}
  - {id: S6, title: "Digital Operational Resilience Act (DORA)", publisher: "European Securities and Markets Authority", url: "https://www.esma.europa.eu/digital-operational-resilience-act-dora", date: "accessed 2026-11-29"}
  - {id: S7, title: "Digital Operational Resilience Act Now in Effect for Financial Sector", publisher: "Jones Day", url: "https://www.jonesday.com/en/insights/2025/01/digital-operational-resilience-act-now-in-effect-for-financial-sector", date: "2025-01"}
  - {id: S8, title: "Now is the time for organizations to adopt the future-dated requirements of PCI DSS v4.x", publisher: "PCI Security Standards Council blog", url: "https://blog.pcisecuritystandards.org/now-is-the-time-for-organizations-to-adopt-the-future-dated-requirements-of-pci-dss-v4-x", date: "2024"}
  - {id: S9, title: "CB Financial Services Form 8-K (Item 1.05), event date May 7, 2026", publisher: "Boardroom Alpha (EDGAR mirror)", url: "https://www.boardroomalpha.com/sec/cbfv-8-k-2026-05-11-0001605301-26-000021", date: "2026-05-11"}
  - {id: S10, title: "Article on CB Financial Services unauthorized-AI disclosure", publisher: "diginomica", url: "https://diginomica.com/node/30772", date: "2026-06-30"}
  - {id: S11, title: "Palo Alto Networks Q1 FY2027 earnings call transcript coverage", publisher: "TradingKey", url: "https://www.tradingkey.com/news/transcripts/262311927-", date: "2026-11-18"}
  - {id: S12, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
  - {id: S13, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
---

# Industry profile: financial services (banking, insurance, capital markets)

## Why this segment matters to Palo Alto Networks

Financial services is one of the industries PANW names in its 10-K [S13]. Its industry page makes strong, unsourced penetration claims: PANW works with "9 of the top 10 largest U.S. banks", "9 of top 10 leading European banks" and "8 of the top 10 largest Asian banks" [S1]. These are vendor claims with no method or date given, so cite them as such.

Financial-services buyers show up among PANW's largest disclosed deals. In Q1 FY2027 (quarter ended October 31, 2026), management described an $85M deal with a "global financial institution" covering network security, virtual patching and expanded identity security [S11].

## What financial institutions typically need

PANW's own framing of financial-services needs [S1]:
- Secure digital transformation and omnichannel customer experiences, against attackers who target "identities, assets, and account credentials".
- Protecting the customer data behind analytics, and complying with privacy laws. The page names GDPR, CCPA and Brazil's LGPD.
- Managing vendor and supply-chain risk with Zero Trust.
- Handling "overlapping compliance regulations from authentication to Zero Trust".
- Modernizing legacy banking and trading platforms while cutting infrastructure cost.
- Supporting remote and branch staff, with SD-WAN and low latency.

### The GenAI and DLP angle

- **Regulated data meets GenAI.** Across PANW's customer telemetry, GenAI-related DLP incidents rose 2.5x in early 2025 and made up 14% of all data security incidents in SaaS traffic. Organizations used about 66 GenAI apps on average, 10% of them rated high risk [S12]. These figures are cross-industry, not specific to banks.
- **A disclosed bank incident.** On May 5, 2026, Community Bank, a subsidiary of CB Financial Services, learned of an internal incident involving "non-public customer information" handled "using an unauthorized artificial intelligence-based software application". It filed an Item 1.05 Form 8-K, stating the event date as May 7, 2026 [S9]. The filing says operations, account access and payment systems were not disrupted, and that no material financial impact is expected [S9]. Press coverage says an employee entered customer names, Social Security numbers and dates of birth into an unapproved chatbot [S10]. That level of detail comes from the press, not from the 8-K excerpt reviewed [S9][S10]. The case is a concrete public example of employees leaking regulated customer data into public GenAI tools.
- **Typical requirements that follow:** discover and classify which GenAI apps employees use; block or restrict unsanctioned apps; inspect prompts and uploads for account numbers, card data (PAN), national IDs and similar data; separate corporate from personal accounts; and keep audit evidence for regulators. These map to PANW products covered in the products collection (Enterprise DLP, AI Access Security, Prisma Access, Prisma Browser).

## Regulatory drivers (see compliance collection for detail)

| Regime | What bears on DLP / GenAI | Status / date | Source |
|---|---|---|---|
| NYDFS 23 NYCRR Part 500 + AI industry letter | The letter adds no new requirements. It explains how Part 500 applies to AI risk: covering AI in risk assessments, managing third parties and vendors, access controls (MFA), training on AI risk, and data management, including inventories of AI systems | Letter issued Oct 16, 2024 | [S2][S3] |
| FINRA Regulatory Notice 24-09 | FINRA's rules are "technology neutral" and apply whether a firm builds its own GenAI tool or uses a vendor's. Firms should evaluate GenAI tools before deploying them. Supervision (Rule 3110) and communications (Rule 2210) are among the rules commentators flag | Issued June 27, 2024 | [S4][S5] |
| EU DORA (Regulation (EU) 2022/2554) | ICT risk management, incident reporting, and ICT third-party risk: due diligence, required contract clauses, and a register of arrangements. A GenAI SaaS provider can be an ICT third party | Applies from Jan 17, 2025 | [S6][S7] |
| PCI DSS v4.0.1 | Protecting cardholder data. The 51 future-dated v4.0 requirements became mandatory on Mar 31, 2025 | Effective Mar 31, 2025 | [S8] |
| GDPR, CCPA, LGPD | Privacy laws named on PANW's financial-services page | ongoing | [S1] |

Other U.S. regimes that commonly come up in bank requirements, such as GLBA, SOX and the SEC's Regulation S-P, are covered in the compliance collection (for example compliance/sox.md). They were not re-verified for this industry file.

## PANW products positioned for financial services

From the industry page [S1]:
- **Prisma Access** for cloud-delivered security for users and apps, including remote and branch staff.
- **Prisma Cloud** for multi-cloud security and hybrid migration, as named on the page. Other PANW pages now market a CNAPP under the Cortex Cloud name; see the products collection.
- **Cortex** (XDR, referenced in PCI material) for security operations.
- **Unit 42** for threat intelligence and incident response.
- SD-WAN and branch optimization.
- Whitepapers referenced: PCI, the SWIFT Customer Security Controls Framework, and the CRI Profile [S1].

The industry page does not specifically promote GenAI or DLP products for financial services, though its navigation links to Prisma AIRS and "Secure AI by Design" [S1]. A requirement analyst should therefore pull GenAI DLP capabilities from the product documents, not from this industry page.

## Named public customers (PANW-published)

- **Better**, a digital-first homeownership company: a story about ease of use, remote/hybrid support and cost savings [S1].
- **Resolution Life Australasia**, a life insurer: secure-by-design, platform consolidation and cloud-native security [S1].
- An unnamed "major financial institution" featured in a Unit 42 insider-threat investigation video [S1].

Deep-dive case studies, where available, are in the customers case-study files.

## Typical buying pattern in this industry

- Large banks usually already run PANW NGFWs, given the top-10 bank claims [S1]. A GenAI DLP requirement therefore tends to be an extension of an existing estate, through Prisma Access or NGFW subscriptions, rather than a new vendor relationship.
- Regulators want documented, testable controls. NYDFS expects AI to be covered in risk assessments and vendor management [S2][S3]. FINRA expects firms to evaluate tools before deployment [S4]. Requirements should therefore call for policy evidence, logging and reporting as well as blocking.
- DORA's third-party provisions [S6][S7] mean an EU bank will also scrutinize PANW itself as an ICT provider, for example on contract terms, data location and exit planning.

## Open questions / not verified

- The "9 of the top 10 largest U.S. banks" and similar claims [S1] have no stated source, date or method.
- I did not open the full NYDFS letter [S2]. Its content above relies on law-firm summaries [S3] that agree with each other. Check the exact list of controls against the letter.
- **CB Financial Services:** the 8-K [S9] describes an "unauthorized artificial intelligence-based software application". The data elements (SSNs, dates of birth) and the "chatbot" detail come from press coverage [S10]. Other reposts give conflicting figures, such as about 1,200 customers affected; I could not verify them and excluded them.
- I found no PANW-published financial-services customer story specific to GenAI DLP.
- DORA entity-type count: ESMA cites 21 types [S6] and Jones Day cites 20 [S7]. Not material here.
