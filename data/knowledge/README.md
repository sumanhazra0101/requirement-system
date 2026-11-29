# Knowledge Corpus: Palo Alto Networks and Its Customer Base

This is the public-source knowledge base for the Enterprise Requirement Analysis Agent prototype. It covers Palo Alto Networks, its products, customers and market, and the regulations that drive data-protection requirements such as GenAI data loss prevention (stopping sensitive data leaking into public GenAI tools such as ChatGPT). It is general knowledge, not written for any one case. Agents search this corpus to ground requirements and cite them.

- **Retrieved:** 2026-11-29. Each file's `as_of` field gives the date its facts were true.
- **Classification:** public. Only public sources were used, and no personal data about private individuals is included.
- **Scope:** 58 documents, about 66,000 body words, and about 405 unique sources (see `sources.csv`).

## Collections

| Folder | What it holds | Files | Body words |
|---|---|---|---|
| `company/` | Profile, financials and key metrics, platform and brand map, platformization strategy, acquisitions. Based mainly on the FY2026 10-K, the Q1 FY2027 10-Q and earnings releases | 5 | ~6,100 |
| `customers/` | Segments and regions, Fortune 100 / Global 2000 penetration, seven industry files, buying drivers and objections, and 12 published case studies with an index | 22 | ~16,700 |
| `products/` | Enterprise DLP, AI Access Security, SaaS Security, data classification and DSPM, Prisma Access/SASE (incl. explicit-proxy locations, PAC files and proxy chaining), Prisma Browser, Prisma AIRS, Strata Cloud Manager and NGFW, deployment/licensing/integration, and a GenAI DLP requirement-to-capability map | 10 | ~16,300 |
| `compliance/` | GDPR, HIPAA, PCI DSS, SOX, EU AI Act, NIST AI RMF (incl. AI 600-1), India DPDP Act and Rules, DORA (EU financial-sector ICT risk and third-party contracts), MiFID II record-keeping, German works council co-determination (BetrVG §87(1) no. 6), and how Palo Alto Networks positions itself against them | 11 | ~15,500 |
| `market/` | Market sizing and GenAI-leak statistics, analyst positioning, six competitor profiles (Zscaler, Netskope, Microsoft Purview, Cisco, Fortinet, CrowdStrike), a GenAI DLP competitive landscape with the AI-security M&A wave, and the 2023 Samsung ChatGPT incident | 10 | ~11,100 |

**Start here for a GenAI DLP requirement:** `products-genai-dlp-solution-map`, then `products-ai-access-security`, `products-enterprise-dlp`, `products-prisma-access-browser`, `products-deployment-licensing-integration`, and the compliance file that matches the customer's jurisdiction or industry.

## Document conventions

- Every file starts with YAML front matter: `doc_id`, `title`, `collection`, `summary`, `as_of`, `retrieved`, `classification` and `sources`. Source IDs (`S1`, `S2`, ...) are **local to each file**.
- Facts carry inline tags such as `[S3]` that point to that file's source list. Text marked **Inference** is the author's reasoning, not a sourced fact.
- Each `##` heading is meant to be a chunk boundary. Every file ends with **Open questions / not verified**.
- Quotes are kept short (under about 25 words). Everything else is paraphrased.
- `sources.csv` gives every unique source (deduplicated by URL) a global ID (`G###`). Its `cited_by` column lists `doc_id:local_id` pairs, so a local citation can be resolved to a global source.

## File index

