---
doc_id: compliance-india-dpdp-act
title: "India's Digital Personal Data Protection Act 2023 and DPDP Rules 2025: phased obligations relevant to GenAI data loss"
collection: compliance
summary: "India's Digital Personal Data Protection Act, 2023 (Act No. 22 of 2023) was made operational by the DPDP Rules, 2025, notified in November 2025 with phased commencement: institutional provisions immediately, consent-manager provisions after 12 months (13 November 2026) and the core obligations after 18 months (13 May 2027). Its definition of a personal data breach includes accidental disclosure or sharing, so personal data pasted into a public GenAI tool can be a breach; failing to keep reasonable security safeguards carries penalties up to INR 250 crore."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "The Digital Personal Data Protection Act, 2023 (No. 22 of 2023), Gazette of India", publisher: "Ministry of Electronics and Information Technology / Ministry of Law and Justice", url: "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf", date: "2023-08-11"}
  - {id: S2, title: "DPDP Rules, 2025 Notified: A Citizen-Centric Framework for Privacy Protection and Responsible Data Use", publisher: "Press Information Bureau, Government of India", url: "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf", date: "2025-11-17"}
  - {id: S3, title: "Update: India's Digital Personal Data Protection Framework Comes Into Effect", publisher: "AZB & Partners", url: "https://www.azbpartners.com/bank/update-indias-digital-personal-data-protection-framework-comes-into-effect/", date: "2025-11-19"}
  - {id: S4, title: "Digital Personal Data Protection Rules, 2025 (MeitY page)", publisher: "Ministry of Electronics and Information Technology", url: "https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digital-Personal-Data-Protection-Rules-2025", date: "2025-11"}
  - {id: S5, title: "MeitY plans to cut short DPDP compliance timeline and notify cross border restrictions for SDFs", publisher: "S.S. Rana & Co. (via Chambers)", url: "https://chambers.com/articles/meity-plans-to-cut-short-dpdp-compliance-timeline-and-notify-cross-border-restrictions-for-sdfs", date: "2026-02-23"}
  - {id: S6, title: "MeitY seeks industry views on fast-tracking DPDP Act rollout, proposes 12-month compliance timeline", publisher: "Storyboard18", url: "https://www.storyboard18.com/digital/meity-seeks-industry-views-on-fast-tracking-dpdp-act-rollout-proposes-12-month-compliance-timeline-88332.htm", date: "2026-01"}
  - {id: S7, title: "Enforcement of the DPDP Act and Notification of the DPDP Rules", publisher: "Cyril Amarchand Mangaldas", url: "https://www.amsshardul.com/insight/enforcement-of-the-dpdp-act-and-notification-of-the-dpdp-rules/", date: "2025-11"}
  - {id: S8, title: "Enterprise, Email and Endpoint DLP Privacy Datasheet", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/dlp-privacy-datasheet", date: "2026-03-17"}
  - {id: S9, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
  - {id: S10, title: "Decoding the DPDP Act: what's required and how DSPM simplifies compliance", publisher: "Zscaler blog", url: "https://www.zscaler.com/blogs/product-insights/decoding-dpdp-act-what-s-required-and-how-dspm-simplifies-compliance", date: "accessed 2026-11-29"}
---

# India's DPDP Act 2023 and DPDP Rules 2025

*Informational summary for requirement analysis; not legal advice.*

## Instrument and status

- **Act**: The Digital Personal Data Protection Act, 2023 (No. 22 of 2023), received Presidential assent and was published on 11 August 2023 [S1].
- **Rules**: The Digital Personal Data Protection Rules, 2025 were notified in November 2025 and are published on the MeitY website [S4] [S2] [S3]. Sources disagree by one day on the date: law firms cite a gazette notification dated **13 November 2025** [S3] [S7], while the government's PIB backgrounder says **14 November 2025** [S2]. The consultation drew 6,915 inputs [S2].
- **Regulator**: the Data Protection Board of India, a fully digital body of four members; appeals go to the Telecom Disputes Settlement and Appellate Tribunal (TDSAT) [S2].

## Phased commencement

| Phase | Date (per AZB, from 13 Nov 2025 gazette) | What takes effect |
|---|---|---|
| I | 13 November 2025 | Definitions, establishment of the Data Protection Board, rule-making and procedural provisions, TDSAT appeals, RTI amendment [S3] |
| II | **13 November 2026** (12 months) | Consent manager registration and the Board's powers over registration breaches [S3] |
| III | **13 May 2027** (18 months) | The substantive regime: notice and consent, Data Fiduciary obligations including security safeguards and breach intimation, children's data, Data Principal rights, cross-border provisions, and the Board's inquiry and penalty powers [S3] |

The government describes this as an eighteen-month phased compliance period [S2]. Firms using the 14 November date put Phase III at 14 May 2027.

**Proposed acceleration (unconfirmed).** In January-February 2026 MeitY consulted stakeholders on shortening the 18-month window to 12 months (which would have ended 13 November 2026), notifying Significant Data Fiduciaries and cross-border restrictions for them immediately, and bringing data-retention rules forward [S5] [S6]. Reports disagreed on whether the cut would apply to all Data Fiduciaries or only Significant Data Fiduciaries, and officials said no final decision had been taken [S5] [S6]. **No notified amendment was found as of the retrieval date**, so the 13 May 2027 date is treated as current, with this caveat.

## Scope

The Act applies to processing of digital personal data within India (collected digitally, or collected offline and later digitised), and to processing outside India if connected with offering goods or services to Data Principals in India [S1]. It does not apply to personal or domestic processing, or to data made publicly available by the Data Principal or under a legal obligation [S1].

Key roles: a **Data Fiduciary** decides the purpose and means of processing; a **Data Processor** processes on its behalf; a **Data Principal** is the individual [S2]. The Act is built around consent and transparency, purpose limitation, data minimisation, accuracy, storage limitation, security safeguards and accountability [S2].

Employee data: processing "for the purposes of employment", including safeguarding the employer against loss or liability such as corporate espionage and maintaining confidentiality of trade secrets and intellectual property, is a listed **legitimate use** that does not require consent (Section 7(i)) [S1]. This is relevant both to the employee data that may leak and to the lawful basis for an employer's DLP monitoring.

## Provisions most relevant to GenAI DLP

### Breach definition (Section 2(u))

A "personal data breach" is any unauthorised processing of personal data or "accidental disclosure, acquisition, sharing, use, alteration, destruction or loss of access" that compromises its confidentiality, integrity or availability [S1]. An employee pasting customer personal data into a public chatbot is plausibly an accidental disclosure or sharing within this definition.

### Data Fiduciary duties (Section 8)

- The Data Fiduciary stays responsible for compliance, including for processing done by its processors, regardless of any contract terms (8(1)) [S1].
- Processors may be engaged only under a valid contract (8(2)) [S1]. A public GenAI service used without an enterprise agreement is not a contracted processor.
- Implement appropriate technical and organisational measures (8(4)) [S1].
- **Protect personal data with reasonable security safeguards to prevent personal data breach (8(5))** [S1].
- **Intimate each personal data breach to the Board and to each affected Data Principal (8(6))** [S1].
- Erase data when the purpose is served or consent withdrawn, and make processors erase it (8(7)) [S1].

### Security safeguards under the Rules

The Rules list minimum reasonable security safeguards, described by AZB as illustrative ("such as") rather than mandatory in every case: encryption, obfuscation, masking or tokenisation; access controls; logs and monitoring to detect unauthorised access; backup and continuity measures; **retaining logs and relevant data for one year**; security obligations in processor contracts; and appropriate technical and organisational measures [S3].

### Breach intimation under the Rules

On becoming aware of a breach, the Data Fiduciary must, without delay, send the Board a preliminary intimation and inform affected Data Principals in plain language (what happened, likely consequences, protective steps, contact point) [S2] [S3]. A detailed report to the Board is due **within 72 hours**, unless the Board extends the time on request [S3]. This is separate from the existing six-hour CERT-In cyber incident reporting duty under the IT Act and from sectoral reporting rules [S3].

### Retention

All Data Fiduciaries must retain personal data, traffic data and processing logs for at least one year from processing for specified government purposes, then erase them unless longer retention is required by law [S3]. Large e-commerce, online gaming and social media platforms have specific erasure timelines after three years of inactivity [S3].

### Cross-border transfers (Section 16 and the Rules)

The Act allows transfers abroad by default, except to countries the government restricts by notification ("negative list") (16(1)), and preserves stricter sectoral laws, such as financial-sector localisation rules (16(2)) [S1]. The Rules add that the government may restrict transfer of specified personal data by Significant Data Fiduciaries on the recommendation of a committee, and may require Data Fiduciaries to make personal data available to foreign states only on terms it sets by order [S3]. No negative list had been found published as of the retrieval date (not verified).

### Significant Data Fiduciaries

The government can designate Significant Data Fiduciaries based on factors including the volume and sensitivity of personal data, risk to Data Principals, and national-interest factors [S1]. Under Section 10 they must appoint a Data Protection Officer based in India and responsible to the board, appoint an independent data auditor, and carry out periodic Data Protection Impact Assessments [S1]; the Rules make the DPIA and audit annual and require them to check whether technical measures, including algorithmic software, risk Data Principal rights [S2] [S3].

## Penalties (Section 33 and Schedule)

| Breach | Maximum penalty |
|---|---|
| Failure to take reasonable security safeguards to prevent personal data breach (8(5)) | INR 250 crore |
| Failure to notify the Board or affected Data Principals of a breach (8(6)) | INR 200 crore |
| Breach of additional obligations for children (Section 9) | INR 200 crore |
| Breach of additional obligations of Significant Data Fiduciaries (Section 10) | INR 150 crore |
| Breach of Data Principal duties (Section 15) | INR 10,000 |
| Any other provision of the Act or Rules | INR 50 crore |

Source: the Schedule to the Act [S1], consistent with the PIB summary [S2]. (INR 1 crore = 10 million rupees.) The Board's penalty powers for the substantive obligations apply from Phase III [S3].

## What this means for a GenAI DLP requirement

For an Indian enterprise customer, or a multinational processing Indian residents' data, DPDP-driven GenAI DLP requirements would usually include:

1. **Prevent accidental disclosure** of personal data to unsanctioned GenAI services as part of "reasonable security safeguards" (8(5)), which carries the highest penalty tier [S1].
2. **Contracted processors only**: allow GenAI tools only where a valid processor contract exists (8(2)) [S1].
3. **Detection of Indian identifiers** (Aadhaar, PAN card numbers, passport, voter ID, mobile numbers, UPI IDs) in prompts and uploads.
4. **Breach-ready logging**: logs that let the organisation file a preliminary intimation without delay and a detailed report within 72 hours [S3], kept for at least one year [S3], and that also support the six-hour CERT-In clock where applicable.
5. **Data localisation awareness**: track where both the GenAI service and the security tool process data, in case transfer restrictions are notified for the customer's sector or its SDF status.
6. **Readiness by 13 May 2027**, with monitoring of whether MeitY shortens the timeline [S5].

## Palo Alto Networks mapping (vendor claims, not certifications)

- Palo Alto Networks' DLP privacy datasheet (17 March 2026) lists **India** among the AWS and GCP hosting locations for Enterprise DLP, which processes data in the location with lowest latency to the user; result logs are consolidated in the region chosen at onboarding [S8]. Whether a customer can force all inspection to stay in India was not stated.
- The predefined Enterprise DLP data profiles reviewed (24 profiles) include no India-specific profile such as Aadhaar or PAN [S9]. Detection of Indian identifiers may rely on individual data patterns or custom profiles; this was not verified.
- No Palo Alto Networks publication specifically on the DPDP Act was found; competitor Zscaler has published DPDP guidance [S10] (not reviewed in depth).

## Open questions / not verified

- The DPDP Rules text itself (G.S.R. number, rule numbering) was not read from the gazette; rule content comes from the PIB backgrounder and law-firm analysis. One firm footnote suggests the Rules are G.S.R. 846(E); unconfirmed.
- The one-day conflict on the notification date (13 vs 14 November 2025) is unresolved; it shifts Phase II and III dates by a day.
- Whether MeitY notified any amendment shortening the timeline, or designated any Significant Data Fiduciaries, by November 2026 was not found.
- Whether a Section 16 negative list has been notified was not found.
- Whether Palo Alto Networks offers India-only data residency for DLP inspection was not verified.
