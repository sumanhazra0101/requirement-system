---
doc_id: products-genai-dlp-solution-map
title: "GenAI DLP capability map: Palo Alto Networks components against the typical sub-requirements of stopping sensitive data leaking to public GenAI tools"
collection: products
summary: "This synthesis maps each sub-requirement of a typical GenAI data-loss-prevention request (shadow-AI discovery, allow and block, prompt inspection, upload inspection, managed and unmanaged devices, browser control, reporting and audit) to the Palo Alto Networks components the vendor's documentation says address it. It also lists the prerequisites and documented gaps. Every mapping cites a source, and inferences are labelled."
as_of: 2026-11-25
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Introducing AI Access Security", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/getting-started/introducing-ai-access-security", date: "2026-08-24"}
  - {id: S2, title: "Identify and Control GenAI Apps", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/ai-access-security/getting-started/introducing-ai-access-security/introducing-ai-access-security-identify-and-control-genai-apps.html", date: "2026-08-24"}
  - {id: S3, title: "View the Risk Scores Assigned to GenAI Apps", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/ai-access-security/administration/assign-a-risk-score-to-genai-apps.html", date: "2026-11-25"}
  - {id: S4, title: "AI Access Security Setup Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/activation-and-onboarding/ai-access-security-setup-prerequisites", date: "2026-11-11"}
  - {id: S5, title: "Supported GenAI Apps (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-ai-applications", date: "2026-11-20"}
  - {id: S6, title: "Edit the Enterprise DLP Data Filtering Settings on Strata Cloud Manager", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/edit-the-enterprise-dlp-data-filtering-settings/edit-the-enterprise-dlp-data-filtering-settings-on-cloud-management", date: "2026-11-20"}
  - {id: S7, title: "Reasons for Inspection Failure", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/monitor-enterprise-dlp/enterprise-dlp-incident-management/reasons-for-inspection-failure", date: "2026-11-10"}
  - {id: S8, title: "Create a Security Policy for ChatGPT on Panorama", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/administration/configure-enterprise-dlp/enterprise-dlp-and-ai-apps/create-a-security-policy-rule-for-chatgpt/create-a-security-policy-for-chatgpt-on-panorama.html", date: "2026-11-10"}
  - {id: S9, title: "Prisma Browser: Enterprise Data Loss Prevention integration", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-browser/integrations/first-party-integrations/enterprise-data-loss-prevention_0", date: "2026-11-19"}
  - {id: S10, title: "Prisma Browser GenAI usage use case", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/prisma-browser-genai-usage", date: "accessed 2026-11-29"}
  - {id: S11, title: "How Does Endpoint DLP Work?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/endpoint-dlp/how-does-endpoint-dlp-work", date: "2026-11-10"}
  - {id: S12, title: "Supported SaaS Applications on Data Security", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/aperture/aperture-admin/secure-cloud-apps/supported-saas-applications", date: "2026-08-12"}
  - {id: S13, title: "About Enterprise DLP", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/overview", date: "2026-11-20"}
  - {id: S14, title: "Enterprise DLP Limitations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/release-notes/limitations.html", date: "2026-11-13"}
  - {id: S15, title: "Palo Alto Networks Unveils the Industry's Most Secure Browser Built for Agentic AI", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-unveils-the-industrys-most-secure-browser-built-for-agentic-ai", date: "2026-03-23"}
  - {id: S16, title: "AI Access Security (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/ai-access-security", date: "accessed 2026-11-29"}
  - {id: S17, title: "Supported File Types", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-file-types", date: "2026-11-20"}
  - {id: S18, title: "How Does Email DLP Work?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/email-dlp/how-does-email-dlp-work", date: "2026-11-10"}
---

# GenAI DLP capability map

## Purpose and scope

A common enterprise request is to **stop sensitive data leaking into public GenAI tools such as ChatGPT**. This file breaks that request into the sub-requirements it usually contains. For each one it records which Palo Alto Networks components the vendor's own documentation says address it, the prerequisites, and the limits the documentation states. It is a grounding aid for requirement analysis, not a vendor proposal.

Conventions: **[S#]** marks a documented fact. **Inference** marks the author's reasoning, which a solution engineer should confirm.

## Component glossary (as of Nov 2026)

| Component | Role in GenAI DLP |
|---|---|
| **AI Access Security** | Discovery, risk scoring and access control for third-party GenAI apps. Uses Enterprise DLP for prompt and upload inspection [S1] |
| **Enterprise DLP** | Cloud detection engine (patterns, ML, EDM, IDM, OCR) behind every enforcement point [S13] |
| **Prisma Access** (SASE) / **NGFW** | Inline enforcement points that decrypt traffic and apply policy [S1][S8] |
| **Prisma Browser** | Enterprise browser with in-browser controls (clipboard, upload, typing, masking), including on unmanaged devices [S9][S10] |
| **Data Security** (API CASB) | API scanning of sanctioned SaaS, including a ChatGPT Enterprise connector [S12] |
| **Endpoint DLP** | Prisma Agent controls for USB, printers and network shares [S11] |
| **Strata Cloud Manager (SCM)** + **Strata Logging Service** | Management, dashboards and logs [S1][S4] |

## Requirement-to-capability map

| # | Sub-requirement | Component(s) | What the documentation says | Documented limits |
|---|---|---|---|---|
| R1 | **Discover shadow AI** (which GenAI apps are used, by whom, how much data) | AI Access Security on NGFW, Prisma Access or Prisma Browser | GenAI app dictionary, with a dashboard filterable by user, app, data transfer and use case across channels [S1] | Visibility covers traffic that passes through an enforcement point. Catalog size differs by source (500+ docs vs 4,000+ product page) [S1][S16] |
| R2 | **Assess app risk** | AI Access Security | 1–5 risk score combining GenAI attributes (input and output data types, training on user data) with SaaS attributes. The GenAI part is weighted more heavily [S3] | Weights not published. Score override not documented [S3] |
| R3 | **Allow, block or tolerate apps per user group** | AI Access Security (Internet Access policy rules in SCM) | Sanctioned, tolerated or unsanctioned tagging. Control by group, risk or use case [S2] | — |
| R4 | **Allow the corporate tenant, block personal accounts** | AI Access Security | Enterprise account permitted while the public version is blocked [S2] | Per-app support not listed on the pages fetched |
| R5 | **Control in-app functions, plugins, extensions, custom GPTs** | AI Access Security | Function-level allow or block, and control of extensions, plugins and custom GPTs [S2] | The list of controllable functions per app was not found |
| R6 | **Inspect typed or pasted prompts** for sensitive data | Enterprise DLP non-file inspection through AI Access Security, Prisma Access or NGFW | Text prompts and non-file inputs blocked by Enterprise DLP [S1]. For ChatGPT, non-file inspection is required [S8] | Max non-file size 1–500 KB, and anything larger passes uninspected by default [S6][S7]. Some apps (Copilot, Perplexity) need PAN-OS 12.1.7+ with WebSocket inspection [S5]. Some apps support file inspection only (e.g. DeepSeek) [S5] |
| R7 | **Inspect file uploads** to GenAI apps | Enterprise DLP file inspection; OCR for images | ChatGPT, Gemini, Claude, Copilot and Perplexity support file inspection, with per-app size limits (e.g. Claude 30 MB, ChatGPT 100 MB) [S5] | ChatGPT file inspection needs PAN-OS 11.2.4+ with brotli decompression [S5]. Encrypted or password-protected files are not inspected [S7][S17]. OCR samples only 15 images per file (see `products-enterprise-dlp`) |
| R8 | **Use exact customer or patient records and IP fingerprints** as detectors | Enterprise DLP EDM, IDM, trainable classifiers | Supported in advanced data profiles [S13] | EDM and IDM need cloud-assisted inspection, not local Prisma Browser or endpoint detection [S9][S11] |
| R9 | **Managed devices, on or off network** | Prisma Access (agent-based) or NGFW (on network) | Inline enforcement with decryption [S1][S8] | Requires TLS decryption. "Strip ALPN" must stay off for ChatGPT [S8] |
| R10 | **Unmanaged / BYOD / contractor devices** | Prisma Browser | Protection extends to managed and unmanaged devices, and sessions are isolated (vendor page) [S10] | Unmanaged-device enforcement depends on users working in Prisma Browser. **Inference:** traffic from other browsers on a BYOD device is not covered |
| R11 | **Browser-level controls** (paste, typing, screenshot, masking) | Prisma Browser with on-device or cloud-assisted DLP profiles | Clipboard, typing guard, screenshot, masking and watermark controls with on-device profiles. Upload, download and print support cloud-assisted profiles [S9] | Cloud-assisted profiles add latency. Clipboard is not supported with cloud-assisted scans. File size 1–100 MB, scan time 1–240 s [S9] |
| R12 | **Agentic AI / AI browser tasks** | Prisma Browser (Mar 2026 release) | Blocks sensitive data reaching unmanaged or public AI tools during automated tasks, and detects prompt injection [S15] | Announcement only. No GA date was given in the release [S15] |
| R13 | **Sanctioned ChatGPT Enterprise tenant: retrospective review** | Data Security (API) ChatGPT Enterprise connector | Backward and forward scanning. Manual delete of a conversation or unsharing of a custom GPT [S12] | Backward scan only 29 days. No automated remediation [S12] |
| R14 | **Other exfiltration paths** (USB, print, email) | Endpoint DLP; Email DLP | USB, printer and network-share control [S11]. Outbound email inspection on Exchange Online and Gmail [S18] | Separate licences. Endpoint data-at-rest scanning is regex and OCR only [S11] |
| R15 | **User coaching** | Enterprise DLP notifications; AI Access Security | Agent-based coaching (Prisma Agent or GlobalProtect) or agentless via XSOAR [S13]. User coaching on the product page [S16] | Custom block pages are not supported for NGFW or Prisma Access [S14] |
| R16 | **Reporting, incidents and audit** | SCM dashboards, Enterprise DLP Incident Manager, Strata Logging Service | Incidents with masked snippets. Audit logs of configuration changes [S13] | Failed inspections create logs, not incidents, unless "Log Files Not Scanned" is enabled [S6][S7]. Known issue: audit log shows the user as UNKNOWN when incidents are viewed [S14] |
| R17 | **Inspect GenAI responses** (data coming back) | — | AI Access Security "does not scan or log responses from GenAI apps" [S1] | The product page says responses are screened for malicious URLs and malware, which is threat protection, not DLP [S16] |

## Prerequisites checklist

From the AI Access Security prerequisites (11 Nov 2026) [S4]:
- **Strata Logging Service** licence.
- One of the **AI Access Security**, **CASB-PA**, **CASB-X** or **Prisma Core / Prisma Pro** licences. Enterprise DLP is included with the AI Access Security, CASB-PA and CASB-X licences.
- **PAN-OS 11.2.2-h1** (AI Access Security licence), or 10.2.3 / 11.1.0 / 11.2.2-h1 paired with Prisma Access 5.0 / 5.1 (CASB licences).
- **Strata Cloud Manager Essentials or Pro**. With Panorama, also the Cloud Services plugin 5.1 and the Enterprise DLP plugin 5.0.4+.
- A Prisma Browser standalone licence includes AI Access Security [S4].

Operational prerequisites from the Enterprise DLP docs:
- A **decryption policy** for GenAI traffic, with **non-file inspection enabled** [S8].
- **Change the fail-open defaults.** Action on max latency, max file or data size, and any error all default to **Allow** [S6].

## Gaps and risks to raise with the customer

1. **Fail-open defaults** (documented [S6]). Without tuning, large prompts (>500 KB), slow scans and inspection errors are allowed through. The customer has to choose between availability and strict blocking.
2. **Per-app inspection coverage** (documented [S5]). Prompt inspection support differs by app and PAN-OS version, and some apps are file-only or non-file-only. The customer's actual app list should be checked against the Supported GenAI Apps table.
3. **Decryption dependency** (documented [S8]). Apps that pin certificates, or that are excluded from decryption, cannot be inspected inline. **Inference:** native desktop or mobile GenAI clients may fall into this category, so confirm per app.
4. **Unmanaged devices** (inference from [S10]). Coverage relies on users adopting Prisma Browser. Policy should restrict corporate-tenant access to that browser.
5. **No DLP on responses** (documented [S1]).
6. **Detection-method locality** (documented [S9][S11]). EDM, IDM and ML need cloud round-trips. Browser on-device and endpoint at-rest modes support only regex, dictionaries and OCR-class methods.
7. **API retrospective limits** (documented [S12]). The ChatGPT Enterprise connector covers only 29 days back, and remediation is manual.
8. **Reporting caveats** (documented [S7][S14]). Inspection failures are logged, not raised as incidents, unless configured otherwise. There is a known audit-log display issue.

## Typical layered design (inference)

A typical layered design consistent with the documentation:
1. Turn on AI Access Security to discover usage and baseline the risk scores (R1–R2).
2. Sanction the corporate ChatGPT Enterprise tenant, block personal accounts and high-risk apps, and tolerate low-risk apps with coaching (R3–R5, R15).
3. Apply Enterprise DLP profiles (PII, PCI, PHI, source code, plus EDM for customer records) to prompts and uploads through Prisma Access and NGFW (R6–R8). Set the threshold actions to Block for regulated data.
4. Deploy Prisma Browser for contractors and BYOD devices (R10–R11).
5. Connect Data Security to the ChatGPT Enterprise workspace for after-the-fact review (R13).
6. Report through SCM dashboards and the DLP Incident Manager, with logs in Strata Logging Service (R16).

## Open questions / not verified

- Per-app support for the enterprise-versus-personal tenant distinction (R4) and the named function controls (R5).
- Whether Prisma Browser's March 2026 agentic-AI features are generally available.
- Latency figures for inline prompt inspection. No documented typical latency was found, only maximum thresholds.
- Coverage of native ChatGPT and Copilot desktop apps through NGFW or Prisma Access decryption.
- List pricing for the licences above. None was found.
