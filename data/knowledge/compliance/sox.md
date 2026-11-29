---
doc_id: compliance-sox
title: "Sarbanes-Oxley (SOX) and SEC cyber disclosure: why GenAI data loss is an ICFR and disclosure concern"
collection: compliance
summary: "The Sarbanes-Oxley Act of 2002 requires US-listed companies' CEOs and CFOs to certify financial reports and internal controls (Section 302), and management to assess internal control over financial reporting, with auditor attestation for accelerated filers (Section 404). SOX does not mention DLP or AI, but IT general controls over access to financial data, and the SEC's 2023 cybersecurity disclosure rules, make leakage of financial data into GenAI tools a governance and disclosure issue."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "15 U.S.C. 7241 - Corporate responsibility for financial reports (SOX Section 302)", publisher: "Cornell Law School LII", url: "https://www.law.cornell.edu/uscode/text/15/7241", date: "accessed 2026-11-29"}
  - {id: S2, title: "15 U.S.C. 7262 - Management assessment of internal controls (SOX Section 404)", publisher: "Cornell Law School LII", url: "https://www.law.cornell.edu/uscode/text/15/7262", date: "accessed 2026-11-29"}
  - {id: S3, title: "18 U.S.C. 1350 - Failure of corporate officers to certify financial reports (SOX Section 906)", publisher: "Cornell Law School LII", url: "https://www.law.cornell.edu/uscode/text/18/1350", date: "accessed 2026-11-29"}
  - {id: S4, title: "17 CFR 240.13a-15 - Issuer's disclosure controls and procedures and internal control over financial reporting", publisher: "Cornell Law School LII (reproducing eCFR)", url: "https://www.law.cornell.edu/cfr/text/17/240.13a-15", date: "accessed 2026-11-29"}
  - {id: S5, title: "SEC Adopts Rules on Cybersecurity Risk Management, Strategy, Governance, and Incident Disclosure by Public Companies (Press Release 2023-139)", publisher: "U.S. Securities and Exchange Commission", url: "https://www.sec.gov/news/press-release/2023-139", date: "2023-07-26"}
  - {id: S6, title: "COSO and IT controls (Principle 11, general controls over technology)", publisher: "Journal of Accountancy (AICPA)", url: "https://www.journalofaccountancy.com/issues/2014/may/coso-it-controls-20138951", date: "2014-05-01"}
  - {id: S7, title: "Technology guidance abundant in COSO internal control proposal", publisher: "Journal of Accountancy (AICPA)", url: "https://www.journalofaccountancy.com/news/2012/dec/20126937.html", date: "2012-12"}
  - {id: S8, title: "PCAOB Staff Shares Observations From Outreach on Use of Generative AI in Audits and Financial Reporting", publisher: "Public Company Accounting Oversight Board", url: "https://pcaobus.org/news-events/news-releases/news-release-detail/pcaob-staff-shares-observations-from-outreach-on-use-of-generative-artificial-intelligence-in-audits-and-financial-reporting", date: "2024-07-22"}
  - {id: S9, title: "SEC Charges Two Investment Advisers with Making False and Misleading Statements About Their Use of Artificial Intelligence (Press Release 2024-36)", publisher: "U.S. Securities and Exchange Commission", url: "https://www.sec.gov/newsroom/press-releases/2024-36", date: "2024-03-18"}
  - {id: S10, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
---

# Sarbanes-Oxley (SOX) and SEC cyber disclosure: why GenAI data loss is an ICFR and disclosure concern

*Informational summary for requirement analysis; not legal or audit advice.*

## Instrument and who it applies to

The Sarbanes-Oxley Act of 2002 (Public Law 107-204) applies to issuers with securities registered with, or reporting to, the US Securities and Exchange Commission, including foreign private issuers listed in the US. Its key provisions for this topic are codified at 15 U.S.C. 7241 (Section 302), 15 U.S.C. 7262 (Section 404) and 18 U.S.C. 1350 (Section 906) [S1] [S2] [S3]. The SEC implements them through Exchange Act Rules 13a-15 and 15d-15 [S4].

**SOX does not mention data loss prevention, GenAI or confidentiality of non-financial data.** Its relevance to GenAI data loss is indirect: financial data and systems that feed the financial statements must be protected by effective internal controls, and executives certify those controls personally.

## Section 302: officer certifications

For each annual and quarterly report, the principal executive and financial officers certify that they reviewed the report, that it is not materially misleading, and that the financial statements fairly present the company's condition [S1]. They also certify that they are responsible for internal controls designed so that material information reaches them, that they evaluated those controls within 90 days before the report, and that they disclosed to the auditors and audit committee all significant deficiencies, material weaknesses, and "any fraud, whether or not material, that involves management or other employees" with a significant role in internal controls [S1].

## Section 404: internal control over financial reporting (ICFR)

- **404(a)**: each annual report must contain management's report on its responsibility for ICFR and an assessment of its effectiveness at fiscal year-end [S2].
- **404(b)**: the external auditor must attest to and report on management's assessment under PCAOB standards; emerging growth companies are excluded [S2].
- **404(c)**: the 404(b) auditor attestation does not apply to issuers that are neither large accelerated nor accelerated filers [S2].

Rule 13a-15(c) requires management to evaluate ICFR using a "suitable, recognized control framework" set by a body that followed due process [S4]. In practice this is usually COSO's 2013 Internal Control - Integrated Framework (the rule does not name it). Rule 13a-15(f) defines ICFR to include policies that provide reasonable assurance about preventing or timely detecting unauthorised acquisition, use or disposition of assets that could materially affect the financial statements [S4].

## IT general controls (ITGCs)

COSO 2013 Principle 11 states that an organisation "selects and develops general control activities over technology" to support its objectives [S6]. Its points of focus cover technology infrastructure, **security management** processes, and technology acquisition, development and maintenance [S6] [S7]. (Detailed COSO wording on access restriction was not retrieved from a primary source; see open questions.)

How this connects to GenAI: ITGC testing in SOX programmes normally focuses on access to, and changes in, financial systems (ERP, consolidation, reporting tools). Exfiltration of financial data to an external chatbot is not, by itself, an ICFR failure unless it affects the integrity of financial reporting. It can, however:

- show weak access and data-handling controls over financial data, which auditors may consider in their ITGC assessment;
- expose material non-public information (pre-release results, M&A, guidance), which raises securities-law and insider-trading risk outside SOX itself;
- create questions in the Section 302 certification about whether controls ensure material information is handled properly.

## SEC cybersecurity disclosure rules (2023)

On 26 July 2023 the SEC adopted rules requiring [S5]:

- **Form 8-K Item 1.05**: disclosure of a material cybersecurity incident generally within **four business days** after the company determines it is material, with a limited delay if the US Attorney General finds disclosure poses a substantial risk to national security or public safety;
- **Regulation S-K Item 106** in the annual 10-K: processes for assessing, identifying and managing material cybersecurity risks, the board's oversight and management's role and expertise;
- Comparable Form 6-K and 20-F disclosures for foreign private issuers.

Annual disclosures applied to fiscal years ending on or after 15 December 2023; 8-K incident disclosure began 18 December 2023 for most registrants, with 180 more days for smaller reporting companies [S5]. A large leak of confidential data into third-party AI services could, depending on facts, be a cybersecurity incident that must be assessed for materiality, and GenAI governance is increasingly described within Item 106 risk management disclosures (the latter is an observation, not a rule).

## Penalties

Under Section 906, an officer who certifies a periodic report knowing it does not comply faces fines up to **$1 million** and up to **10 years'** imprisonment; for *willful* false certification, up to **$5 million** and **20 years** [S3]. SEC civil enforcement and PCAOB inspection findings are additional exposure.

## Regulator commentary on GenAI

- **PCAOB staff spotlight (22 July 2024)**: from outreach to firms and companies, staff observed GenAI use in audits mainly for administrative and research tasks, preparers exploring it in financial reporting at an early stage, and a common view that humans remain essential to review GenAI output [S8]. The spotlight states staff views, not Board rules [S8].
- **SEC "AI-washing" actions (18 March 2024)**: the SEC settled charges against two investment advisers, Delphia ($225,000) and Global Predictions ($175,000), for false statements about their use of AI [S9]. These concern marketing claims, not data loss, but show the SEC scrutinises statements about AI capabilities and controls.

## What this means for a GenAI DLP requirement

For a US-listed customer, SOX-derived requirements are best framed as **control evidence** rather than a specific technical mandate:

1. **Classify financial-reporting data** (unreleased results, journal entries, board materials, forecasts, M&A documents) and block or restrict its upload to unsanctioned GenAI apps.
2. **Role-based policy** so finance users who handle such data face stricter GenAI controls, supporting the security-management point of focus under COSO Principle 11 [S6].
3. **Auditable logs** of policy, policy changes and enforcement events that internal audit can sample (change management and access review are standard ITGC tests).
4. **Incident-to-materiality workflow**: DLP incidents involving large volumes of confidential data feed the 8-K Item 1.05 materiality assessment [S5].
5. **Governance narrative** for Item 106: documented GenAI acceptable-use policy and technical enforcement.

## Palo Alto Networks mapping (vendor claims, not certifications)

Enterprise DLP includes a predefined **SOX** data profile that detects invoices, personal finance and financial accounting content, and a **Corporate Financial Docs** profile for financial accounting and generic financial information [S10]. These detect document types; they do not, on their own, constitute a SOX control or make a deployment "SOX compliant".

## Open questions / not verified

- PCAOB AS 2201 text on IT controls could not be retrieved (pcaobus.org returned HTTP 403); the ITGC discussion relies on COSO Principle 11 as described by the AICPA's Journal of Accountancy.
- No SEC or PCAOB statement specifically on employees pasting financial data into public GenAI tools was found.
- No public example was found of a company disclosing an 8-K Item 1.05 incident caused by GenAI data leakage.
- The 2014 Journal of Accountancy article notes its content may be out of date; the COSO 2013 framework itself was not read.
