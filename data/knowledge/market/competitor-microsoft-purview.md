---
doc_id: market-competitor-microsoft-purview
title: "Competitor Profile: Microsoft Purview"
collection: market
summary: "Microsoft Purview is Microsoft's data security and compliance suite. For third-party GenAI apps like ChatGPT it offers endpoint DLP, Edge-browser inline DLP, DSPM for AI and a network data security layer that relies on SASE partners, including Palo Alto Networks Prisma Access. It is both a competitor and an integration partner for Palo Alto Networks, and its licensing and coverage limits are documented here."
as_of: 2026-11-24
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Use Microsoft Purview to manage data security and compliance for other AI apps", publisher: "Microsoft Learn", url: "https://learn.microsoft.com/en-us/purview/ai-other-apps", date: "2026-05-01"}
  - {id: S2, title: "Learn about Microsoft Purview Network Data Security", publisher: "Microsoft Learn", url: "https://learn.microsoft.com/en-us/purview/dlp-network-data-security-learn", date: "2026-11-23"}
  - {id: S3, title: "Building layered protection: New Microsoft Purview data security controls for the browser and network", publisher: "Microsoft Tech Community", url: "https://techcommunity.microsoft.com/blog/microsoft-security-blog/-/4395071", date: "2025-03-24"}
  - {id: S4, title: "MC1257999 - Microsoft Purview DLP: Unmanaged cloud app discovery and protection with Microsoft Purview and Palo Alto Prisma Access", publisher: "Microsoft 365 Message Center (via mc.merill.net)", url: "https://mc.merill.net/message/MC1257999", date: "2026-11-02"}
  - {id: S5, title: "Microsoft Cloud and AI strength fuels fourth quarter results", publisher: "Microsoft", url: "https://news.microsoft.com/source/2026/07/29/microsoft-cloud-and-ai-strength-fuels-fourth-quarter-results-4", date: "2026-07-29"}
  - {id: S6, title: "Microsoft FY26 Fourth Quarter Earnings Conference Call transcript", publisher: "Microsoft", url: "https://microsoft.com/en-us/investor/earnings/FY-2026-Q4/Document/DownloadDocument/33/TranscriptFY26Q4.docx", date: "2026-07-29"}
  - {id: S7, title: "Microsoft security revenue surpasses $20B", publisher: "Cybersecurity Dive", url: "https://www.cybersecuritydive.com/news/microsoft-20b-security-revenue/641498/", date: "2023-01"}
  - {id: S8, title: "Data Loss Prevention Market Size report", publisher: "Global Market Insights", url: "https://www.gminsights.com/industry-analysis/data-loss-prevention-market", date: "2026-09"}
  - {id: S9, title: "Netskope strengthens relationship with Microsoft to streamline data discovery, classification and protection", publisher: "Netskope (vendor-published)", url: "https://www.netskope.com/press-releases/netskope-strengthens-relationship-with-microsoft-to-streamline-data-discovery-classification-and-protection-across-the-enterprise", date: "2025"}
---

# Competitor Profile: Microsoft Purview

## Why Purview matters in a GenAI DLP deal

Most large enterprises already license Microsoft 365, and Microsoft Purview's classifiers and sensitivity labels are often already deployed. When a customer asks for "stop data leaking into ChatGPT", Purview is frequently the incumbent alternative, and the line between competitor and partner is blurred. Microsoft extends Purview DLP to the network **through SASE partners**, and Palo Alto Networks Prisma Access is one of them [S2][S3][S4]. Global Market Insights names Microsoft Purview first in its list of leading DLP players [S8].

## Company scale

- Microsoft's fiscal 2026 (ended 30 June 2026) revenue surpassed **$331 billion, up 18%** [S5][S6].
- Microsoft does not report security revenue separately. Its last widely reported disclosure was that security revenue had passed **$20 billion** over the trailing twelve months, announced in January 2023 [S7]. No newer verified figure was found.

## Purview controls for third-party AI apps (ChatGPT, Gemini, DeepSeek, etc.)

Microsoft documents four enforcement layers [S1][S2]:

| Layer | What it does | Key prerequisites and limits | Source |
|---|---|---|---|
| **Endpoint DLP** | Warns or blocks users sharing sensitive data with browser-based GenAI sites, e.g. pasting card numbers into ChatGPT. Can block file upload by sensitivity label | Windows devices onboarded to Purview, plus the Purview browser extension for most capabilities | [S1] |
| **Browser data security (Edge for Business)** | Inline detection in the Edge browser; can block typed prompts containing sensitive data | Edge only; for retention, eDiscovery and communication compliance, support is "restricted to the Edge browser, for ChatGPT, Microsoft Chat (consumer version), Google Gemini, and DeepSeek"; pay-as-you-go billing | [S1][S3] |
| **Network data security** | Classifies and blocks sensitive text and files sent to unmanaged cloud and AI apps (ChatGPT, Gemini, Claude), plus cloud storage, webmail, forms and social media | Needs a SASE, firewall or secure browser integration (see below); actions are audit or block | [S2] |
| **DSPM for AI** | Discovery of AI use, reports, and one-click policies, e.g. "Block sensitive info sharing to AI apps in Edge" | Browser extension plus device onboarding; data appears after at least a day | [S1] |

