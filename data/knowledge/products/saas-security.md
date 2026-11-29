---
doc_id: products-saas-security
title: "Palo Alto Networks SaaS Security: inline CASB, API CASB (Data Security), SSPM and licensing"
collection: products
summary: "SaaS Security is Palo Alto Networks' CASB family. It has three parts: SaaS Security Inline (now 'Discovered Apps') for shadow IT, Data Security (formerly SaaS Security API) for API scanning of sanctioned apps, and SSPM for misconfigurations. All three are managed in Strata Cloud Manager and use Enterprise DLP for content inspection. This file covers components, app coverage, licensing and limits as of 2026."
as_of: 2026-08-12
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "What's SaaS Security?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/saas-security/saas-security-admin/saas-security/whats-saas-security", date: "2026-08-12"}
  - {id: S2, title: "What's SaaS Security Inline?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/saas-security/getting-started/whats-saas-security/whats-saas-security-inline", date: "undated"}
  - {id: S3, title: "Supported SaaS Apps on SSPM", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/saas-security/getting-started/get-started-with-sspm/supported-saas-applications-on-sspm", date: "undated"}
  - {id: S4, title: "Supported SaaS Applications on Data Security", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/aperture/aperture-admin/secure-cloud-apps/supported-saas-applications", date: "2026-08-12"}
  - {id: S5, title: "SaaS Security (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/saas-security", date: "accessed 2026-11-29"}
  - {id: S6, title: "About Enterprise DLP", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/overview", date: "2026-11-20"}
  - {id: S7, title: "What's Supported with Enterprise DLP?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention", date: "2026-11-20"}
  - {id: S8, title: "Enable Optical Character Recognition", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/activation-and-onboarding/enable-ocr", date: "2026-11-17"}
---

# SaaS Security (CASB)

## Overview

SaaS Security is Palo Alto Networks' cloud access security broker (CASB) offering. It is built from several components that share Strata Cloud Manager (SCM) as the console and Enterprise DLP as the content-inspection engine [S1][S6]. The standalone SaaS Security console was **retired on 30 November 2024**, and its functions moved into Strata Cloud Manager [S1].

| Component | Current name in SCM | What it does | How it connects |
|---|---|---|---|
| SaaS Security Inline | **Discovered Apps** | Discovers and controls unsanctioned SaaS apps (shadow IT) and scores their risk | Inline, through NGFW or Prisma Access [S1] |
| SaaS Security API | **Data Security** | Scans assets in sanctioned SaaS apps, inspects content, monitors user activity and settings, and remediates | Direct API connection to each app [S1] |
| SaaS Security Posture Management (SSPM) | SSPM | Finds and fixes misconfigurations in sanctioned apps | API or data extraction [S3] |
| Behavior Threats | Behavior Threats | ML-based anomaly detection on user activity | Builds on Data Security data. Needs Cloud Identity Engine [S1] |

The product page also positions **AI Access Security** as an extension of SaaS Security for sanctioned and shadow AI apps [S5] (see `products-ai-access-security`).

## SaaS Security Inline (Discovered Apps)

- It identifies **over 74,800 SaaS apps** using machine-learning algorithms, according to the docs [S1][S2].
- Discovery works on logs from the inline enforcement points, which are stored in Strata Logging Service [S2].
- Each app gets a **risk score from 1 (low) to 5 (high)**. The product generates policy rule recommendations, which firewall administrators can apply [S1].
- Enforcement happens on the NGFW or in Prisma Access, managed by Panorama or SCM [S1].
- When it is combined with Enterprise DLP, inline inspection of uploads and downloads to SaaS apps is available. SaaS Security Inline is a listed Enterprise DLP and OCR enforcement point [S7][S8].

## Data Security (formerly SaaS Security API)

- It connects to sanctioned SaaS apps through their APIs. On first connection it scans historical assets ("backward"), then scans new and modified assets continuously ("forward"), applying policy and automated remediation [S1].
- Coverage and remediation **vary by connector** [S4]. Selected entries from the support table (Aug 2026):

| App | Scanning | Remediation | Activity monitoring [S4] |
|---|---|---|---|
| Microsoft 365 (OneDrive, SharePoint) | Backward and forward | Quarantine, change sharing, notify | Yes |
| Microsoft Teams | Forward only | Attachment quarantine via Office 365 | Yes |
| Microsoft Exchange | Forward only | None listed | Yes |
| Google Drive | Backward and forward | Quarantine, change sharing | Yes |
| Slack Enterprise | Backward and forward | Quarantine, delete | No |
| Slack Pro/Business | Forward only, public channels only | None listed | No |
| Box | Backward and forward | Quarantine, change sharing | Yes |
| Salesforce | Backward and forward | None automatic | Yes |
| GitHub | Backward (up to 1 year) and forward | None listed | No |
| **ChatGPT Enterprise** | Backward (**29 days only**) and forward | Manual: delete conversation, unshare custom GPT | No |

Other connectors listed include Amazon S3, Bitbucket, Confluence, Dropbox, Google Cloud Storage, Jira, ServiceNow, ShareFile, Workday, Zendesk and Zoom [S4]. **ChatGPT Enterprise was the only GenAI app in the table**. Microsoft Copilot and Gemini were not listed [S4].

## SSPM

- SSPM supports **over 90 apps** [S3].
- After a connection is made, it scans an app instance's settings either through the app's API or with data-extraction techniques. A few apps are onboarded through a manual workflow that uses no credentials and no live connection [S3].
- The product page says SSPM now extends to GenAI apps, plugins, identities and AI agents within SaaS environments [S5]. The docs pages fetched did not set out the detail.

## Content inspection and threat features

- Data Security and SaaS Security Inline use **Enterprise DLP** for detection: data patterns, EDM, custom document types and OCR [S6][S7][S8]. See `products-enterprise-dlp`.
- The product page also lists inline ML-based malware prevention, UEBA, and DLP across email, GenAI and collaboration apps [S5].

## Licensing

The docs list these licence options [S1]:
- a Data Security licence **plus** an NGFW or Prisma Access licence;
- a SaaS Security Inline licence;
- an SSPM licence;
- **CASB-X** (Next-Generation CASB for Prisma Access and NGFW) or **CASB-PA** (Prisma Access CASB), which bundle SaaS Security components. Search-result snippets of the docs describe CASB-X as containing SaaS Security Inline, SaaS Security API, SSPM and Enterprise DLP. CASB-X and Prisma Access CASB also appear in Enterprise DLP's list of licences that include it [S7].

The product page uses the term "Next-Generation CASB" (NG-CASB) in resource titles [S5].

## Vendor performance and outcome claims (unverified)

The product page claims a 10 ms security processing SLA, a 35 ms SaaS performance SLA and a 95% reduction in false positives from AI-augmented DLP, and it cites a Forrester Total Economic Impact study of Prisma Access with SaaS Security [S5]. No methodology is published on the page. Treat these as marketing claims.

## Documented limits

- Behavior Threats uses up to 90 days of user history, and its incident list covers up to 90 days [S1].
- API coverage is uneven: several connectors scan forward only, or have no automated remediation (see table) [S4].
- The ChatGPT Enterprise connector looks back only 29 days [S4].
- Inline control depends on traffic passing through an NGFW or Prisma Access, and therefore on TLS decryption for content inspection (see `products-enterprise-dlp`) [S1].

## Open questions / not verified

- The exact number of Data Security API connectors. The table lists about 28 entries, a count made by this researcher, not a vendor figure.
- Whether the 74,800-app catalog figure is current. The page date was not visible for the Inline page.
- What CASB-X and CASB-PA each contain in the current version of the docs. This came from search snippets, not a fetched page.
- Coverage of Microsoft 365 Copilot or Gemini for Workspace through API connectors.