| doc_id | Title | as_of | Words | Path |
|---|---|---|---|---|
| `company-acquisitions` | Palo Alto Networks: Major Acquisitions, 2023 to 2026 | 2026-11-19 | 1233 | `company/acquisitions.md` |
| `company-profile` | Palo Alto Networks: Company Profile | 2026-10-31 | 1367 | `company/company-profile.md` |
| `company-financials-and-scale` | Palo Alto Networks: Financials, Key Metrics and Scale | 2026-10-31 | 1448 | `company/financials-and-scale.md` |
| `company-platformization-strategy` | Palo Alto Networks: Platformization Strategy | 2026-11-18 | 946 | `company/platformization-strategy.md` |
| `company-platforms-and-portfolio` | Palo Alto Networks: Platforms and Product Portfolio Map | 2026-09-10 | 1074 | `company/platforms-and-portfolio.md` |
| `compliance-dora` | DORA (Regulation (EU) 2022/2554): ICT protection, third-party risk and contract terms that apply to a DLP or inspection service | 2026-11-29 | 1766 | `compliance/dora.md` |
| `compliance-eu-ai-act` | EU AI Act: obligations, application timeline (as amended by the 2026 Digital Omnibus) and relevance to enterprise GenAI use | 2026-10-01 | 1383 | `compliance/eu-ai-act.md` |
| `compliance-gdpr` | GDPR: requirements bearing on DLP and employee use of public GenAI tools | 2026-11-09 | 1640 | `compliance/gdpr.md` |
| `compliance-germany-betrvg-87-works-council` | Germany: works council co-determination over monitoring technology (BetrVG §87(1) no. 6) and what it means for rolling out DLP and GenAI controls | 2026-11-29 | 985 | `compliance/germany-betrvg-87-works-council.md` |
| `compliance-hipaa` | HIPAA: Privacy, Security and Breach Notification Rules applied to GenAI data loss | 2026-07-08 | 1492 | `compliance/hipaa.md` |
| `compliance-india-dpdp-act` | India's Digital Personal Data Protection Act 2023 and DPDP Rules 2025: phased obligations relevant to GenAI data loss | 2026-11-29 | 1644 | `compliance/india-dpdp-act.md` |
| `compliance-mifid-ii-record-keeping` | MiFID II record-keeping: recording of telephone and electronic communications (Art 16(7), Delegated Regulation 2017/565 Art 76) and employee use of GenAI chat | 2026-11-29 | 1127 | `compliance/mifid-ii-record-keeping.md` |
| `compliance-nist-ai-rmf` | NIST AI RMF 1.0 and the Generative AI Profile (NIST AI 600-1): actions relevant to GenAI data leakage | 2026-04-07 | 1277 | `compliance/nist-ai-rmf.md` |
| `compliance-palo-alto-positioning` | How Palo Alto Networks positions its products against data-protection and AI regulations, and its own certifications | 2026-11-29 | 1749 | `compliance/palo-alto-compliance-positioning.md` |
| `compliance-pci-dss` | PCI DSS v4.0.1: cardholder data controls relevant to GenAI data loss | 2026-10-07 | 1237 | `compliance/pci-dss.md` |
| `compliance-sox` | Sarbanes-Oxley (SOX) and SEC cyber disclosure: why GenAI data loss is an ICFR and disclosure concern | 2026-11-29 | 1186 | `compliance/sox.md` |
| `customers-buying-drivers-and-objections` | Why customers buy Palo Alto Networks, and what holds them back | 2026-11-29 | 1403 | `customers/buying-drivers-and-objections.md` |
| `customers-case-studies-index` | Index of published Palo Alto Networks customer case studies | 2026-11-29 | 1037 | `customers/case-studies-index.md` |
| `customers-case-study-banco-inter` | Case study: Banco Inter — SOC consolidation from Splunk to Cortex XSIAM | 2026-01-01 | 386 | `customers/case-study-banco-inter.md` |
| `customers-case-study-banco-pan` | Case study: Banco PAN — replacing VPN with Prisma Access and NGFW-based Zero Trust | 2025-01-01 | 479 | `customers/case-study-banco-pan.md` |
| `customers-case-study-birlasoft` | Case study: Birlasoft (India) — NGFW, cloud-delivered security services and SD-WAN, exploring Prisma Browser for GenAI governance | 2026-07-01 | 411 | `customers/case-study-birlasoft.md` |
| `customers-case-study-globalgig` | Case study: Globalgig — SASE-first architecture and GenAI guardrails for a 100% remote workforce | 2026-05-13 | 805 | `customers/case-study-globalgig.md` |
| `customers-case-study-koctas` | Case study: Koçtaş — replacing a legacy VPN with Prisma Access and ADEM for a 400-store retailer | 2023-12-01 | 313 | `customers/case-study-koctas.md` |
| `customers-case-study-medquest-imaging` | Case study: MedQuest Imaging — Prisma SASE, SD-WAN and Strata Cloud Manager for an M&A-driven healthcare network | 2026-04-01 | 508 | `customers/case-study-medquest-imaging.md` |
| `customers-case-study-midas-safety` | Case study: Midas Safety — Prisma SASE for a multi-country glove manufacturer across South Asia | 2025-07-01 | 519 | `customers/case-study-midas-safety.md` |
| `customers-case-study-nkgsb-bank` | Case study: NKGSB Co-operative Bank (India) — NGFW, Panorama and Cortex XDR for faster incident response | 2023-07-01 | 377 | `customers/case-study-nkgsb-bank.md` |
| `customers-case-study-palo-alto-networks-it` | Case study: Palo Alto Networks IT (customer zero) — Prisma Browser rollout to 20,000+ employees | 2025-04-01 | 477 | `customers/case-study-palo-alto-networks-it.md` |
| `customers-case-study-st-james-schools` | Case study: St James Schools — GenAI visibility and pupil data protection with Prisma Browser | 2026-04-01 | 563 | `customers/case-study-st-james-schools.md` |
| `customers-case-study-tyson-foods` | Case study: Tyson Foods — platformization across SOC (Cortex XSIAM), network (VM-Series, Strata Cloud Manager) and remote access (Prisma Access) | 2026-04-01 | 540 | `customers/case-study-tyson-foods.md` |
| `customers-case-study-uk-central-government-department` | Case study: UK central government department — consolidating four firewall brands onto Prisma Access and NGFW | 2024-05-01 | 455 | `customers/case-study-uk-central-government-department.md` |
| `customers-industry-education` | Industry profile: education (K-12 and higher education) | 2026-11-29 | 980 | `customers/industry-education.md` |
| `customers-industry-financial-services` | Industry profile: financial services (banking, insurance, capital markets) | 2026-11-18 | 1177 | `customers/industry-financial-services.md` |
| `customers-industry-healthcare` | Industry profile: healthcare (providers, health systems, payers) | 2026-11-29 | 986 | `customers/industry-healthcare.md` |
| `customers-industry-manufacturing-ot` | Industry profile: manufacturing and operational technology (OT) | 2026-11-29 | 947 | `customers/industry-manufacturing-ot.md` |
| `customers-industry-public-sector` | Industry profile: public sector (federal, state and local government) | 2026-11-29 | 1077 | `customers/industry-public-sector.md` |
| `customers-industry-retail` | Industry profile: retail and consumer businesses | 2026-11-29 | 780 | `customers/industry-retail.md` |
| `customers-industry-telecom` | Industry profile: telecommunications and service providers (5G, managed security) | 2026-11-29 | 978 | `customers/industry-telecom.md` |
| `customers-segments-and-regions` | Palo Alto Networks customer base: segments, penetration, regions and go-to-market | 2026-11-18 | 1487 | `customers/segments-and-regions.md` |
| `market-analyst-positioning` | Analyst Positioning of Palo Alto Networks and Peers | 2026-10-08 | 1409 | `market/analyst-positioning.md` |
| `market-competitive-landscape-genai-dlp` | GenAI DLP Competitive Landscape and AI-Security M&A | 2026-11-23 | 1336 | `market/competitive-landscape-genai-dlp.md` |
| `market-competitor-cisco` | Competitor Profile: Cisco | 2026-08-12 | 848 | `market/competitor-cisco.md` |
| `market-competitor-crowdstrike` | Competitor Profile: CrowdStrike | 2026-11-23 | 897 | `market/competitor-crowdstrike.md` |
| `market-competitor-fortinet` | Competitor Profile: Fortinet | 2026-10-28 | 879 | `market/competitor-fortinet.md` |
| `market-competitor-microsoft-purview` | Competitor Profile: Microsoft Purview | 2026-11-24 | 1056 | `market/competitor-microsoft-purview.md` |
| `market-competitor-netskope` | Competitor Profile: Netskope | 2026-09-01 | 928 | `market/competitor-netskope.md` |
| `market-competitor-zscaler` | Competitor Profile: Zscaler | 2026-11-23 | 1119 | `market/competitor-zscaler.md` |
| `market-overview` | SASE, DLP and GenAI Security Market Overview | 2026-11-29 | 1735 | `market/market-overview.md` |
| `market-samsung-chatgpt-incident-2023` | The 2023 Samsung ChatGPT incident: source code and meeting notes pasted into a public chatbot, and the company-wide restriction that followed | 2023-05-19 | 896 | `market/samsung-chatgpt-incident-2023.md` |
| `products-ai-access-security` | Palo Alto Networks AI Access Security: GenAI app discovery, risk scoring, controls and DLP on prompts | 2026-11-25 | 1541 | `products/ai-access-security.md` |
| `products-data-classification` | How Palo Alto Networks classifies data: patterns, ML classifiers, EDM, IDM, dictionaries, and DSPM (Dig Security to Cortex Data Security) | 2026-11-20 | 1191 | `products/data-classification-and-data-security.md` |
| `products-deployment-licensing-integration` | Deploying and licensing Enterprise DLP, AI Access Security, SaaS Security and Prisma Access: prerequisites, bundles and integrations | 2026-11-29 | 1717 | `products/deployment-licensing-integration.md` |
| `products-enterprise-dlp` | Palo Alto Networks Enterprise DLP: architecture, enforcement points, detection methods and documented limits | 2026-11-20 | 2146 | `products/enterprise-dlp.md` |
| `products-genai-dlp-solution-map` | GenAI DLP capability map: Palo Alto Networks components against the typical sub-requirements of stopping sensitive data leaking to public GenAI tools | 2026-11-25 | 1643 | `products/genai-dlp-solution-map.md` |
| `products-prisma-access-sase` | Prisma Access and Prisma SASE: architecture, connection methods, licensing and limits | 2026-11-29 | 2498 | `products/prisma-access-and-prisma-sase.md` |
| `products-prisma-access-browser` | Prisma Browser (formerly Prisma Access Browser): Talon origins, data controls and GenAI controls | 2026-11-29 | 1388 | `products/prisma-access-browser.md` |
| `products-prisma-airs` | Prisma AIRS: AI runtime, model, red-teaming and agent security | 2026-11-29 | 1587 | `products/prisma-airs.md` |
| `products-saas-security` | Palo Alto Networks SaaS Security: inline CASB, API CASB (Data Security), SSPM and licensing | 2026-08-12 | 1023 | `products/saas-security.md` |
| `products-strata-cloud-manager-ngfw` | Strata Cloud Manager, Panorama and PAN-OS NGFWs: management plane, form factors, cloud-delivered security services and DLP enforcement | 2026-11-29 | 1581 | `products/strata-cloud-manager-and-ngfw.md` |

