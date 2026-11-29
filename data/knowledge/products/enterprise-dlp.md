---
doc_id: products-enterprise-dlp
title: "Palo Alto Networks Enterprise DLP: architecture, enforcement points, detection methods and documented limits"
collection: products
summary: "Enterprise DLP is Palo Alto Networks' cloud-delivered data loss prevention service. It is used by NGFW, Prisma Access, SaaS Security, Data Security, Prisma AIRS and Prisma Browser, and it extends to endpoints and email. This file covers how it works, how it detects sensitive data, how incidents are handled, and the limits documented on docs.paloaltonetworks.com as of November 2026."
as_of: 2026-11-20
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "About Enterprise DLP", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/overview", date: "2026-11-20"}
  - {id: S2, title: "What's Supported with Enterprise DLP?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention", date: "2026-11-20"}
  - {id: S3, title: "Supported Detection Methods", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-detection-methods", date: "2026-11-20"}
  - {id: S4, title: "Supported File Types", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-file-types", date: "2026-11-20"}
  - {id: S5, title: "Supported Apps", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/supported-applications", date: "2026-11-20"}
  - {id: S6, title: "Enterprise DLP Limitations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/release-notes/limitations.html", date: "2026-11-13"}
  - {id: S7, title: "Edit the Enterprise DLP Data Filtering Settings on Strata Cloud Manager", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/edit-the-enterprise-dlp-data-filtering-settings/edit-the-enterprise-dlp-data-filtering-settings-on-cloud-management", date: "2026-11-20"}
  - {id: S8, title: "Reasons for Inspection Failure", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/monitor-enterprise-dlp/enterprise-dlp-incident-management/reasons-for-inspection-failure", date: "2026-11-10"}
  - {id: S9, title: "Supported EDM Data Set Formats", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/configure-exact-data-matching/supported-edm-data-set-formats", date: "2026-11-10"}
  - {id: S10, title: "Enable Optical Character Recognition", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/activation-and-onboarding/enable-ocr", date: "2026-11-17"}
  - {id: S11, title: "How Does Endpoint DLP Work?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/endpoint-dlp/how-does-endpoint-dlp-work", date: "2026-11-10"}
  - {id: S12, title: "How Does Email DLP Work?", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/email-dlp/how-does-email-dlp-work", date: "2026-11-10"}
  - {id: S13, title: "Upload a Custom Document Type Using IDM", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/custom-document-types-for-enterprise-dlp/upload-a-custom-document-type/upload-a-custom-document-type-using-idm", date: "undated"}
  - {id: S14, title: "Upload a Custom Document Type Using Trainable Classifiers", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/custom-document-types-for-enterprise-dlp/upload-a-custom-document-type/upload-a-custom-document-type-using-trainable-classifiers", date: "undated"}
  - {id: S15, title: "Enterprise Data Loss Prevention (product page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/network-security/enterprise-data-loss-prevention", date: "accessed 2026-11-29"}
  - {id: S16, title: "Transforming Data Security with AI-Powered Classification", publisher: "Palo Alto Networks Blog", url: "https://www.paloaltonetworks.com/blog/sase/transforming-data-security-with-ai-powered-classification/", date: "2024-05-22"}
  - {id: S17, title: "Create a Security Policy for ChatGPT on Panorama", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/administration/configure-enterprise-dlp/enterprise-dlp-and-ai-apps/create-a-security-policy-rule-for-chatgpt/create-a-security-policy-for-chatgpt-on-panorama.html", date: "2026-11-10"}
  - {id: S18, title: "New Region Support for Enterprise DLP (November 2025)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/whats-new/new-features/november-2025/new-region-support-for-enterprise-dlp-november-2025", date: "2025-11"}
  - {id: S19, title: "Regional Support for Enterprise DLP Evidence Storage (October 2025)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/whats-new/new-features/october-2025/multi-region-evidence-storage-for-enterprise-dlp", date: "2025-10"}
  - {id: S20, title: "Palo Alto Networks Unveils Protection for Highly Evasive Threats with Prisma Browser, Extending SASE Leadership", publisher: "Palo Alto Networks (press release)", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-unveils-protection-for-highly-evasive-threats-with-prisma-browser--extending-sase-leadership.", date: "2025-09-04"}
---

# Palo Alto Networks Enterprise DLP

## What it is

Enterprise DLP (E-DLP) is Palo Alto Networks' data loss prevention engine. It runs as a cloud service: the enforcement points send it content, and it inspects that content in context and returns a verdict [S1]. Palo Alto Networks does not position it as a separate appliance. It is one detection engine shared by its network, SASE, SaaS, browser, AI, endpoint and email products [S1][S2]. AI Access Security, the GenAI control product, uses Enterprise DLP as its detection engine for prompts and uploads (see `products-ai-access-security`).

The docs say the service comes with **more than 1,000 predefined data patterns and 20 predefined data profiles**. New patterns and profiles are delivered automatically [S1]. Verdicts are cached for 90 days, and traffic is inspected again when the cache expires or when the matching rule or profile changes [S1].

## Enforcement points (where Enterprise DLP is applied)

The current docs list these platforms [S1][S2]:

| Enforcement point | How it uses Enterprise DLP | Notes |
|---|---|---|
| Next-Generation Firewall (NGFW), managed by Panorama or Strata Cloud Manager | The firewall inspects traffic that matches a data filtering profile in a Security policy rule, then alerts or blocks | PA-410, PA-415 and PA-415-5G are not supported [S6] |
| Prisma Access, managed by Panorama or Strata Cloud Manager | Same model as NGFW, delivered from the cloud SASE service | |
| SaaS Security Inline | Inline CASB for unsanctioned SaaS apps | See `products-saas-security` |
| Data Security (formerly SaaS Security API) | API scanning of sanctioned SaaS apps | See `products-saas-security` |
| Prisma AIRS | AI runtime security | Covered in the Prisma AIRS file (separate) |
| Prisma Browser | In-browser controls with local or cloud-assisted detection | See `products-genai-dlp-solution-map` |
| Endpoint DLP (via Prisma Agent) | Peripheral control, inspection of data in motion to peripherals, and scanning of data at rest | Separate Endpoint DLP license [S11] |
| Email DLP (Exchange Online, Gmail) | Outbound mail is routed to Enterprise DLP through transport rules | Separate Email DLP license [S12] |

### Licensing

To use Enterprise DLP you need an Enterprise DLP license, plus the license each enforcement point requires. Alternatively, Enterprise DLP is included in the Prisma Access CASB, Next-Generation CASB for Prisma Access and NGFW (CASB-X), Data Security and Prisma Pro licenses [S2]. Email DLP and Endpoint DLP each need an additional license of their own [S11][S12]. Palo Alto Networks' May 2024 blog offered a 90-day free trial of Enterprise DLP [S16]. The current status of that offer has not been verified.

### Management

Data profiles can be managed from Panorama or Strata Cloud Manager (SCM). DLP rules are configured in SCM, and data filtering profiles in Panorama [S1]. Several advanced detection methods (EDM, custom document types, data dictionaries, OCR) are configured in SCM even when the firewall is managed by Panorama. "Detect unique occurrences" is supported only in SCM [S3].

## Detection methods

### Data patterns and data profiles
- **Data patterns** are predefined or custom detectors of sensitive content. Custom patterns can use weighted regular expressions, proximity keywords and metadata (file property) criteria [S1].
- **Data profiles** group patterns and detection methods, and Security policy rules reference them [S1]. **Advanced data profiles** can combine predefined, regex and file-property patterns with EDM data sets and custom document types [S3].
- **Data dictionaries** are lists of keywords or phrases used as match criteria to improve accuracy [S3].

### ML and LLM-augmented classification
- Palo Alto Networks says it augments regex-based patterns with ML classifiers, and that LLMs are used to set the ground truth for training those models [S16]. The 2024 blog describes LLMs in the training role only. It does not say whether LLMs run during live inspection [S16].
- Enterprise DLP uses deep neural network (DNN) document classifiers for financial, healthcare, legal and source-code documents, plus image classifiers for items such as driver's licences, passports and national IDs [S1][S16].
- Users can report false positives against an incident, and those reports feed model retraining [S1].
- **The vendor's figures differ by source and date.** See "Conflicting figures" below.

### Exact Data Matching (EDM)
EDM detects specific records from structured sources, such as a customer or patient table [S3]. The default limits are **30 columns and 130 million rows per data set, 120 million cells per data set, and 500 million cells per tenant**. Support can raise these to 1 billion cells per data set and 2 billion per tenant [S9]. Inspection stops at whichever limit is hit first [S9]. Data sets are uploaded as CSV or TSV files in UTF-8, UTF-16, ISO-8859-1 or US-ASCII. A cell is evaluated for at most 50 recognised data-type values [S9]. The page calls the data sets "encrypted" but does not explain the hashing or encryption scheme [S9].

### Custom document types: IDM and trainable classifiers
- **Indexed Document Matching (IDM)** fingerprints your own documents so that near-copies can be detected. The source document must contain at least 250 characters, and embedded images are ignored [S13].
- **Trainable classifiers** train a model specific to your organisation from positive and negative example sets uploaded as .zip files. Each set needs at least 20 documents, and 50 are recommended [S14]. Palo Alto Networks states that customer data is not used to train its predefined models [S1].
- The docs warn that high variance between documents lowers accuracy [S14].

### Optical Character Recognition (OCR)
OCR extracts text from images for file-based inspection [S3][S10]. The documented limits [S10]:
- maximum image size of 20 MB; optimal resolution between 50×50 and 1,800×1,800 px;
- **15 images per forwarded file, chosen at random**;
- skew above about 15° typically breaks detection;
- languages: English and Japanese, plus alphanumeric English characters.
OCR is supported on NGFW, Prisma Access, SaaS Security Inline, Data Security, Prisma AIRS and Prisma Browser [S10]. On NGFW and Prisma Access, floating images are not detected [S6].

## File and non-file inspection

- **File-based traffic.** File types are identified by file signature (magic bytes) as well as extension [S4]. Archives such as 7z, bzip2, cab, gzip and iso are opened up to 8 levels deep, with at most 1,024 sub-files and 125 MB of extracted text. **Encrypted or password-protected archives are not inspected** [S4]. File names can be up to 64 bytes long [S4]. HTTP/1.1 is supported. HTTP/2 needs Enterprise DLP plugin 3.0.2 or later, or SCM [S4].
- **Non-file traffic** covers content that is not a file, such as pasted text, form submissions and chat messages. That is the channel GenAI prompts travel over [S2]. It must be enabled explicitly. For ChatGPT, Palo Alto Networks' how-to guide makes non-file inspection a required step [S7][S17]. Newer releases add a WebSocket inspection toggle [S7].

### Size and latency settings (Strata Cloud Manager)

| Setting | Documented range | Default action when exceeded |
|---|---|---|
| Max file size | 1–100 MB (Prisma Browser: 1–150 MB) [S7] | Allow [S7] |
| Max non-file data size | 1–500 KB [S7] | Allow [S7] |
| Min non-file data size | 250–4,000 bytes [S7] | n/a |
| Max latency | up to 240 s for files, 30 s for non-file data [S8] | Allow [S7] |
| Action on any error | Allow or Block [S7] | Allow [S7] |

**Inference (not a vendor statement):** these error and threshold actions default to Allow, so a default configuration **fails open**. Oversized prompts, slow scans and errors pass through uninspected unless an administrator changes those actions to Block. The "Log Files Not Scanned" toggle creates an incident whenever content cannot be inspected [S7].

The per-application maximum file size varies. Most web apps allow 100 MB, with lower limits for some apps, for example Grammarly at 4 MB and Microsoft Teams desktop at 10 MB [S5]. Non-file inspection requires PAN-OS 10.2.3 or later [S5].

### Decryption prerequisite
On NGFW and Prisma Access, Enterprise DLP can only inspect HTTPS content that has been decrypted. The ChatGPT guide requires a decryption policy rule, and it warns **not** to enable "Strip ALPN", because doing so stops Enterprise DLP inspecting egress traffic to ChatGPT [S17]. In that guide, blocking is driven by the action in the data filtering profile, not the Security rule's action [S17].

## Endpoint DLP

Endpoint DLP runs in the Prisma Agent. It needs an Endpoint DLP license and, when used with Prisma Access, Prisma Access 5.1 or later [S11]. It covers:
- **Peripheral control** (allow or block USB devices) and **data in motion** to USB, mapped network shares and printers, plus the Google Drive and OneDrive desktop apps. Files are sent with their SHA to Enterprise DLP for a verdict [S11].
- **Data at rest scanning**, which runs locally with regex patterns and OCR. **ML, EDM, IDM and trainable classifiers are not supported** for this. Verdicts expire after 90 days [S11].
- Supported OS: Windows 10 version 2004 or later, and macOS 12 or later. Data in motion is capped at 100 MB for Alert and 50 MB for Block [S11].
- The page does not cover clipboard or browser channels [S11].

## Email DLP

Exchange Online or Gmail transport rules route outbound mail to Enterprise DLP. It inspects the subject, body and attachments, and the mail platform then applies a Block, Quarantine, Approval or Encrypt verdict [S12]. The limits are 150 MB per message, 130 MB per attachment and nested .eml files up to 5 levels deep. Links to documents are not inspected [S12]. Email DLP is available in Australia, Germany, India, Japan, Singapore, the UK and the US [S12]. Approval and Encrypt depend on particular Microsoft 365 licence tiers [S12].

## Incident management and reporting

- An incident is raised when traffic matches a profile attached to a policy rule. Incidents appear in the **Enterprise DLP Incident Manager** [S1].
- Snippets of matched data are partially masked by default. They can be fully masked, unmasked or disabled [S1].
- End-user notification can be agentless, through Cortex XSOAR with optional self-service temporary exemptions, or agent-based coaching through the Prisma Agent or GlobalProtect [S1].
- Custom block pages are not supported for NGFW or Prisma Access [S6].
- Audit logs record configuration changes made in SCM. A known issue shows the user as UNKNOWN when incidents are viewed [S1][S6].
- When inspection fails (password-protected file, size or latency exceeded, rate limit, parsing error), **no incident is generated, only a log entry** with a reason code [S8].

## Regions and data residency

The pages fetched do not give one consolidated region list. Release notes show regions being added over time. Evidence storage can be assigned to region-specific AWS, Azure or SFTP buckets, and if a region has no bucket configured, evidence download is not offered (October 2025) [S19]. Brazil was added in November 2025 [S18]. The Email DLP regions are listed above [S12].

## Selected documented limitations (Nov 2026)

- Raising the max file size to 21 MB or more is possible only from the Panorama CLI (Enterprise DLP 3.0.3) [S6].
- The Panorama plugin displays only the first 50 data patterns or profiles, although enforcement still uses all of them [S6].
- Sensitive data split by manual line breaks, typed into a new spreadsheet cell, or sitting in wrapped text inside images or PDFs can be missed [S6].
- Inspection ends if a download is paused [S4][S6].
- Some pattern combinations give inaccurate detections, for example the Cyprus address pattern alongside the US SSN pattern [S6].

## Conflicting figures

| Metric | Value | Source and date |
|---|---|---|
| ML/LLM-augmented data patterns | 250+ | Blog, May 2024 [S16] |
| | 300+ "LLM-augmented identifiers" | Product page, accessed Nov 2026 [S15] |
| Pre-trained DNN/ML classifiers | 100+ | Blog, May 2024 [S16] |
| | 140+ | Press release, Sep 2025 [S20] |
| Trainable ML classifiers | 100+ | Product page [S15] |
| False-positive reduction | >90% | Blog, May 2024 [S16] |
| | 95% (ebook teaser) | Product page [S15] |
| | "10x fewer" | Press release, Sep 2025 [S20] |
| Archive nesting / concurrency | Older doc snapshots in search results cited single-level compression and 25 concurrent uploads. The current page says 8 levels and all concurrent uploads | Current page [S4] |

All accuracy and false-positive figures are vendor claims with no published methodology.

## Open questions / not verified

- Whether LLMs run inline during inspection, or are used only in training.
- The full, current list of regions for the Enterprise DLP inspection service (as opposed to evidence and EDM storage).
- Whether Endpoint DLP covers clipboard or browser channels. The docs page fetched does not say.
- How EDM data is hashed or encrypted before upload.
- List prices and licence tier contents. None are published on the pages reviewed.
