---
doc_id: market-competitor-crowdstrike
title: "Competitor Profile: CrowdStrike"
collection: market
summary: "CrowdStrike is the endpoint-security leader. It competes with Palo Alto Networks' Cortex and, increasingly, in data and AI security through Falcon Data Protection, its Pangea (AI detection and response) and Seraphic (enterprise browser) acquisitions, and its pending all-stock acquisition of Zscaler announced on 23 November 2026. Once that closes, CrowdStrike becomes a direct SASE competitor for GenAI DLP."
as_of: 2026-11-23
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "CrowdStrike Reports Third Quarter Fiscal Year 2027 Financial Results (Form 8-K Ex. 99.1)", publisher: "CrowdStrike via SEC EDGAR", url: "https://www.sec.gov/Archives/edgar/data/0001535527/000153552726000035/crwd-20261123xex991.htm", date: "2026-11-23"}
  - {id: S2, title: "CrowdStrike Reports Fourth Quarter and Fiscal Year 2026 Financial Results (Form 8-K Ex. 99.1)", publisher: "CrowdStrike via SEC EDGAR", url: "https://www.sec.gov/Archives/edgar/data/1535527/000153552726000007/crwd-20260303xex991.htm", date: "2026-03-03"}
  - {id: S3, title: "CrowdStrike to Acquire Zscaler, Bringing Network Security and Zero Trust to the Falcon Platform (Form 8-K Ex. 99.1)", publisher: "CrowdStrike via SEC EDGAR", url: "https://www.sec.gov/Archives/edgar/data/0001535527/000110465926130785/tm2630454d1_ex99-1.htm", date: "2026-11-23"}
  - {id: S4, title: "CrowdStrike to Acquire Pangea to Secure Every Layer of Enterprise AI", publisher: "CrowdStrike", url: "https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-acquire-pangea-secure-every-layer-enterprise-ai", date: "2025-09-16"}
  - {id: S5, title: "CrowdStrike to acquire Pangea to launch AI detection and response (AIDR)", publisher: "SecurityWeek", url: "https://www.securityweek.com/crowdstrike-to-acquire-pangea-to-launch-ai-detection-and-response-aidr/", date: "2025-09-16"}
  - {id: S6, title: "CrowdStrike to Acquire Seraphic, Turning Any Browser into a Secure Enterprise Browser", publisher: "CrowdStrike", url: "https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-acquire-seraphic-turning-any-browser-secure", date: "2026-01-13"}
  - {id: S7, title: "CrowdStrike to acquire browser security firm Seraphic for $420 million", publisher: "SecurityWeek", url: "https://www.securityweek.com/crowdstrike-to-acquire-browser-security-firm-seraphic-for-420-million/", date: "2026-01-13"}
  - {id: S8, title: "CrowdStrike Stops GenAI Data Leaks with Unified Data Protection", publisher: "CrowdStrike", url: "https://www.crowdstrike.com/en-us/blog/crowdstrike-stops-genai-data-leaks-with-unified-data-protection/", date: "2025-09-18"}
  - {id: S9, title: "Falcon Seraphic Enterprise Browser: AI Security", publisher: "CrowdStrike", url: "https://www.crowdstrike.com/en-us/platform/falcon-seraphic-enterprise-browser/ai-security/", date: "2026-11"}
  - {id: S10, title: "CrowdStrike to buy identity security firm SGNL for $740 million in cash", publisher: "SecurityWeek", url: "https://www.securityweek.com/crowdstrike-to-buy-identity-security-firm-sgnl-for-740-million-in-cash/", date: "2026-01"}
---

# Competitor Profile: CrowdStrike

## At a glance

| Item | Value | Period | Source |
|---|---|---|---|
| Fiscal year end | 31 January | | [S2] |
| FY2026 revenue | $4.81B, +22% (subscription $4.56B, +21%) | FY ended 31 Jan 2026 | [S2] |
| ARR at FY2026 end | $5.25B, +24%; net new ARR for FY2026 a record $1.01B | 31 Jan 2026 | [S2] |
| Q3 FY2027 revenue | about $1.58B, +28% (subscription about $1.50B, +29%) | quarter ended 31 Oct 2026 | [S1] |
| Ending ARR | $6.26B, +27%; net new ARR $419.2M (a record) | 31 Oct 2026 | [S1] |
| Module adoption | 52% of subscription customers use 6+ modules; 36% use 7+; 26% use 8+ | 31 Oct 2026 | [S1] |
| Pending deal | Acquisition of Zscaler, about $43.9B enterprise value, all-stock | announced 23 Nov 2026 | [S1][S3] |

## The Zscaler acquisition (pending)