## Method

1. **Research split.** The work was split by collection, and each researcher covered only its own folder. Sources were preferred in this order: paloaltonetworks.com (product pages, TechDocs at docs.paloaltonetworks.com, customer stories, press releases, investor relations), then SEC EDGAR filings, then official legal texts (EUR-Lex, eCFR/HHS, PCI SSC, SEC, NIST, MeitY), then reputable press and analysts.
2. **Primary financials.** The FY2026 10-K (filed 2026-09-10) and the Q1 FY2027 10-Q (filed 2026-11-19) were downloaded from EDGAR and read directly for segment, geographic, headcount and acquisition-consideration figures. Earnings-call metrics come from third-party transcripts and are labelled as such.
3. **Cross-checking.** Numbers were checked against a second source where possible. Where sources disagree, both values are given, and the conflict is listed below or in the file's open questions. Claims that could not be verified were dropped or moved to "not verified".
4. **Validation.** A script parsed every front matter block as YAML, checked the required keys and that `collection` matches the folder, confirmed every inline `[S#]` tag resolves to a listed source and that every file has an open-questions section, and then built `sources.csv`.
5. **Vendor claims.** Vendor statements (Palo Alto Networks and competitors) are attributed as claims. Customer outcomes are reported as published, not independently verified.

## Known gaps