Purview also extends **Insider Risk Management** (a "Risky AI usage" policy template), **communication compliance**, **eDiscovery**, **retention** and **Compliance Manager AI regulation templates** to AI interactions [S1]. **Sensitivity labels and label-less encryption are not supported** for third-party AI interactions [S1].

Managing third-party AI interactions in Purview **requires pay-as-you-go billing** to be enabled in the tenant [S1].

## Network data security in detail (updated 23 Nov 2026)

Supported integrations [S2]:
- **Microsoft Entra Global Secure Access.** It requires Microsoft 365 E7 seats, or Purview E5 plus Entra Internet Access licenses. It supports all activities and actions.
- **Azure Firewall** (preview). It requires Purview E5 plus Azure Firewall Premium with an AI Security add-on.
- **Non-Microsoft SASE and secure browser solutions**, listed in the Purview DLP "Security Store", in GA or preview depending on the integration. These require Purview E5 **and** pay-as-you-go billing. Billing is **per request** (each network call from a device or browser).

Documented limits [S2]:
- Inline evaluation covers up to **4 MB of text** and **3 MB files**.
- ChatGPT, Runway and Meta AI may "intermittently send content in encoded form or through dynamically generated endpoints", which can affect enforcement.
- Policies on unmanaged apps can catch **both consumer and enterprise instances** when they share a URL, for example ChatGPT consumer and ChatGPT Enterprise.
- Policies do not apply to B2B guest users. Policies take up to 24 hours to distribute, and events take up to 30 minutes to appear.
- WebSocket support varies by partner. Supported activities and actions may differ by partner.
- Partners may access and store some policy configuration, including user identifiers.

## Integration with Palo Alto Networks Prisma Access

| Date | Event | Source |
|---|---|---|
| 24 Mar 2025 | Microsoft announces SASE integrations: Netskope One SSE and iboss in public preview from early May 2025; Palo Alto Networks Prisma Access support "later this year" | [S3] |
| 21 Mar 2026 (message published) | MC1257999: Purview DLP extends to network traffic through Prisma Access, using Purview classifiers, sensitive information types and labels. Off by default; enabled in the Purview DLP Security Store | [S4] |
| Mid-Apr to mid-May 2026 | Public preview rollout | [S4] |
| Updated 2 Nov 2026 | **GA rollout moved to June 2027** (previously late Oct to late Nov 2026) | [S4] |

Netskope claims its Purview integration is already generally available [S9]. For a Microsoft-standardized customer, Palo Alto Networks can position Prisma Access as the inline enforcement point that **reuses Purview classification**. As of November 2026, though, that path is in preview, not GA [S4].

## Purview vs Palo Alto Networks: where each fits (sourced points only)

| Consideration | Microsoft Purview | Palo Alto Networks | Sources |
|---|---|---|---|
| Classification reuse | Native to the M365 labels and classifiers already deployed | Can consume Purview via the Prisma Access integration (preview) | [S2][S4] |
| Browser coverage for inline prompt DLP | Edge for Business natively; Chrome and Firefox via the extension with endpoint DLP | Prisma Access and secure browser (see `products/`) | [S1] |
| Unmanaged and personal devices | Endpoint DLP needs onboarded devices | Network or SASE inline does not need endpoint onboarding | [S1][S2] |
| Licensing | E5 or E7 plus pay-as-you-go per request for third-party SASE | Separate PANW subscriptions (see `products/`) | [S2] |
| Non-HTTP and WebSocket traffic | Partner-dependent | n/a here | [S2] |

## Open questions / not verified

- No Microsoft security or Purview revenue figure later than the January 2023 $20B disclosure was verified [S7]. A figure of "nearly 1.5 million security customers" (FY2025) appeared only in secondary analyst coverage and is excluded.
- The full list of SASE partners in the Purview Security Store, and whether Zscaler, Cisco or Fortinet are among them, was not verified.
- Pay-as-you-go prices per request were not retrieved.
- Microsoft's analyst placements for DLP and data security (Forrester or Gartner) were not verified for 2025-2026.
- The GA date of Edge for Business inline protection for third-party AI apps was not confirmed. The March 2025 post said "coming weeks" for preview [S3].
