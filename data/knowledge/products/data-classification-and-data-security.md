---
doc_id: products-data-classification
title: "How Palo Alto Networks classifies data: patterns, ML classifiers, EDM, IDM, dictionaries, and DSPM (Dig Security to Cortex Data Security)"
collection: products
summary: "Palo Alto Networks classifies sensitive data in two product lines. Enterprise DLP, used across Strata and Prisma SASE, inspects data in motion with patterns, ML and LLM-trained classifiers, EDM, IDM, dictionaries and OCR. DSPM, which began with the Dig Security acquisition in 2023, moved from Prisma Cloud into Cortex Cloud, and in 2026 became part of Cortex Data Security, covers data at rest. This file explains each method, the history, and how the two lines relate as of November 2026."
as_of: 2026-11-20
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "About Enterprise DLP", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/overview", date: "2026-11-20"}
  - {id: S2, title: "Supported Detection Methods", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-detection-methods", date: "2026-11-20"}
  - {id: S3, title: "Supported EDM Data Set Formats", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/configure-exact-data-matching/supported-edm-data-set-formats", date: "2026-11-10"}
  - {id: S4, title: "Upload a Custom Document Type Using IDM", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/custom-document-types-for-enterprise-dlp/upload-a-custom-document-type/upload-a-custom-document-type-using-idm", date: "undated"}
  - {id: S5, title: "Upload a Custom Document Type Using Trainable Classifiers", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/custom-document-types-for-enterprise-dlp/upload-a-custom-document-type/upload-a-custom-document-type-using-trainable-classifiers", date: "undated"}
  - {id: S6, title: "Transforming Data Security with AI-Powered Classification", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/sase/transforming-data-security-with-ai-powered-classification/", date: "2024-05-22"}
  - {id: S7, title: "Enterprise Data Loss Prevention (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/network-security/enterprise-data-loss-prevention", date: "accessed 2026-11-29"}
  - {id: S8, title: "Palo Alto Networks Unveils Protection for Highly Evasive Threats with Prisma Browser, Extending SASE Leadership", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-unveils-protection-for-highly-evasive-threats-with-prisma-browser--extending-sase-leadership.", date: "2025-09-04"}
  - {id: S9, title: "Palo Alto Networks Completes Acquisition of Dig Security", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2023/palo-alto-networks-completes-acquisition-of-dig-security", date: "2023-12-05"}
  - {id: S10, title: "Palo Alto Networks Introduces Cortex Cloud, the Future of Real-Time Cloud Security", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-introduces-cortex-cloud--the-future-of-real-time-cloud-security", date: "2025-02-13"}
  - {id: S11, title: "Data Security Posture Management (Cortex Cloud product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/cortex/cloud/data-security-posture-management", date: "accessed 2026-11-29"}
  - {id: S12, title: "Cortex Cloud 2.2 release blog", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/cloud-security/cortex-cloud-2-2.md/", date: "2026-07-28"}
  - {id: S13, title: "Announcing the Public Preview of Cortex Data Security: Unified Data Protection for the AI Era", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/security-operations/cortex-data-security-ai-data-protection/", date: "2026-08-11"}
  - {id: S14, title: "Cortex Data Security - New AI-Native Operating Model for Protecting Data - Goes GA", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/security-operations/cortex-data-security-ga-dlp-ddr/", date: "2026-09-15"}
  - {id: S15, title: "Enable Optical Character Recognition", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/activation-and-onboarding/enable-ocr", date: "2026-11-17"}
  - {id: S16, title: "How Does Endpoint DLP Work?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/endpoint-dlp/how-does-endpoint-dlp-work", date: "2026-11-10"}
  - {id: S17, title: "Prisma Browser: Enterprise Data Loss Prevention integration", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-browser/integrations/first-party-integrations/enterprise-data-loss-prevention_0", date: "2026-11-19"}
---

# Data classification and data security at Palo Alto Networks

## Two engines, one vocabulary

As of late 2026, Palo Alto Networks classifies sensitive data in two product lines:

1. **Enterprise DLP** covers data *in motion*. It is the cloud-delivered engine behind NGFW, Prisma Access, SaaS Security, Prisma Browser, Prisma AIRS, Endpoint DLP and Email DLP [S1].
2. **DSPM** covers data *at rest* in cloud, SaaS, on-premises and AI data stores. It started with the Dig Security acquisition, sat in Prisma Cloud, moved into **Cortex Cloud** (2025), and is now part of **Cortex Data Security** (2026) [S9][S10][S12][S13][S14].

The sources reviewed do **not** say that these two engines share a single classification service. Cortex Data Security describes a "common classification engine" across DSPM, DLP and DDR *within Cortex* [S13]. The GA post does not mention Enterprise DLP or SASE [S14]. See "Open questions".

## Enterprise DLP classification methods

| Method | What it detects | Key facts |
|---|---|---|
| Predefined data patterns | PII, financial, health and similar identifiers | 1,000+ predefined patterns and 20 predefined profiles, updated automatically [S1] |
| Custom data patterns | Organisation-specific formats | Weighted regex, proximity keywords, file-property (metadata) criteria [S1] |
| ML/LLM-augmented patterns | The same identifiers, with fewer false positives | Regex patterns enhanced with ML classifiers. LLMs used to set ground truth for training [S1][S6] |
| DNN document classifiers | Document *types* (financial, healthcare, legal, source code) | Predefined, deep-neural-network based [S1][S6] |
| Image classifiers | ID documents (driver's licences, passports, national IDs) | ML on images [S6] |
| Data dictionaries | Keywords and phrases | Used in advanced and nested profiles to improve accuracy [S2] |
| Exact Data Matching (EDM) | Specific records from structured sources | 30 columns, 130M rows, 120M cells per data set by default; 500M cells per tenant; support can raise to 1B and 2B [S3] |
| Indexed Document Matching (IDM) | Near-copies of the organisation's own documents (fingerprints) | At least 250 characters; images ignored [S4] |
| Trainable classifiers | Organisation-specific document categories | Positive and negative example sets, at least 20 documents per .zip (50 recommended) [S5] |
| OCR | Text inside images | 20 MB max image, 15 images per file, English and Japanese [S15] |

**Data profiles** combine these methods with Boolean logic and thresholds. Security policy rules reference the profiles [S1][S2].

### Where each method runs
Not every enforcement point supports every method:
- **Endpoint DLP** scanning of data at rest runs locally with **regex and OCR only**. ML, EDM, IDM and trainable classifiers are **not** supported for it [S16].
- **Prisma Browser** "on-device" profiles detect locally with regex, dictionaries and basic types. **EDM, IDM and ML need cloud-assisted profiles**, which add latency [S17].
- OCR is available on NGFW, Prisma Access, SaaS Security Inline, Data Security, Prisma AIRS and Prisma Browser [S15].

### Handling of training data
Palo Alto Networks says it does not use customers' sensitive information to train its predefined AI-powered document detections. Custom document uploads, and the models trained on them, are specific to the customer's organisation [S1]. Users can report false positives against incidents, and those reports feed retraining [S1][S6].

## DSPM: from Dig Security to Cortex Data Security

| Date | Event |
|---|---|
| 5 Dec 2023 | Palo Alto Networks completes the acquisition of **Dig Security**, a DSPM provider. Dig's capabilities are to be integrated into **Prisma Cloud** to protect data across cloud data stores [S9] |
| 13 Feb 2025 | **Cortex Cloud** is announced as the next version of Prisma Cloud, merged with Cortex CDR. Availability is set for later in Q3 FY25, with an upgrade path for Prisma Cloud customers [S10] |
| 28 Jul 2026 | The Cortex Cloud 2.2 release extends DSPM discovery, classification, exposure analysis and governance to **Google Drive, Microsoft 365, Teams, Salesforce and Claude**, adds AI dataset security for AWS Bedrock environments, and adds AI-based "File Topic Classification" [S12] |
| 11 Aug 2026 | Public preview of **Cortex Data Security**: DSPM, DLP and DDR with "a common classification engine and centralized inventory" across cloud, SaaS, on-premises and AI environments [S13] |
| 15 Sep 2026 | Cortex Data Security reaches **GA** after two months of preview. An October release was to add "DLP Harmonization", bringing in policies from Cortex Endpoint DLP and Microsoft Purview, and Unified DDR [S14] |

The current DSPM product page claims "hundreds of built-in classifiers" covering items such as source code, business documents and developer secrets. It also describes access governance for data used in AI training and deployments [S11]. It gives no exact classifier count [S11].

## Positioning: "unified data security"

- In Prisma SASE (Sep 2025, "Prisma SASE 4.0"), Palo Alto Networks describes AI-augmented classification across **structured, unstructured and in-use data**, with **over 140 pre-trained ML classifiers**, customisable models for patents, contracts and source code, and a claimed **"10x fewer false positives"** [S8]. It frames this as protection against AI agents, copilots and plugins that access corporate data [S8].
- On the Enterprise DLP product page, the claimed channel coverage is network, remote users, sanctioned and unsanctioned SaaS, email, endpoints, secure browser, private apps, clouds and GenAI apps, for data at rest and in motion [S7].
- In Cortex, the message is a single control plane for DSPM, DLP and DDR, with remediation through XSOAR and AgentiX across 1,000+ integrations [S13].

**Inference (not a vendor statement):** a customer that wants one classification taxonomy across SASE DLP and cloud DSPM may face two consoles: Strata Cloud Manager for Enterprise DLP, and the Cortex platform for Cortex Data Security. The sources do not confirm whether data profiles or classifiers are synchronised between them.

## Conflicting figures

| Metric | Value | Source and date |
|---|---|---|
| ML/LLM-augmented patterns | 250+ | Blog, May 2024 [S6] |
| | 300+ | Product page, accessed Nov 2026 [S7] |
| Pre-trained classifiers | 100+ DNN | Blog, May 2024 [S6] |
| | 140+ ML | Press release, Sep 2025 [S8] |
| | "hundreds" (DSPM) | Cortex DSPM page [S11] |
| Trainable ML classifiers | 100+ | Product page [S7] |
| False-positive reduction | >90% | Blog, May 2024 [S6] |
| | "10x fewer" | Press release, Sep 2025 [S8] |

These are vendor marketing figures, and they use different units (patterns, classifiers, identifiers). They are not directly comparable.

## Open questions / not verified

- Whether Enterprise DLP (SASE) and Cortex Data Security share classifiers or data profiles, or are separate engines.
- The price of the Dig Security deal. It was not in the press releases fetched, and press estimates were not verified.
- Whether "DLP Harmonization" (planned for October 2026) shipped, and whether it covers Enterprise DLP policies.
- Whether DSPM classification runs entirely inside the customer's cloud account. Search snippets of older Palo Alto pages said so, but the current product page does not state it [S11].
- Support for Microsoft Purview (MPIP) sensitivity labels. An August 2025 Palo Alto blog reported in search results says Cortex DSPM catalogs MPIP labels. The page was not fetched.