- **No published GenAI-DLP customer outcome.** No Palo Alto Networks case study was found with measured results for Enterprise DLP or AI Access Security. The closest are Prisma Browser stories (Globalgig, St James Schools). See `customers-case-studies-index`.
- **Product-level metrics.** There is no public revenue, ARR or customer count for Enterprise DLP or AI Access Security. Prisma AIRS ARR (about $170M, 1,000+ customers) and SASE ARR growth (+30%) come from an auto-generated third-party transcript of the Q1 FY2027 call. The official slides returned HTTP 403.
- **Platformization counts.** The cumulative platformized-customer count and the 4,000+ FY2030 target appear only in secondary sources (Zacks).
- **Pricing.** List prices for Enterprise DLP, AI Access Security, Prisma Access and Prisma Browser are not public. Licensing structure is covered but prices are not.
- **Regional detail.** The theater split (Americas, EMEA, APAC) is reported, but India- or country-level revenue is not disclosed. The full list of Enterprise DLP inspection regions was not confirmed.
- **Compliance-scope details.** It is not confirmed which products each attestation (FedRAMP, SOC 2, ISO, etc.) covers, whether AI Access Security is available in FedRAMP environments, or whether Palo Alto Networks signs HIPAA BAAs.
- **Moving targets.** The EU AI Act timeline (Digital Omnibus), the HIPAA Security Rule update (delayed) and the DPDP Rules phase dates may change after `as_of`. Re-check them before relying on them.
- **Research budget.** The shared web-search budget ran out late in the work, so some final checks in `market/` were done with direct page fetches only.

