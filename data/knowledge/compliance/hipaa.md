---
doc_id: compliance-hipaa
title: "HIPAA: Privacy, Security and Breach Notification Rules applied to GenAI data loss"
collection: compliance
summary: "HIPAA's Privacy, Security and Breach Notification Rules (45 CFR Parts 160 and 164) govern protected health information held by US covered entities and their business associates. Pasting PHI into a public GenAI tool without a business associate agreement is an impermissible disclosure that may be a reportable breach. HHS's January 2025 proposed Security Rule overhaul was still not final as of mid-2026, with final action listed for July 2027."
as_of: 2026-07-08
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "45 CFR 164.312 - Technical safeguards", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.312", date: "accessed 2026-11-29"}
  - {id: S2, title: "45 CFR 164.308 - Administrative safeguards", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.308", date: "accessed 2026-11-29"}
  - {id: S3, title: "45 CFR 164.502 - Uses and disclosures of PHI: general rules", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.502", date: "accessed 2026-11-29"}
  - {id: S4, title: "45 CFR 164.404 - Notification to individuals", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.404", date: "accessed 2026-11-29"}
  - {id: S5, title: "45 CFR 164.408 - Notification to the Secretary", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.408", date: "accessed 2026-11-29"}
  - {id: S6, title: "45 CFR 164.514 - Other requirements relating to uses and disclosures (de-identification)", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.514", date: "accessed 2026-11-29"}
  - {id: S7, title: "Guidance on HIPAA and Cloud Computing", publisher: "U.S. Department of Health and Human Services, Office for Civil Rights", url: "https://www.hhs.gov/hipaa/for-professionals/special-topics/cloud-computing", date: "2016-10"}
  - {id: S8, title: "FAQ: If a CSP stores only encrypted ePHI and does not have a decryption key, is it a HIPAA business associate?", publisher: "U.S. Department of Health and Human Services", url: "https://www.hhs.gov/hipaa/for-professionals/faq/2076/if-a-csp-stores-only-encrypted-ephi-and-does-not-have-a-decryption-key-is-it-a-hipaa-business-associate/index.html", date: "2016-10"}
  - {id: S9, title: "HIPAA Security Rule Update Postponed", publisher: "The HIPAA Journal", url: "https://www.hipaajournal.com/hipaa-security-rule-update-postponed", date: "2026-07-08"}
  - {id: S10, title: "Feds push back HIPAA security rule overhaul to July 2027", publisher: "Fierce Healthcare", url: "https://www.fiercehealthcare.com/health-tech/feds-push-back-hipaa-security-rule-overhaul-july-2027", date: "2026-07"}
  - {id: S11, title: "HHS Applies Inflation Increase to Penalties for HIPAA Violations", publisher: "The HIPAA Journal", url: "https://www.hipaajournal.com/hhs-applies-inflation-increase-penalties-for-hipaa-violations/", date: "2026-01"}
  - {id: S12, title: "HIPAA penalty amounts to stay at 2025 levels, HHS says", publisher: "Paubox", url: "https://www.paubox.com/blog/hipaa-penalty-amounts-to-stay-at-2025-levels-hhs-says", date: "2026"}
  - {id: S13, title: "HHS rulemaking timeframes update (HIPAA)", publisher: "Davis Wright Tremaine", url: "https://www.dwt.com/blogs/privacy--security-law-blog/2026/07/hhs-updates-hipaa-rulemaking-timeframes", date: "2026-07"}
  - {id: S14, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
  - {id: S15, title: "SOC 2+ (Trust Center)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/soc", date: "accessed 2026-11-29"}
  - {id: S16, title: "45 CFR 164.402 - Definitions (breach, unsecured PHI)", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.402", date: "accessed 2026-11-29"}
  - {id: S17, title: "45 CFR 164.306 - Security standards: general rules", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/45/164.306", date: "accessed 2026-11-29"}
---

# HIPAA: Privacy, Security and Breach Notification Rules applied to GenAI data loss

*Informational summary for requirement analysis; not legal advice.*

## Instrument and who it applies to

HIPAA's administrative simplification rules sit in 45 CFR Parts 160 and 164: the Privacy Rule (Subpart E), the Security Rule (Subpart C) and the Breach Notification Rule (Subpart D). They apply to **covered entities** (health plans, health care clearinghouses and providers that conduct standard electronic transactions) and to their **business associates**, meaning vendors that create, receive, maintain or transmit protected health information (PHI) on their behalf [S3] [S7]. Electronic PHI (ePHI) is the subject of the Security Rule.

In a typical GenAI data-loss scenario, a hospital or insurer clinician who pastes a discharge summary into a public chatbot is disclosing PHI to a third party. Unless that GenAI provider is a business associate under a signed agreement, the disclosure is generally not permitted.

## Provisions most relevant to GenAI DLP

### Privacy Rule: minimum necessary and business associates

- **Minimum necessary (164.502(b))**: covered entities and business associates must make reasonable efforts to limit PHI to the "minimum necessary to accomplish the intended purpose" of a use, disclosure or request. Exceptions include disclosures to providers for treatment, to the individual, under an authorisation, and as required by law [S3].
- **Disclosures to business associates (164.502(e))**: PHI may be given to a business associate only with "satisfactory assurance", documented in a written contract meeting 164.504(e), that it will safeguard the information [S3].

### Security Rule: administrative and technical safeguards

| Section | Safeguard | Status today | GenAI DLP relevance |
|---|---|---|---|
| 164.308(a)(1) | Risk analysis, risk management, sanction policy, information system activity review | Required [S2] | GenAI use must be in the risk analysis; DLP logs support activity review; sanctions back up an acceptable-use policy. |
| 164.308(a)(4) | Information access management (access authorisation, establishment and modification) | Addressable (except clearinghouse isolation) [S2] | Limits who can move ePHI into which apps. |
| 164.308(a)(5) | Security awareness and training (reminders, malware protection, log-in monitoring, passwords) | Addressable [S2] | Real-time user coaching at the point of upload is a form of security reminder. |
| 164.308(a)(6) | Security incident procedures: response and reporting | Required [S2] | A blocked or detected PHI upload is a security incident to triage. |
| 164.308(b) | Business associate contracts | Written contract required [S2] | Basis for allowing only GenAI vendors that sign a BAA. |
| 164.312(a) | Access control: unique user ID (required), emergency access (required), automatic logoff and encryption (addressable) [S1] | Mixed | User-attributed DLP events need unique IDs. |
| 164.312(b) | Audit controls (standard) [S1] | Standard | Record activity in systems holding ePHI. |
| 164.312(c) | Integrity; mechanism to authenticate ePHI (addressable) [S1] | Mixed | Less central to DLP. |
| 164.312(d) | Person or entity authentication (standard) [S1] | Standard | Tie GenAI sessions to authenticated identity. |
| 164.312(e) | Transmission security; integrity controls and encryption (addressable) [S1] | Mixed | Protect ePHI in transit, including to approved AI services. |

"Addressable" does not mean optional: the entity must assess whether the specification is reasonable and appropriate, implement it if so, and otherwise document why and implement an equivalent alternative where reasonable (164.306(d)) [S17].

### De-identification

Data de-identified under 164.514(b) is no longer PHI. The safe-harbour method removes 18 identifier types (names, sub-state geography, dates other than year, phone and fax numbers, email, SSN, medical record, health plan and account numbers, licence numbers, vehicle and device identifiers, URLs, IP addresses, biometrics, full-face photos, and any other unique code) and requires no actual knowledge that the rest could identify the person; alternatively an expert determines re-identification risk is "very small" [S6]. This is directly relevant to DLP **redaction**: removing safe-harbour identifiers from a prompt before it reaches a GenAI service can turn a prohibited disclosure into a permitted one, provided the de-identification standard is truly met.

### Cloud and GenAI vendors as business associates

HHS's 2016 cloud guidance says a cloud service provider that creates, receives, maintains or transmits ePHI is a business associate, and that holding only encrypted data without the key ("no-view" service) does **not** remove that status [S7] [S8]. Providers that receive only properly de-identified data are not business associates [S8]. No HHS guidance specific to GenAI chatbots was found during research; applying the same business-associate logic, a consumer chatbot account with no BAA is not a permitted recipient of PHI (an inference, not an HHS statement).

## Breach notification

A breach of *unsecured* PHI must be notified to affected individuals without unreasonable delay and no later than **60 calendar days** after discovery [S4]. Breaches affecting 500 or more individuals must also be reported to HHS at the same time; smaller breaches are logged and reported to HHS within 60 days after the end of the calendar year [S5]. (Media notice for large state-level breaches is in 164.406, not reviewed here.) An impermissible disclosure, such as a PHI upload to a non-BAA GenAI service, is presumed to be a breach unless the entity demonstrates a low probability of compromise through a risk assessment covering at least the nature and extent of the PHI, the unauthorised recipient, whether it was actually acquired or viewed, and mitigation (164.402) [S16]. PHI is "unsecured" unless rendered unusable, unreadable or indecipherable using HHS-specified methods such as qualifying encryption [S16].

## Penalties

Civil money penalties are tiered by culpability and adjusted for inflation. After HHS applied the 2025 adjustment (multiplier 1.02598) in January 2026, amounts ranged from **$145 to $2,190,294 per violation**, with a calendar-year cap of **$2,190,294** for identical provisions [S11]. HHS announced it would not apply a further inflation increase in 2026 [S12]. Since 2019 OCR has used enforcement discretion to apply lower annual caps for the lower tiers; that discretion is policy, not regulation [S11].

## Proposed Security Rule overhaul (status)

HHS OCR published a proposed rule to modernise the Security Rule in the Federal Register on **6 January 2025** [S9]. Its main proposals included removing the required/addressable distinction, mandating controls such as encryption, multi-factor authentication, network segmentation and anti-malware, annual compliance audits, penetration tests, vulnerability scans every six months, and risk analyses based on a technology asset inventory and a network map of ePHI flows, plus tighter business associate verification [S9].

Status: the regulatory agenda had targeted May 2026 for a final rule; in July 2026 the target moved to **July 2027** [S9] [S10] [S13]. Agenda dates are not binding [S9]. **The current (pre-2025) Security Rule remains the law as of the retrieval date.** One report said a final rule had gone to OMB in April 2026, which sits awkwardly with the later delay; this was not verified.

## What this means for a GenAI DLP requirement

For a healthcare customer, HIPAA-driven requirements typically include:

1. **Block PHI to non-BAA GenAI services**: inline detection of PHI in prompts and file uploads to unsanctioned AI apps, with block as the default action (164.502(e), 164.308(b)) [S3] [S2].
2. **Allow-list of BAA-covered AI services**, enforced per app and per tenant (e.g. corporate vs personal accounts of the same app).
3. **Detection tuned to PHI**: medical record numbers, health plan IDs, diagnosis and procedure codes, names with dates of birth, and the other safe-harbour identifiers [S6].
4. **Optional redaction/de-identification** before release, if the customer wants clinicians to keep using approved tools on de-identified text.
5. **Incident records** detailed enough to run the four-factor breach risk assessment and meet the 60-day clock [S16] [S4], and to feed the required information system activity review [S2].
6. **Planning for the proposed rule**: asset inventory and ePHI data-flow maps that include AI services [S9].

## Palo Alto Networks mapping (vendor claims, not certifications)

- Enterprise DLP's predefined **HIPAA** profile detects US national ID/SSN, US names, dates of birth, medical conditions, US addresses, disability-related terms and lifestyle keywords; separate **Personal Health Information (PHI)** and **Healthcare** profiles cover ICD-9/ICD-10, NPI, CLIA and DEA numbers [S14].
- Palo Alto Networks says its SOC 2+ report adds an expanded control set aligned with the HIPAA Security Rule [S15]. This is an attestation about Palo Alto Networks' own controls, not a statement that a customer's deployment is HIPAA compliant.

## Open questions / not verified

- HHS.gov pages returned HTTP 403 to automated fetches; HHS cloud guidance content was taken from HHS URLs via search excerpts and law-firm summaries.
- Whether Palo Alto Networks signs BAAs, and for which services, was **not verified**: its public legal-notices page lists a Customer Data Processing Addendum but no BAA (checked 2026-11-29). Third-party sites claim BAAs are available for eligible services.
- The status of the separate HIPAA Privacy Rule final rule (reported as scheduled for August 2026) was not confirmed.
- Whether the proposed Security Rule reached OMB review in April 2026 is contested between sources.
- State health-privacy laws (e.g. Washington My Health My Data) were out of scope.
