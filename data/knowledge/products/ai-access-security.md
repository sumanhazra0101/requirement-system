---
doc_id: products-ai-access-security
title: "Palo Alto Networks AI Access Security: GenAI app discovery, risk scoring, controls and DLP on prompts"
collection: products
summary: "AI Access Security is Palo Alto Networks' product for discovering and controlling employee use of third-party GenAI apps and for blocking sensitive data in prompts and uploads. It uses Enterprise DLP as its detection engine and is enforced through NGFW, Prisma Access and Prisma Browser. This file covers its capabilities, licensing prerequisites, history and documented limits as of November 2026."
as_of: 2026-11-25
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Introducing AI Access Security", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/getting-started/introducing-ai-access-security", date: "2026-08-24"}
  - {id: S2, title: "Identify and Control GenAI Apps", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/ai-access-security/getting-started/introducing-ai-access-security/introducing-ai-access-security-identify-and-control-genai-apps.html", date: "2026-08-24"}
  - {id: S3, title: "View the Risk Scores Assigned to GenAI Apps", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/ai-access-security/administration/assign-a-risk-score-to-genai-apps.html", date: "2026-11-25"}
  - {id: S4, title: "AI Access Security Setup Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/activation-and-onboarding/ai-access-security-setup-prerequisites", date: "2026-11-11"}
  - {id: S5, title: "AI Access Security (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/ai-access-security", date: "accessed 2026-11-29"}
  - {id: S6, title: "Enabling the Safe Use of GenAI Applications", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/2024/08/enabling-the-safe-use-of-genai-applications.md", date: "2024-08-15"}
  - {id: S7, title: "New Features in September 2025 (AI Access Security)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/release-notes/new-feaures-in-ai-access-security/new-features-in-september-2025", date: "2025-09"}
  - {id: S8, title: "Supported GenAI Apps (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-ai-applications", date: "2026-11-20"}
  - {id: S9, title: "Palo Alto Networks Unveils the Industry's Most Secure Browser Built for Agentic AI", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-unveils-the-industrys-most-secure-browser-built-for-agentic-ai", date: "2026-03-23"}
  - {id: S10, title: "Supported SaaS Applications on Data Security", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/aperture/aperture-admin/secure-cloud-apps/supported-saas-applications", date: "2026-08-12"}
  - {id: S11, title: "SaaS Security (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/saas-security", date: "accessed 2026-11-29"}
  - {id: S12, title: "Create a Security Policy for ChatGPT on Panorama", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/administration/configure-enterprise-dlp/enterprise-dlp-and-ai-apps/create-a-security-policy-rule-for-chatgpt/create-a-security-policy-for-chatgpt-on-panorama.html", date: "2026-11-10"}
---

# AI Access Security

## What it is

AI Access Security lets organisations allow employee use of GenAI apps while reducing the risk of sensitive data leaving through prompts and file uploads [S1]. Palo Alto Networks announced its general availability in a blog post dated **15 August 2024**, as part of its "Secure AI by Design" portfolio [S6]. The product page sits under the SASE section of paloaltonetworks.com [S5]. The SaaS Security page calls it "an extension of SaaS Security" [S11].

It addresses three problems [S1][S5]:
1. **Visibility.** Which GenAI apps are being used, by whom, and how much data is going to them (shadow AI).
2. **Access control.** Which apps, accounts and functions are allowed, for which users.
3. **Data protection.** Blocking sensitive data in prompts, non-file inputs and uploads, using Enterprise DLP.

### Naming and positioning (dates)
- Aug 2024: launched as "AI Access Security" [S6].
- Sep 2025: an AI Access Security dashboard was added for customers with a standalone **Prisma Browser** licence. Prisma Browser is described as "embedded with AI Access Security" [S7].
- Mar 2026: a Prisma SASE and Prisma Browser announcement described AI interaction security and blocking of sensitive data sent to unmanaged or public AI tools [S9]. It did not name AI Access Security.
- As of Nov 2026 the product is still documented under its own name, "AI Access Security". The product site lists it separately from Prisma AIRS. Prisma AIRS covers runtime security for an organisation's own AI apps, models and agents, not employee use of third-party apps [S1][S5]. No rename was found in the sources.

## GenAI app discovery and catalog

- AI Access Security keeps a dictionary of GenAI apps, each described by AI-specific attributes [S1].
- The catalog size quoted varies by source (see "Conflicting figures"). The docs say "over 500 GenAI apps" and "60+ attributes" [S1]. The current product page says "4000+ GenAI applications" and "80+ GenAI-specific attributes" [S5].
- The dashboard shows adoption trends. It can be filtered by user, data transfer, app and use case across all enforcement channels, with role-based access for policy-setting and risk-mitigation roles [S1].
- Discovery also covers agents and marketplace plugins in the wider AI ecosystem, according to the product page [S5]. The 2024 launch blog mentioned identifying interconnected GenAI apps in SaaS marketplaces [S6].

## Risk scoring

- Each GenAI app gets a **risk score from 1 (low) to 5 (high)**. Scores of 4–5 count as high, 3 as medium, and 1–2 as low [S3].
- The score combines a **GenAI risk** component (for example the data type of user input and of generated output, and whether user-submitted data is used to train the app's models) with a **general SaaS risk** component (compliance certifications, identity and access management, and security and privacy such as encryption at rest and in transit). **The GenAI component carries extra weight** [S3]. The exact weights are not published [S3].
- Scores are shown in Strata Cloud Manager under Activity Insights > Applications, filtered to GenAI Application = TRUE [S3]. The docs do not say whether administrators can override a score. They describe tagging an app Unsanctioned or blocking it by policy [S3].
- In Sep 2025, "AI Access Security Recommendations" was added: guidance on which GenAI apps are appropriate to use [S7].

## Access controls

Access is configured with **Internet Access policy rules** in Strata Cloud Manager [S2]. Administrators can [S1][S2]:
- allow or block by user group, with apps tagged **sanctioned, tolerated or unsanctioned**;
- target apps by description, risk or use case;
- **allow or block specific functions within an app, or across a category of apps**. The intro pages do not name the individual functions, such as upload or login;
- allow a group to use an app's **enterprise account while blocking its public or personal version**;
- control **browser extensions, plugins and custom GPTs**;
- control custom GenAI apps that have outbound internet access.

The product page adds user coaching notifications and policy recommendations from Strata Copilot [S5].

## Data protection on prompts and uploads

- **Enterprise DLP is the detection engine.** It blocks sensitive data in text prompts, non-file inputs and file uploads, using predefined data patterns and profiles for PII, source code, intellectual property and customer data [S1].
- The docs cite "over 300 classifiers" for context-aware, LLM-powered classification [S1]. The product page cites "300+ ML data classifiers" [S5].
- Enterprise DLP applies only to traffic that matches a Web Security policy rule [S1].
- Inspection support differs by app. The Enterprise DLP "Supported GenAI Apps" table lists, for each App-ID, whether file inspection, non-file inspection or both are supported, plus size limits and minimum PAN-OS or content versions [S8]. Examples as of 20 Nov 2026:

| App (App-ID) | Inspection | Notes [S8] |
|---|---|---|
| OpenAI ChatGPT Web (`openai-chatgpt`) | File and non-file | Upload, 100 MB; file inspection needs PAN-OS 11.2.4+ with brotli decompression enabled |
| Google Gemini (`google-gemini`) | File and non-file | Upload, 100 MB |
| Bing AI / Microsoft Copilot | File and non-file | Non-file needs PAN-OS 12.1.7+ with WebSocket inspection; per-type size limits on personal accounts |
| Claude AI Web (`claude`) | File and non-file | Upload, 30 MB; .7z not supported |
| Perplexity | File and non-file | Non-file needs PAN-OS 12.1.7+ with WebSocket |
| DeepSeek (`deepseek-chat`) | File only | No non-file support listed |
| Mistral, GitHub Copilot variants | Non-file only | No file inspection |

- On NGFW or Prisma Access, inspecting ChatGPT requires a decryption rule, non-file inspection to be enabled, and a data filtering profile on a Security rule. "Strip ALPN" must not be enabled [S12].

### API visibility into ChatGPT Enterprise
In addition to inline control, **Data Security** (the API CASB, formerly SaaS Security API) has a ChatGPT Enterprise connector. It scans forward and **only 29 days back**, and its remediation is manual (delete a conversation, unshare a custom GPT) [S10]. The 2024 launch blog first described a ChatGPT Enterprise integration that extends visibility into ChatGPT workspaces [S6]. Microsoft Copilot and Gemini were **not** in the Data Security connector table as of Aug 2026 [S10].

## Enforcement points and management

- NGFW (managed by Panorama or Strata Cloud Manager), Prisma Access (managed by Panorama or Strata Cloud Manager), and Prisma Browser [S1].
- Administration happens in Strata Cloud Manager, described as a single console across channels [S1].
- The product page says no additional endpoint agents or infrastructure changes are needed beyond existing SSE or NGFW deployments [S5].

## Licensing and prerequisites (as of 11 Nov 2026)

| Requirement | Detail [S4] |
|---|---|
| Logging | Strata Logging Service licence (required) |
| Entitlement (one of) | AI Access Security, CASB-PA, CASB-X, or Prisma Core / Prisma Pro |
| PAN-OS (AI Access Security licence only) | 11.2.2-h1 |
| PAN-OS / Prisma Access (CASB-PA or CASB-X) | 10.2.3 + Prisma Access 5.0; 11.1.0 + PA 5.1 Preferred; 11.2.2-h1 + PA 5.1 Innovation |
| Enterprise DLP plugin (Panorama) | 5.0.4 or later |
| Management | Strata Cloud Manager Essentials or Pro; with Panorama, also Cloud Services plugin 5.1 |
| Prisma Browser standalone | AI Access Security included; no separate set-up |

Enterprise DLP comes included when an AI Access Security, CASB-PA or CASB-X licence is activated [S4].

## Documented limits

- **GenAI responses are not scanned or logged for data.** The docs state that "AI Access Security does not scan or log responses from GenAI apps" [S1]. The product page separately says inline inspection screens responses for **malicious URLs and malware** [S5], and the 2024 blog said the same [S6]. A reasonable reading (an inference) is that threat scanning covers responses while DLP and logging cover only outbound data.
- DLP coverage depends on Web Security rules being in place [S1], and per-app inspection support varies (see the table above) [S8].
- Some apps need recent PAN-OS releases (12.1.7+) and WebSocket inspection for prompt (non-file) inspection [S8].
- The API connector for ChatGPT Enterprise looks back only 29 days and cannot remediate automatically [S10].

## Conflicting figures

| Metric | Value | Source and date |
|---|---|---|
| GenAI apps in catalog | "over 500" | Docs, updated Aug 2026 [S1] |
| | 600+ | Launch blog, Aug 2024 [S6] |
| | 4,000+ | Product page, accessed Nov 2026 [S5] |
| GenAI attributes | 60+ | Docs [S1]; blog [S6] |
| | 80+ | Product page [S5] |
| Classifiers | "over 300 classifiers" | Docs [S1] |
| | "300+ predefined and custom data classification categories" | Blog, 2024 [S6] |

The likeliest explanation is that the catalog grew over time and the docs lag the marketing page. This is not confirmed.

## Open questions / not verified

- The exact list of controllable "functions" per app (for example upload versus prompt versus login) was not found on the pages fetched.
- An April 2025 community FAQ, reported in search results, said VM-Series firewalls were not supported. The FAQ page returned HTTP 403 and current support was not confirmed.
- No inline integration with Microsoft 365 Copilot (as distinct from Bing/Microsoft Copilot web) was verified.
- No published pricing.