## Notable conflicting figures (both values kept in the files)

| Topic | Values | Where |
|---|---|---|
| Customer count | "70,000+" (Sep 2026 release) vs "75,000+" (Nov 2026 release and homepage) vs "nearly 70,000 network security customers" (CEO, Q1 FY27 call) | company-profile, customers-segments-and-regions |
| Fortune 100 | "almost all" (10-K) vs "95%" (homepage) | company-profile |
| Acquisition values | Announced vs filed consideration: CyberArk ~$25B vs $21.1B; Chronosphere $3.35B vs ~$3.0B; Talon ~$625M (press) vs $459M; Dig ~$400M (press) vs $255M; Koi ~$400M (press) vs $231M | company-acquisitions |
| Portkey close date | 2026-05-29 (10-K, press release) vs 2026-04-30 (XBRL tag, which is the announcement date) | company-acquisitions |
| GenAI app catalog size | 500+ (docs) vs 600+ (2024 blog) vs 4,000+ (product page) | products-ai-access-security |
| Enterprise DLP max file size | 1–20 MB (older docs) vs up to 100 MB (newer docs) | products-enterprise-dlp |
| SASE market size | Gartner >$18B (2026) vs Dell'Oro $17B by 2029, later $24B by 2030 | market-overview |
| DPDP Rules notification | 13 vs 14 Nov 2025 | compliance-india-dpdp-act |
| SSE MQ 2026 date | 29 vs 30 Jul 2026 (vendor releases) | market-analyst-positioning |
