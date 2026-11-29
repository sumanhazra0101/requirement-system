---
doc_id: compliance-dora
title: "DORA (Regulation (EU) 2022/2554): ICT protection, third-party risk and contract terms that apply to a DLP or inspection service"
collection: compliance
summary: "The Digital Operational Resilience Act applies from 17 January 2025 to EU banks, investment firms, insurers and other financial entities. Art 9 requires ICT security tools and policies that protect the confidentiality and integrity of data at rest, in use and in transit. Art 28 makes the financial entity fully responsible for ICT third-party risk and requires a register of information on every ICT contract. Art 30 lists mandatory contract terms, including the regions or countries where data is processed and stored. A cloud DLP or traffic-inspection service is an ICT service under DORA, so both the control it provides and the provider itself are in scope."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Regulation (EU) 2022/2554 on digital operational resilience for the financial sector (DORA), official text, OJ L 333, 27.12.2022", publisher: "Publications Office of the EU", url: "http://publications.europa.eu/resource/celex/32022R2554", date: "2022-12-14"}
  - {id: S2, title: "Commission Implementing Regulation (EU) 2024/2956 laying down ITS on the standard templates for the register of information", publisher: "Publications Office of the EU", url: "http://publications.europa.eu/resource/celex/32024R2956", date: "2024-11-29"}
  - {id: S3, title: "ESAs announce timeline to collect information for the designation of critical ICT third-party service providers", publisher: "European Supervisory Authorities (EBA, EIOPA, ESMA), via EIOPA", url: "https://www.eiopa.europa.eu/esas-announce-timeline-collect-information-designation-critical-ict-third-party-service-providers-2024-11-15_en", date: "2024-11-15"}
  - {id: S4, title: "Digital Operational Resilience Act (DORA)", publisher: "European Securities and Markets Authority", url: "https://www.esma.europa.eu/digital-operational-resilience-act-dora", date: "accessed 2026-11-29"}
  - {id: S5, title: "Enterprise, Email and Endpoint DLP Privacy Datasheet", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/dlp-privacy-datasheet", date: "2026-03-17"}
---

# DORA: ICT protection, third-party risk and contract terms for a DLP or inspection service

*Informational summary for requirement analysis; not legal advice.*

## Instrument, scope and dates

The Digital Operational Resilience Act is Regulation (EU) 2022/2554 of 14 December 2022, published in the Official Journal on 27 December 2022 [S1]. It entered into force on 16 January 2023 and "shall apply from 17 January 2025" (Art 64) [S1][S4]. As a regulation it applies directly in every Member State, without national transposition.

Art 2(1) lists who is covered. The "financial entities" (points (a) to (t)) include credit institutions, payment and e-money institutions, investment firms, crypto-asset service providers, central securities depositories, central counterparties, trading venues, fund managers, insurance and reinsurance undertakings, insurance intermediaries, occupational pension institutions and credit rating agencies [S1]. Point (u) adds ICT third-party service providers, which DORA reaches through the oversight framework for critical providers [S1].

Two definitions matter for security tooling. "ICT services" are "digital and data services provided through ICT systems to one or more internal or external users on an ongoing basis" (Art 3(21)). An "ICT third-party service provider" is "an undertaking providing ICT services" (Art 3(19)) [S1]. **Inference:** a cloud-delivered DLP, secure web gateway or SASE service that inspects a bank's traffic is an ICT service, and its vendor is an ICT third-party service provider.

## Article 9: protection and prevention

Art 9 is the core security-control article of DORA's ICT risk-management chapter [S1].

- **9(1):** financial entities must "continuously monitor and control the security and functioning of ICT systems and tools" and use appropriate ICT security tools, policies and procedures to minimise the impact of ICT risk [S1].
- **9(2):** they must design, procure and implement ICT security policies, procedures, protocols and tools that keep systems resilient and available, especially for critical or important functions, and "maintain high standards of availability, authenticity, integrity and confidentiality of data, whether at rest, in use or in transit" [S1].
- **9(3):** the ICT solutions and processes must, among other things:
  - (a) "ensure the security of the means of transfer of data";
  - (b) "minimise the risk of corruption or loss of data, unauthorised access and technical flaws that may hinder business activity";
  - (c) prevent lack of availability, impairment of authenticity and integrity, breaches of confidentiality and loss of data;
  - (d) protect data from data-management risks, "including poor administration, processing-related risks and human error" [S1].
- **9(4):** as part of the ICT risk-management framework, financial entities must:
  - (a) have a documented information security policy protecting the availability, authenticity, integrity and confidentiality of data and information assets, including customers' data where applicable;
  - (b) manage networks and infrastructure on a risk basis, with mechanisms to isolate affected assets during cyber-attacks;
  - (c) limit physical and logical access "to what is required for legitimate and approved functions", with policies on access rights;
  - (d) use strong authentication and protect cryptographic keys;
  - (e) document ICT change management so that changes are "recorded, tested, assessed, approved, implemented and verified";
  - (f) have "appropriate and comprehensive documented policies for patches and updates" [S1].

DORA does not name data loss prevention, GenAI or any product. **Inference:** an employee pasting customer data into a public chatbot is the kind of confidentiality breach, unauthorised access and human-error data-management risk that 9(2) and 9(3)(b)-(d) require the entity to minimise. Inline inspection of uploads and prompts is one way to evidence that control, alongside policy and training.

## Article 28: ICT third-party risk and the register of information

- **Full responsibility.** A financial entity that uses ICT third-party providers "remain[s] fully responsible" for complying with DORA and financial services law (28(1)(a)). Third-party risk is managed proportionately to the nature, scale, complexity and importance of the dependency (28(1)(b)) [S1].
- **Strategy.** Entities must adopt and regularly review a strategy on ICT third-party risk, including a policy on ICT services that support critical or important functions (28(2)) [S1].
- **Register of information.** Entities must keep a register of information on all contractual arrangements for ICT services, "at entity level, and at sub-consolidated and consolidated levels". The register must distinguish arrangements that support critical or important functions [S1]. At least yearly they report the number of new arrangements, the categories of provider, the contract types and the services and functions provided. They must make the full register available on request, and inform the competent authority in a timely manner about planned contracts for critical or important functions (28(3)) [S1].
- **Before contracting** (28(4)): assess whether the arrangement covers a critical or important function, the supervisory conditions, the risks (including concentration risk), due diligence on the provider and conflicts of interest [S1].
- **Security standards** (28(5)): contract only with providers that meet appropriate information security standards. For critical or important functions, the entity must take into account "the most up-to-date and highest quality information security standards" [S1].
- **Termination** (28(7)): contracts must be terminable for a significant breach by the provider, circumstances found through monitoring, evidenced weaknesses in the provider's ICT risk management or data protection, or where the authority can no longer supervise the entity effectively [S1].
- **Exit** (28(8)): for ICT services supporting critical or important functions, entities need documented, tested exit strategies and transition plans, so that they can leave without disrupting business or harming clients [S1].

The register templates are set by Commission Implementing Regulation (EU) 2024/2956 of 29 November 2024, published on 2 December 2024 [S2]. It requires the register at entity, sub-consolidated and consolidated level, covering all direct ICT services and the subcontractors that effectively underpin services for critical or important functions (Art 3) [S2]. Providers are identified by LEI or EUID (Art 3(5)), and the templates run from B_01.01 to B_07.01 plus B_99.01, covering the entity, contracts, providers, supply chain, functions and assessments (Art 5) [S2]. The supervisory authorities asked competent authorities to send them the registers by 30 April 2025, as input to designating critical ICT third-party providers [S3].

## Article 30: key contractual provisions

Art 30(1) requires the rights and obligations of the entity and the provider to be "set out in writing", in one written document available on paper or in another downloadable, durable and accessible format, including the service level agreements [S1].

Art 30(2) lists the minimum contents of **every** ICT services contract [S1]:

| Point | Required content |
|---|---|
| (a) | Clear description of all functions and ICT services, and whether subcontracting of a critical function is permitted and on what conditions |
| (b) | "the locations, namely the regions or countries, where the contracted or subcontracted functions and ICT services are to be provided and where data is to be processed, including the storage location", and advance notice from the provider before it changes those locations |
| (c) | Provisions on availability, authenticity, integrity and confidentiality of data, including personal data |
| (d) | Access, recovery and return of data "in an easily accessible format" on insolvency, resolution, discontinuation or termination |
| (e) | Service level descriptions, including updates and revisions |
| (f) | Assistance in ICT incidents "at no additional cost, or at a cost that is determined ex-ante" |
| (g) | Full cooperation with competent and resolution authorities |
| (h) | Termination rights and minimum notice periods |
| (i) | Conditions for the provider's participation in the entity's ICT security awareness and digital operational resilience training |

For ICT services that support **critical or important functions**, Art 30(3) adds: full service level descriptions with "precise quantitative and qualitative performance targets"; notice periods and reporting obligations; business contingency plans and security measures; participation in the entity's threat-led penetration testing (TLPT); "unrestricted rights of access, inspection and audit" for the entity and its authority; and exit strategies with a "mandatory adequate transition period" [S1]. Art 30(4) asks entities to consider standard contractual clauses [S1].

## What this means for a DLP or inspection service provider

**Inference** from the articles above, for a financial entity buying a cloud DLP, SWG or SASE service:

1. **The service is a third-party ICT arrangement.** It goes in the register of information (Art 28(3)) [S1][S2]. If the service sits inline in front of all user traffic, the entity may classify it as supporting a critical or important function, which brings in the Art 30(3) terms, including audit rights, TLPT participation and an exit plan.
2. **Processing locations must be in the contract.** Art 30(2)(b) needs the regions or countries where inspection happens and where matched content, snippets and logs are stored, plus advance notice of changes [S1]. A requirement should ask for these per channel (inline, API, endpoint, browser) and for subprocessors.
3. **Data handling terms.** Art 30(2)(c)-(d) means the contract must cover confidentiality of the inspected content and the return or deletion of logs and incident data at exit [S1].
4. **Exit and lock-in.** Art 28(8) exit plans should cover how DLP policies, data profiles and incident history are exported, and how protection continues during a transition [S1].
5. **The control itself.** The entity's Art 9 duty to protect data in transit and minimise unauthorised access and human-error loss is the regulatory driver for the DLP requirement; the provider is how the entity meets it, not who is responsible (Art 28(1)(a)) [S1].

## Palo Alto Networks data (vendor statement, not a DORA assessment)

Palo Alto Networks' DLP privacy datasheet (17 March 2026) states that DLP is hosted on AWS and GCP in locations including Germany, France, Switzerland and the UK, that data is processed in the location with the lowest latency to the user, and that result logs are consolidated in the region the customer chooses at onboarding [S5]. **Inference:** "lowest latency to the user" means the processing country can vary with where the user connects from, so an entity that must fix processing locations under Art 30(2)(b) should ask whether inspection can be pinned to named regions. See `compliance-palo-alto-positioning` and `products-enterprise-dlp`.

## Open questions / not verified

- EUR-Lex pages could not be machine-read during research (bot challenge). The text was read from the Publications Office's official copy of the same Official Journal text.
- National submission dates for the register of information (each competent authority sets its own) were not verified.
- Whether any DLP or SASE vendor has been designated a critical ICT third-party provider under DORA's oversight framework was not checked.
- The Regulatory Technical Standards on subcontracting and on the policy for ICT services supporting critical or important functions were not reviewed here.
- Whether Palo Alto Networks offers DORA-specific contract addenda was not found in public sources.