- **Terms:** 1.135 CrowdStrike shares per Zscaler share, an implied $260.41 per share and about a 34% premium. The enterprise value is about $43.9B. CrowdStrike holders would own about 84.1% afterwards [S3].
- **Close:** expected in the second half of CrowdStrike's fiscal 2028, subject to Zscaler shareholder and regulatory approvals [S3].
- **Stated rationale:** bring Zscaler's Zero Trust SASE/SSE, data protection and "Zero Trust for AI Safety" onto the Falcon platform, and merge device and network telemetry. CrowdStrike claims the combined company would start with more than $10B of ARR, about $1B of annualized revenue synergies within 30 months and $500M of cost synergies within 18-24 months [S3].
- **CFO view:** "significantly and immediately accretive" to free cash flow per share on close, before synergies [S1].

**Implication for Palo Alto Networks (inference, not sourced):** today Palo Alto Networks is the main vendor selling endpoint (Cortex), SASE (Prisma) and firewall (Strata) under one brand. After close, CrowdStrike plus Zscaler would offer an endpoint-plus-SSE platform of comparable breadth. The "platformization" argument would then become a contest between two platforms rather than a platform against point products.

## Data and AI security portfolio

### Falcon Data Protection (endpoint-centric DLP)

Announced on 18 September 2025 at Fal.Con 2025 [S8]:
- visibility and enforcement across **browsers, local applications, shadow AI services and cloud data flows**;
- **client network inspection** that stops sensitive data leaving local apps and monitors cloud and SaaS transmissions;
- **process access control** that stops unauthorized GenAI tools on the endpoint, for example local GenAI clients, from reading classified files;
- cloud runtime detection of risky data flows from ML and GenAI workloads, which can trigger Falcon Fusion SOAR playbooks;
- a GenAI dashboard enriched with Charlotte AI.

CrowdStrike positions this against tools that "only provide browser-based coverage" [S8]. At announcement the timing was **beta in November 2025 and GA by the end of January 2026**. That timing was forward-looking, and GA was not confirmed for this corpus.

### Pangea: AI detection and response (AIDR)

- Announced on 16 September 2025. The price was reported at **about $260M** and was not officially disclosed [S4][S5].
- CrowdStrike frames it as securing "the interactions: prompts, responses, and agent communications", while Falcon protects endpoints, cloud, data, identities and models [S4].
- In the Q3 FY2027 release, **Falcon Guardian**, which inspects prompts for injection, jailbreaks and sensitive-data leakage [S9], was reported to have **passed $100M in ARR** in its first year, shortly after the quarter ended [S1]. The same release mentions AI Gateway, AI Kill Switch and an Agentic Identity Provider, an agreement to acquire Fiddler, and the acquisition of Dreadnode [S1].

### Seraphic: enterprise browser security

- Announced on 13 January 2026. The price was reported at **about $420M** and was not officially disclosed [S6][S7].
- It provides in-session protection inside Chrome, Edge, Safari, Firefox and agentic browsers, on managed and unmanaged devices [S6].
- As **Falcon Seraphic Enterprise Browser**, it identifies sanctioned and shadow AI apps, blocks regulated data, IP, credentials and source code from being sent to unsanctioned GenAI, and applies context-aware rules such as read-only access or managed-device-only use [S9].
- CrowdStrike announced it alongside the **SGNL** identity acquisition (about $740M in cash) [S7][S10].

## How CrowdStrike compares with Palo Alto Networks for GenAI DLP

| Control point | CrowdStrike (today) | CrowdStrike after the Zscaler close | Palo Alto Networks |
|---|---|---|---|
| Endpoint | Falcon Data Protection [S8] | same | Cortex (see `products/`) |
| Browser | Falcon Seraphic Enterprise Browser [S9] | same | Prisma Browser (see `products/`) |
| Network / SSE inline | none native in sources reviewed (client network inspection on the endpoint only [S8]) | Zscaler Zero Trust Exchange [S3] | Prisma Access and NGFW |
| Prompt and runtime AI security | Falcon Guardian / Pangea AIDR [S1][S4] | same | Prisma AIRS |

## Open questions / not verified

- The GA date of the GenAI capabilities in Falcon Data Protection was not confirmed (planned for January 2026) [S8].
- Whether the Seraphic acquisition closed was not confirmed. It was expected in CrowdStrike's Q1 FY2027.
- The Pangea and Seraphic prices are press reports, not company disclosures [S5][S7].
- A 2024 CrowdStrike acquisition of Flow Security (data security) appeared in background knowledge but was not verified in this session, so it is excluded.
- The regulatory risk to the Zscaler deal and the fate of overlapping products are not disclosed.
