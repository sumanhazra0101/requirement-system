---
doc_id: compliance-palo-alto-positioning
title: "How Palo Alto Networks positions its products against data-protection and AI regulations, and its own certifications"
collection: compliance
summary: "Palo Alto Networks positions Enterprise DLP, AI Access Security, Prisma Access/Prisma SASE and Prisma AIRS as tools that help customers meet regulatory requirements, mostly through predefined detection profiles (GDPR, HIPAA, GLBA, SOX, PII, PHI and others) and framework mappings (OWASP LLM Top 10, NIST AI 600-1). Separately, the company holds its own attestations listed in its Trust Center, including SOC 2+, ISO 27000-series and ISO 42001 listings, FedRAMP High for Prisma SASE, DoD IL5, C5, IRAP, ISMAP and PCI DSS. Vendor claims that a product 'helps with' a regulation are not certifications of a customer's compliance."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Trust Center - Compliance", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/compliance", date: "accessed 2026-11-29"}
  - {id: S2, title: "Trust Center - ISO 27000 series", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/iso-27000-series", date: "accessed 2026-11-29"}
  - {id: S3, title: "Trust Center - SOC 2+", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/soc", date: "accessed 2026-11-29"}
  - {id: S4, title: "Prisma SASE Achieves FedRAMP High Authorization", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/sase/prisma-sase-achieves-fedramp-high-authorization/", date: "2024-12-19"}
  - {id: S5, title: "FedRAMP Marketplace - Palo Alto Networks GCS-HIGH (FR2317253567)", publisher: "FedRAMP (GSA)", url: "https://www.fedramp.gov/marketplace/products/FR2317253567/", date: "accessed 2026-11-29"}
  - {id: S6, title: "Prisma Access FedRAMP Requirements", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/prisma-access/administration/prisma-access-in-a-fedramp-environment/prisma-access-fedramp-requirements.html", date: "accessed 2026-11-29"}
  - {id: S7, title: "Trust Center - Regulatory Compliance", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices/trust-center/regulatory-compliance", date: "accessed 2026-11-29"}
  - {id: S8, title: "Legal Notices (agreements and addenda)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/legal-notices", date: "accessed 2026-11-29"}
  - {id: S9, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
  - {id: S10, title: "Palo Alto Networks Launches An All-Inclusive DLP Solution for Enterprises", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/network-security/palo-alto-networks-launches-enterprise-dlp", date: "2020-11-10"}
  - {id: S11, title: "Enterprise, Email and Endpoint DLP Privacy Datasheet", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/dlp-privacy-datasheet", date: "2026-03-17"}
  - {id: S12, title: "AI Access Security product page", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/ai-access-security", date: "accessed 2026-11-29"}
  - {id: S13, title: "Complying with OWASP Top 10 for LLM Applications and NIST AI 600-1", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/prisma-cloud/ai-application-security-owasp-llm-nist", date: "2024-12-04"}
  - {id: S14, title: "Solving the AI Black Box Problem with Prisma AIRS 2.0", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/11/ai-black-box-problem-prisma-airs-2-0/", date: "2025-11"}
  - {id: S15, title: "Palo Alto Networks Joins EU AI Pact for a Secure Digital Future", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2024/10/joins-eu-ai-pact-for-a-secure-digital-future/", date: "2024-10-08"}
  - {id: S16, title: "Prisma Access Data Privacy: A Solution for Works Councils", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/sase/prisma-access-data-privacy-a-solution-for-works-councils/", date: "2024-02-16"}
  - {id: S17, title: "Palo Alto Networks Achieves Global CBPR and PRP Certifications", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2026/07/palo-alto-networks-achieves-global-cbpr-and-prp-certifications/", date: "2026-07-28"}
  - {id: S18, title: "Palo Alto Networks Sub-Processor List", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/palo-alto-networks-sub-processor-list", date: "2026-04-16"}
---

# How Palo Alto Networks positions its products against data-protection and AI regulations

This document separates two things that are easy to conflate in a requirement analysis:

1. **Palo Alto Networks' own attestations**: independent audits or government authorisations of *Palo Alto Networks' services and controls* (SOC 2+, ISO, FedRAMP and so on). These help a customer approve Palo Alto Networks as a vendor or processor.
2. **Product positioning**: Palo Alto Networks' claims that a product *helps customers* meet a regulation. These are marketing and documentation statements; **no product makes a customer compliant**, and none of the regulations in this collection certifies security products.

## Part 1: Palo Alto Networks' own certifications and attestations

### Trust Center listing

As of 29 November 2026 the Trust Center compliance page listed 31 certifications, attestations and programmes, generally **without naming the products in scope** [S1]:

| Category | Items listed [S1] |
|---|---|
| Security and cloud attestations | SOC 2+, ISO certifications, PCI DSS, Germany C5, ISMAP (Japan), IRAP (Australia), FedRAMP, StateRAMP, CSA STAR, CIS Controls accreditation, TISAX, NCSC CIR Enhanced Level assured service provider (UK), ACN (Italy), NCSC Cloud Security Principles (UK), UK Software Security Code of Practice |
| Government and regional | Common Criteria, FIPS 140, DODIN APL, CSfC (NSA), USGv6, PBMM (Canada), ENS High (Spain), ANSSI CSPN (France), Cyber Essentials Plus (UK), Telecom Security Act Code of Practice (UK), JC-STAR Level 1 (Japan) |
| Privacy and other | Global Cross-Border Privacy Rules (CBPR), Global Privacy Recognition for Processors (PRP), NEBS, VPAT Section 508, worldwide product compliance documentation |

### ISO 27000 series and ISO 42001

The ISO page lists ISO 27001, 27017, 27018, 27032, 27701, 42001 (AI management system) and 22301 (business continuity), without stating products in scope or certificate dates [S2]. The page describes each standard in general terms; certificate scope and status should be confirmed from the certificates or Statement of Applicability, which are available on request [S2].

### SOC 2+

Palo Alto Networks describes its SOC 2+ report as covering security, availability, processing integrity, confidentiality and privacy, with an expanded control set that includes **alignment with the HIPAA Security Rule** and mappings of product controls to key controls for **GDPR, PCI DSS** and the UK NCSC Cloud Security Principles [S3]. The report is requested through trust.paloaltonetworks.com [S3]. Products in scope and the report type (Type I or II) are not stated publicly [S3].

### FedRAMP and US government

- **Prisma SASE (Prisma Access, Prisma SD-WAN, ADEM) achieved FedRAMP High** authorisation, announced 19 December 2024 [S4]. The same post says the company holds FedRAMP High, FedRAMP Moderate and **DoD Impact Level 5** authorisations [S4].
- The FedRAMP Marketplace lists a Palo Alto Networks offering "GCS-HIGH" (package FR2317253567) as FedRAMP certified at High since 9 December 2024 [S5]. The marketplace entry does not describe which products it covers [S5].
- Product documentation lists Prisma Access FedRAMP Moderate releases (5.2.2, 6.0.1, 6.1.1) and a FedRAMP High release (6.0.1, December 2025). In the FedRAMP High environment, "DLP in-line" and "SaaS in-line" appear in the supported cloud-delivered security services list; **AI Access Security is not mentioned** in that list [S6].

### Privacy programme

- Palo Alto Networks announced **Global CBPR (controller) and PRP (processor) certifications** on 28 July 2026 [S17].
- It publishes a Customer Data Processing Addendum and a Customer Information Security Measures document [S8], and a sub-processor list (dated 16 April 2026) [S18].
- The public legal-notices page lists an **EU Data Act Addendum** but **no Business Associate Agreement** (checked 29 November 2026) [S8].

### Regulatory whitepapers

The Trust Center "Regulatory Compliance" page offers whitepapers on **DORA** (with a product mapping), the **EU Data Act** and **NIS2**. It lists none for GDPR, HIPAA, PCI DSS, the EU AI Act or India's DPDP Act [S7].

## Part 2: Product positioning by regulation

### Detection content: predefined Enterprise DLP data profiles

Enterprise DLP ships 24 predefined data profiles combining data patterns (regex, checksums, keywords and ML) with match criteria [S9]. Those named after regulations or regulated data are:

| Profile | What it detects (per docs) [S9] | Regime it is positioned against |
|---|---|---|
| GDPR | Driver's licence, tax ID, national ID, passport numbers | EU GDPR |
| HIPAA | US national ID/SSN, US name, date of birth, medical conditions, US address, disability and lifestyle terms | US HIPAA |
| Personal Health Information (PHI); Healthcare | ICD-9/ICD-10, NPI, CLIA, DEA numbers and healthcare documents | HIPAA and health privacy |
| GLBA | Card numbers, magnetic stripe data, US TIN, national ID, SSN | US Gramm-Leach-Bliley Act |
| Bulk CCN; Financial Information | More than 100 card numbers; bank statements, routing numbers, card numbers | PCI DSS (no profile is named "PCI") |
| SOX; Corporate Financial Docs | Invoices, personal finance and financial accounting content | US Sarbanes-Oxley |
| CCPA, PIPEDA, PHIPA, POPIA, UK PIOCP, Australian Privacy Act 1988 | Regional identifier sets | California, Canada, Ontario, South Africa, UK, Australia |
| PII; PII - Basic; Secrets and Credentials; Intellectual Property; Legal | General PII, credentials and keys, source code, legal and M&A documents | Cross-regime |

Several of these profiles are labelled in the docs as "Predefined Prisma Browser Data Profile" [S9]. No India-specific profile (Aadhaar, PAN) appears in the list [S9].

When Enterprise DLP launched (10 November 2020), Palo Alto Networks said it helps enterprises meet data security requirements for **GDPR, PCI DSS, HIPAA and CCPA** [S10].

### AI Access Security (GenAI app control)

The product page says AI Access Security covers 4,000+ GenAI applications with 80+ GenAI-specific attributes and 300+ ML data classifiers; classifies apps as sanctioned, tolerated or unsanctioned; and scans prompts and attachments before they reach external AI models, blocking sensitive data such as PII, proprietary code and credentials [S12]. Its only compliance statement is generic: inline data detection "ensures regulatory compliance" [S12]. **No specific regulation is named** [S12].

### Prisma AIRS and AI security posture

- A December 2024 blog claims Prisma Cloud and other Palo Alto Networks cloud security solutions "cover controls required" by the OWASP Top 10 for LLM Applications and **NIST AI 600-1**, with example guardrails mapped to both [S13].
- Palo Alto Networks says Prisma AIRS red-teaming findings map to **NIST AI RMF**, OWASP and MITRE, to support auditable compliance [S14].

### EU AI Act

Palo Alto Networks signed the voluntary **EU AI Pact** (blog dated 8 October 2024), committing to an internal AI governance strategy, mapping its own high-risk AI systems and staff AI literacy [S15]. It made **no product-level AI Act compliance claim** [S15], and no product-to-AI-Act mapping was found.

### GDPR and works councils

Palo Alto Networks markets Prisma Access to European works councils on the basis of per-tenant log separation, in-country and in-region log storage, dedicated per-tenant processing nodes, and role-based admin access, but the post makes **no explicit GDPR claim** [S16].

### Data handling by the DLP service itself

The DLP privacy datasheet (17 March 2026) is the key document for a customer's own DPIA or HIPAA/PCI scoping of the security tool [S11]:

- DLP is hosted on **AWS and GCP** in the USA, Canada, Germany, UK, Singapore, **India**, Australia, Japan, France, Brazil and Switzerland, with MongoDB Atlas (USA, Germany, Singapore) for configuration; data is processed where latency to the user is lowest, and result logs (not snippets) are consolidated in the region chosen at onboarding.
- **Retention**: snippets and logs for Prisma Access, NGFW and Prisma Cloud Data Security channels for 90 days; SaaS Security (API) snippets for 12 months; extracted inspection text 24 hours; data deleted 90 days after licence expiry. Customers can disable snippets entirely.
- Personal data in DLP is accessible to Palo Alto Networks support, product development and threat research teams, with access recorded and audited.
- Cross-border transfers rely on EU Standard Contractual Clauses or other legally binding instruments.

## Summary matrix (for retrieval)

| Regime | Own attestation relevant to vendor approval | Product positioning (vendor claim) | Gaps found |
|---|---|---|---|
| GDPR | SOC 2+ maps controls to GDPR [S3]; ISO 27701 listed [S2]; DPA, SCCs [S8] [S11]; CBPR/PRP [S17] | GDPR and PII DLP profiles [S9]; launch claim [S10] | No GDPR whitepaper [S7] |
| HIPAA | SOC 2+ aligned with HIPAA Security Rule [S3] | HIPAA, PHI and Healthcare profiles [S9] | BAA not listed publicly [S8] |
| PCI DSS | PCI DSS listed [S1]; SOC 2+ mapping [S3] | Bulk CCN, Financial Information profiles [S9] | Scope of PCI attestation unknown |
| SOX | (customer ICFR matter; vendor SOC reports support it) [S3] | SOX and Corporate Financial Docs profiles [S9] | None specific |
| EU AI Act | EU AI Pact signatory [S15]; ISO 42001 listed [S2] | None found | No AI Act mapping |
| NIST AI RMF | ISO 42001 listed [S2] | AI 600-1 / OWASP mapping claims [S13] [S14] | No action-level crosswalk |
| India DPDP | India hosting region for DLP [S11] | None found | No DPDP material or India profile [S7] [S9] |
| US public sector | FedRAMP High (Prisma SASE), Moderate, DoD IL5 [S4] [S5] [S6] | | AI Access Security not listed for FedRAMP High [S6] |

## What this means for a GenAI DLP requirement

When an agent drafts GenAI DLP requirements it should:

- cite **regulations** as the source of a requirement, and **Palo Alto Networks capabilities** as candidate solutions, never the reverse;
- treat predefined profiles as starting points that need tuning, not as compliance evidence;
- request the SOC 2+ report, ISO certificates/SoA and DLP privacy datasheet for vendor due diligence;
- check environment availability (e.g. FedRAMP High) for each product needed, since not all services appear in every authorised environment [S6];
- ask about a BAA explicitly for healthcare customers.

## Open questions / not verified

- Product scope of each Trust Center attestation (SOC 2+, ISO, C5, IRAP, ISMAP, PCI DSS) is not public; obtain reports.
- Whether every ISO standard on the ISO page is a held certification or only described was not confirmed [S2].
- Whether Palo Alto Networks signs HIPAA BAAs, and for which services, was not verified.
- Whether AI Access Security is available in FedRAMP environments was not confirmed.
- Exact FedRAMP High scope of Prisma Access versus Prisma SD-WAN: the December 2024 post explicitly names Prisma SD-WAN; docs list a Prisma Access FedRAMP High release dated December 2025 [S4] [S6]. These may describe different milestones.
