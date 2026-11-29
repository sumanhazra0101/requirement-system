---
doc_id: products-prisma-access-browser
title: "Prisma Browser (formerly Prisma Access Browser): Talon origins, data controls and GenAI controls"
collection: products
summary: "Prisma Browser is Palo Alto Networks' secure enterprise browser, built on the Talon Cyber Security acquisition that closed on December 28, 2023, and sold as part of Prisma SASE. It offers last-mile data controls such as clipboard, upload/download, print, screenshot, typing guard and GenAI prompt blocking on managed and unmanaged devices. This document records those controls, the GenAI-specific behavior, platform limits and licensing."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Palo Alto Networks Announces Intent to Acquire Enterprise Browser Start-up Talon Cyber Security", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2023/palo-alto-networks--announces-intent-to-acquire-enterprise-browser-start-up-talon-cyber-security", date: "2023-11-06"}
  - {id: S2, title: "Palo Alto Networks Closes Talon Cyber Security Acquisition and Will Offer Complimentary Enterprise Browser to Qualified SASE AI Customers", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2023/palo-alto-networks--closes-talon-cyber-security-acquisition-and-will-offer-complimentary-enterprise-browser-to-qualified-sase-ai-customers", date: "2023-12-28"}
  - {id: S3, title: "Palo Alto Networks Completes Acquisition of Talon", publisher: "SecurityWeek", url: "https://www.securityweek.com/palo-alto-networks-completes-acquisition-of-talon/", date: "2023-12-28"}
  - {id: S4, title: "Form 10-Q for the quarter ended April 30, 2024", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756724000017/panw-20240430.htm", date: "2024-05"}
  - {id: S5, title: "Prisma Browser product page", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/prisma-access-browser", date: "2026-11-29 (retrieved)"}
  - {id: S6, title: "Prisma Browser documentation", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-browser", date: "2026-11-29 (retrieved)"}
  - {id: S7, title: "Configure Data Leak Prevention (Prisma Browser data controls)", publisher: "Palo Alto Networks TechDocs", url: "https://origin-docs.paloaltonetworks.com/prisma-access-browser/administration/manage-prisma-access-browser-policy-profiles/configure-prisma-access-browser-data-controls/configure-data-leak-prevention", date: "2026-11-29 (retrieved)"}
  - {id: S8, title: "GenAI Prompt (Prisma Browser data control)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-browser/administration/manage-prisma-browser-policy-profiles/configure-prisma-browser-data-controls/configure-data-leak-prevention/genai-prompt", date: "2026-11-29 (retrieved)"}
  - {id: S9, title: "Prisma Browser Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-browser/getting-started/prisma-browser-prerequisites", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S10, title: "Palo Alto Networks Bolsters SASE Capabilities for Modern Workplace (Prisma Access Browser 2.0)", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-bolsters-sase-capabilities-for-modern-workplace", date: "2025-04-28"}
  - {id: S11, title: "Palo Alto Networks Unveils the Industry's Most Secure Browser Built for Agentic AI", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-unveils-the-industrys-most-secure-browser-built-for-agentic-ai", date: "2026-03-23"}
  - {id: S12, title: "Your Prisma Access License", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/activation-and-onboarding/your-prisma-access-license", date: "2026-11-29 (retrieved)"}
  - {id: S13, title: "Form 10-K for the fiscal year ended July 31, 2026", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S14, title: "AI Access Security Setup Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/activation-and-onboarding/ai-access-security-setup-prerequisites", date: "2026-11-29 (retrieved)"}
  - {id: S15, title: "Configure Prisma Access Browser Data Controls", publisher: "Palo Alto Networks TechDocs", url: "https://origin-docs.paloaltonetworks.com/prisma-access-browser/administration/manage-prisma-access-browser-policy-profiles/configure-prisma-access-browser-data-controls", date: "2026-11-29 (retrieved)"}
---

# Prisma Browser (formerly Prisma Access Browser)

## Naming

The product launched as **Prisma Access Browser** and is now marketed and documented as **Prisma Browser** [S5][S6].

- **April 2025.** Palo Alto Networks still used "Prisma Access Browser 2.0" when it announced version 2.0 [S10].
- **March 2026.** The company's release referred to "Prisma Browser" [S11].
- **Current materials.** The FY2026 10-K lists Prisma Browser under SASE [S13]. Some doc URLs and licensing text still use the old name [S7][S15].
- **Rename date.** No source found states exactly when or why the name changed. It falls between April 2025 and March 2026.

## Origin: the Talon Cyber Security acquisition

| Item | Detail | Source |
|---|---|---|
| Announced | November 6, 2023: definitive agreement to acquire Talon, an enterprise-browser start-up | [S1] |
| Closed | December 28, 2023 | [S2][S3] |
| Reported price | About $625 million (press reports; the company did not announce a price) | [S3] |
| Accounting purchase consideration | $458.6 million total, including $439.0 million in cash | [S4] |
| Launch offer | Talon Enterprise Browser at no additional cost to "qualified SASE AI customers"; "qualified" was not defined | [S2] |

The $625 million press figure and the $458.6 million accounting figure differ. The filing does not explain the gap. It may come from how replacement equity awards and other items are treated, but this is not confirmed (see Open questions).

At closing, Palo Alto Networks said Talon's browser would add protection against phishing, web attacks and malicious extensions. It would also add controls to keep sensitive data from leaving the browser on managed or unmanaged devices [S2]. The stated aim was securing access from "any device," including non-corporate and mobile devices [S1].

## What it is and how it is deployed

- **10-K description.** Prisma Browser "extends zero-trust security to any device—managed or unmanaged—in minutes" [S13].
- **Docs description.** The documentation calls it a secured workspace on managed and unmanaged devices that gives zero-trust access to SaaS, GenAI and private apps [S6].
- **Form factors** [S5][S6]:
  - a dedicated browser;
  - an extension for consumer browsers;
  - a mobile app.
- **Unmanaged devices.** The product page says the extension is *not* recommended for unmanaged devices [S5]. It also says the browser can be rolled out through an email link without admin privileges, isolating enterprise apps from untrusted endpoints [S5].
- **Management.** Policy is set in Strata Cloud Manager, under Configuration > Prisma Access Browser > Policy > Controls [S15].

## Platform support (documented)

According to the prerequisites page, as excerpted by search [S9]:

- **Windows 10 and 11.** 64-bit, including ARM64 in one version of the page.
- **macOS.** Monterey 12.0 or later, on Intel or Apple silicon.
- **Linux.** Ubuntu 22.04.5 LTS or later, Fedora 41 or later, and IGEL OS 12 or later. Linux needs sudo to install and x64 architecture.
- **Mobile.** Android 12 or later and iOS 18 or later.
- **Conflict.** Another version of the page says ARM is not supported on Windows. Verify against the live page.

## Last-mile data leak prevention controls

The Data Leak Prevention profile contains 13 controls [S7]:

1. File Download
2. File Upload
3. Clipboard (copy/paste in and out of the browser)
4. Webpage Data Masking
5. Typing Guard
6. Developer Tools on web pages
7. Webpage Watermarking
8. Print
9. Screenshot
10. GenAI Prompt
11. Read-only Webpages
12. Camera
13. Microphone

**How controls are applied.** Controls are attached to a browser security rule in its "When Contains" content settings, or as external profiles [S15].

**Product-page claims** [S5]:

- It can block OS-level risks such as screenshots, printing and unauthorized file saving.
- Step-up authentication and just-in-time approval can gate high-risk actions such as exports.
- It can discover, monitor and block risky or over-permissioned extensions.
- It cites more than 1,000 AI-driven classifiers and 22+ compliance profiles, including HIPAA and GDPR.

These are marketing statements, not documentation.

The April 2025 release (Browser 2.0) described the same last-mile scope: clipboard, print, screenshots and typing. It added "LLM-powered, context-based classification" and real-time GenAI visibility, access control and user coaching [S10].

## GenAI-specific controls

### GenAI Prompt control

The GenAI Prompt control has two modes [S8]:

- **Allow.** Prompts are submitted. Prompt collection for allowed prompts is configured in the rule's Tracking section.
- **Block.** The browser "prevents the prompt from being submitted entirely." To block only prompts that contain sensitive data, attach DLP data profiles in the rule's When Contains section.

There are two kinds of data profile [S8]:

- **Local profiles** match patterns on the device "without sending prompt content to external services."
- **Cloud-assisted profiles** send prompt text to Palo Alto Networks cloud scanning. This enables advanced ML, LLM-based classifiers, Exact Data Matching and Indexed Data Matching.

Data residency is a design decision here. Local profiles keep prompt text on the device, while cloud-assisted profiles send it to Palo Alto Networks' cloud.

### Typing Guard vs GenAI Prompt

| | Typing Guard (Block) | GenAI Prompt (Block) |
|---|---|---|
| Effect | Masks the sensitive data; the rest of the prompt still reaches the AI provider | Stops the whole submission |
| Enforcement layer | DOM-level only; "may not reliably intercept input in every AI application" | Multiple browser-side layers |
| Best for | Letting users continue with redacted content | Cases that require complete prevention |

[S8]

### Tenant restrictions

Tenant restrictions, such as allowing only an approved corporate tenant of an AI app, are set in the Application Tenants step of the Access and Data Control rule, not in the GenAI Prompt step [S8].

### Documented limits of GenAI Prompt

- **Desktop browser.** Full support [S8].
- **Extension.** Allow/block works, but "Content-aware prompt scanning is not supported" [S8].
- **Mobile.** Not supported [S8].
- **Safari.** Prompt collection does not work [S8].
- **Edge.** Prompt-history collection does not work with the extension on Edge for Microsoft Copilot [S8].

### March 2026 agentic-AI update

The March 23, 2026 release added the following [S11]:

- discovery of user AI activity and blocking of sensitive data sent to unmanaged or public AI tools;
- prompt-injection defense, including instructions hidden on web pages that target AI agents;
- agentic browsing with an LLM of the customer's choice;
- separating human actions from automated AI actions, for accountability under AI regulations.

The release gave no availability date or pricing [S11].

## Relationship to Prisma Access, Enterprise DLP and AI Access Security

- **Inside Prisma Access.** The Prisma Access **Enterprise** edition includes "Prisma Browser Core". Prisma Browser Core and Pro are also sold as add-ons [S12].
- **Licenses for data controls.** The data controls need Prisma Access with a Prisma Browser bundle license, or a Prisma Browser standalone license [S15].
- **AI Access Security.** Prisma Browser standalone customers get AI Access Security included and need no extra setup, per the AI Access Security prerequisites [S14].
- **Shared engines.** The browser draws on the same AI-powered security engines as Prisma Access, inspecting traffic including encrypted traffic [S6].
- **Enterprise DLP.** Enterprise DLP is linked in the docs as a related cloud-delivered service [S6][S7].

## Customers named by the vendor

The product page names Campbell's, ADT, Lemonade, NetApp, Telus Digital, Wipro and the NHL [S5]. The March 2026 release quotes Lemonade's CISO, who called the browser "the single control point" [S11]. These are vendor-selected references, not independent case studies.

## Open questions / not verified

- Exact date and rationale of the rename from Prisma Access Browser to Prisma Browser.
- Why the ~$625M reported price differs from the $458.6M accounting purchase consideration. The FY2024 10-K figure was not separately checked; the 10-Q figures may have been revised.
- Which customers counted as "qualified SASE AI customers" for the free-browser offer, and whether the offer still stands.
- A claim of "7.5 million browsers sold" (attributed to the Q1 FY2026 call) was seen only in search summaries and dropped.
- Product-page threat statistics conflict ("30.9 billion attacks daily" vs "8.95 million new and unique threats daily") and were not used.
- Platform-support details came from search excerpts of the prerequisites page, and versions of that page disagree on ARM support.
- Price points for Prisma Browser Core vs Pro and the feature split between them were not found in public docs.
