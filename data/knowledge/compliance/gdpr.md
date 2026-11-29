---
doc_id: compliance-gdpr
title: "GDPR: requirements bearing on DLP and employee use of public GenAI tools"
collection: compliance
summary: "The EU General Data Protection Regulation (Regulation (EU) 2016/679) governs any processing of personal data by organisations in the EU or targeting EU residents, including employees pasting personal data into public GenAI tools. The articles most relevant to a GenAI DLP requirement are the principles (Art 5), data protection by design (Art 25), processor contracts (Art 28), security (Art 32), breach notification (Arts 33-34), DPIAs (Art 35) and international transfers (Arts 44-49)."
as_of: 2026-11-09
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Regulation (EU) 2016/679 (General Data Protection Regulation), official text", publisher: "EUR-Lex / Publications Office of the EU", url: "https://eur-lex.europa.eu/eli/reg/2016/679/oj", date: "2016-04-27"}
  - {id: S2, title: "Art. 83 GDPR - General conditions for imposing administrative fines", publisher: "gdpr-info.eu (consolidated text reproduction)", url: "https://gdpr-info.eu/art-83-gdpr/", date: "2016-04-27"}
  - {id: S3, title: "Art. 32 GDPR - Security of processing", publisher: "gdpr-info.eu", url: "https://gdpr-info.eu/art-32-gdpr/", date: "2016-04-27"}
  - {id: S4, title: "Art. 35 GDPR - Data protection impact assessment", publisher: "gdpr-info.eu", url: "https://gdpr-info.eu/art-35-gdpr/", date: "2016-04-27"}
  - {id: S5, title: "Art. 28 GDPR - Processor", publisher: "gdpr-info.eu", url: "https://gdpr-info.eu/art-28-gdpr/", date: "2016-04-27"}
  - {id: S6, title: "Art. 33 GDPR - Notification of a personal data breach to the supervisory authority", publisher: "gdpr-info.eu", url: "https://gdpr-info.eu/art-33-gdpr/", date: "2016-04-27"}
  - {id: S7, title: "Opinion 28/2024 on certain data protection aspects related to the processing of personal data in the context of AI models", publisher: "European Data Protection Board", url: "https://edpb.europa.eu/system/files/2024-12/edpb_opinion_202428_ai-models_en.pdf", date: "2024-12-17"}
  - {id: S8, title: "Checklist for the use of LLM-based chatbots", publisher: "Hamburg Commissioner for Data Protection and Freedom of Information (HmbBfDI)", url: "https://datenschutz-hamburg.de/fileadmin/user_upload/HmbBfDI/Datenschutz/Informationen/20231113_Checklist_LLM_Chatbots_EN.pdf", date: "2023-11-13"}
  - {id: S9, title: "EDPS unveils revised Guidance on Generative AI (Orientations v2)", publisher: "European Data Protection Supervisor", url: "https://www.edps.europa.eu/press-publications/press-news/press-releases/2025/edps-unveils-revised-guidance-generative-ai-strengthening-data-protection-rapidly-changing-digital-era_en", date: "2025-10-28"}
  - {id: S10, title: "Italy's privacy watchdog fines OpenAI 15 million after probe into ChatGPT data collection", publisher: "Euronews", url: "https://www.euronews.com/2024/12/20/italys-privacy-watchdog-fines-openai-15-million-after-probe-into-chatgpt-data-collection", date: "2024-12-20"}
  - {id: S11, title: "OpenAI prevails in landmark Italian AI and GDPR enforcement case", publisher: "Wilson Sonsini", url: "https://www.wsgr.com/en/insights/openai-prevails-in-landmark-italian-ai-and-gdpr-enforcement-case.html", date: "2026-03"}
  - {id: S12, title: "EU General Court upholds the EU-US Data Privacy Framework (Latombe v Commission, T-553/23)", publisher: "Skadden", url: "https://www.skadden.com/insights/publications/2025/09/eu-court-upholds-eu-us-data-flows", date: "2025-09"}
  - {id: S13, title: "EU Digital Omnibus: European Council adopts its position", publisher: "Addleshaw Goddard", url: "https://www.addleshawgoddard.com/en/insights/insights-briefings/2026/data-protection/eu-digital-omnibus-european-council-adopts-its-position/", date: "2026"}
  - {id: S14, title: "Digital rulebook: simplification of EU data protection and cyber rules", publisher: "Lewis Silkin", url: "https://www.lewissilkin.com/insights/2026/11/09/digital-rulebook-simplification-of-eu-data-protection-and-cyber-rules-102o7e4", date: "2026-11-09"}
  - {id: S15, title: "Predefined Data Profiles (Enterprise DLP)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/data-patterns-and-data-filtering-profiles/predefined-data-profiles", date: "accessed 2026-11-29"}
  - {id: S16, title: "Enterprise, Email and Endpoint DLP Privacy Datasheet", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/resources/datasheets/dlp-privacy-datasheet", date: "2026-03-17"}
---

# GDPR: requirements bearing on DLP and employee use of public GenAI tools

*Informational summary for requirement analysis; not legal advice.*

## Instrument and scope

The General Data Protection Regulation is Regulation (EU) 2016/679 of 27 April 2016, applicable since 25 May 2018 [S1]. It applies to controllers and processors established in the EU, and to non-EU organisations that offer goods or services to, or monitor the behaviour of, people in the EU [S1]. "Personal data" is any information relating to an identified or identifiable natural person, so customer records, HR files, support tickets and free-text notes that name or identify people are all in scope [S1].

For a GenAI DLP case, the key fact is that when an employee pastes personal data into a public chatbot, the employer (as controller) is disclosing that data to a third party, often outside the EU. That single action can touch purpose limitation, legal basis, processor contracting, security, transfer rules and breach notification at once.

## Articles most relevant to a GenAI DLP requirement

| Article | What it requires | Why it matters for GenAI prompts and uploads |
|---|---|---|
| Art 5 (principles) | Lawfulness, fairness and transparency; purpose limitation; data minimisation; accuracy; storage limitation; integrity and confidentiality; accountability [S1] | Sending a customer file to a chatbot for "summarisation" is a new purpose and usually discloses more data than needed. The controller must be able to *demonstrate* compliance (accountability). |
| Art 6 / Art 9 | A legal basis for each processing; special-category data (health, biometrics, etc.) is prohibited unless an Art 9(2) condition applies [S1] | Health, union, ethnicity or biometric data in a prompt raises the bar sharply. |
| Art 25 (by design and by default) | Technical and organisational measures built into processing, with only necessary data processed by default [S1] | Supports preventive controls (block, redact, coach) rather than after-the-fact review. |
| Art 28 (processors) | Use only processors with "sufficient guarantees"; a binding contract covering instructions, confidentiality, Art 32 security, sub-processors, assistance, deletion/return and audits [S5] | A consumer GenAI account normally has no Art 28 contract with the employer; an enterprise tier with a data processing agreement may. This is the legal basis for the "sanctioned vs unsanctioned app" distinction. |
| Art 32 (security) | Measures "appropriate to the risk", e.g. pseudonymisation and encryption, ongoing confidentiality, restore capability, and regular testing; staff may process data only on the controller's instructions (Art 32(4)) [S3] | DLP inspection of prompts and uploads is a typical Art 32 confidentiality measure; Art 32(4) supports acceptable-use rules for staff. |
| Art 33 / 34 (breaches) | Notify the supervisory authority without undue delay and, where feasible, within 72 hours, unless the breach is unlikely to result in risk; document every breach; inform data subjects when risk is high [S6] [S1] | An unauthorised disclosure of personal data to a GenAI provider can be a "personal data breach". Logs of what was sent, by whom and when are needed to assess and document it. |
| Art 35 (DPIA) | A DPIA before processing likely to cause high risk, with "new technologies" called out; minimum contents include necessity, proportionality, risks and mitigations [S4] | Rolling out GenAI tools, and also rolling out content-inspecting DLP on employees, may each need a DPIA. |
| Arts 44-49 (transfers) | Transfers outside the EEA only under adequacy, appropriate safeguards (e.g. SCCs) or narrow derogations [S1] | Most public GenAI services process data in the US or globally. |

## Penalties

Article 83 sets two tiers. Breaches of controller and processor obligations, including Articles 25-39 (so Arts 25, 28, 32, 33, 34 and 35), can draw up to EUR 10 million or 2% of total worldwide annual turnover, whichever is higher [S2]. Breaches of the basic principles and legal bases (Arts 5, 6, 7, 9), data subject rights (Arts 12-22) and transfer rules (Arts 44-49) can draw up to EUR 20 million or 4%, whichever is higher [S2].

## Regulator positions on generative AI

- **EDPB Opinion 28/2024 (17 December 2024).** Requested by the Irish DPC, it addresses AI *models*: whether a model trained on personal data can be considered anonymous (case by case, with a high threshold), how legitimate interest under Art 6(1)(f) can be used for development and deployment (a three-step test of interest, necessity and balancing), and how unlawful processing during development can affect later deployment [S7]. It is aimed mainly at model developers, but it tells enterprises that personal data put into or memorised by models does not stop being a GDPR issue.
- **Hamburg DPA checklist for LLM chatbots (13 November 2023).** A non-binding checklist for employers. It calls for internal rules on when and for what employees may use chatbots, staff training, company-provided professional accounts rather than private ones, opting out of provider training on entered data, DPO involvement and a DPIA where appropriate, and humans making decisions with legal effect (Art 22) [S8]. This is the clearest regulator statement on employees using public GenAI chatbots.
- **EDPS Orientations on generative AI, version 2 (28 October 2025).** Written for EU institutions under Regulation 2018/1725, not the GDPR itself, but widely used as a reference. The revision adds a compliance checklist, clarifies controller and processor roles, and recommends risk assessment and DPIAs where processing is likely to be high-risk [S9].
- **Italian Garante v OpenAI.** On 20 December 2024 the Garante fined OpenAI EUR 15 million, citing processing of personal data to train ChatGPT without an adequate legal basis, transparency failures, and failure to notify a March 2023 breach [S10]. On 18 March 2026 the Court of Rome annulled the decision on a jurisdictional ground (the case should have gone to the Irish lead authority after OpenAI's EU establishment), without ruling on the substance [S11]. The episode shows that enforcement against GenAI *providers* is unsettled; it does not lessen the obligations on enterprises that send data to them.

## International transfers to GenAI providers

Transfers to US providers certified under the EU-US Data Privacy Framework can rely on the Commission's July 2023 adequacy decision. On 3 September 2025 the EU General Court dismissed the Latombe annulment action (T-553/23) and upheld that decision; an appeal to the Court of Justice remained possible [S12]. For providers not certified, or in other third countries, the controller needs SCCs or another Art 46 safeguard plus a transfer assessment [S1].

## Pending change: the Digital Omnibus

The European Commission proposed a "Digital Omnibus" on 19 November 2025, which included amendments to the GDPR, among them a narrower definition of personal data [S13]. The Council's negotiating position rejected the definition change and instead proposed a new Article 25a on when pseudonymised data is personal data [S13]. As of a 9 November 2026 briefing, the Council was waiting for the European Parliament to adopt its position before trilogues [S14]. **No GDPR amendment from this package is in force as of the retrieval date.** (The separate AI Act omnibus is in force; see `compliance-eu-ai-act`.)

## What this means for a GenAI DLP requirement

A GenAI DLP requirement derived from GDPR would typically include:

1. **Discovery of GenAI use**: an inventory of which GenAI apps employees use, so the controller knows where personal data may be going (accountability, Art 5(2); records of processing, Art 30) [S1].
2. **Sanctioned-app policy tied to contracts**: allow only GenAI services covered by an Art 28 data processing agreement and a valid transfer mechanism; block or restrict consumer tiers [S5] [S8].
3. **Inline inspection of prompts and file uploads** for personal data, with special-category data handled more strictly, and actions such as block, redact or warn (Arts 25 and 32) [S3].
4. **Evidence and logging** sufficient to decide within 72 hours whether a disclosure is a notifiable breach (Art 33(5)) [S6], but minimised, because DLP logs and "snippets" are themselves personal data.
5. **A DPIA and worker-representation check** for the DLP monitoring itself, since content inspection of employee traffic is processing of employee personal data [S4].
6. **Data residency of the security tool**: where the DLP service processes and stores matched content.

## Palo Alto Networks mapping (vendor claims, not certifications)

- Enterprise DLP ships a predefined **"GDPR" data profile** that detects driver's licence, tax ID, national ID and passport numbers, plus general **PII** profiles; profiles can be cloned and edited [S15]. These are pattern sets, not a GDPR compliance determination; detecting health data or free-text personal information depends on other profiles and ML classifiers.
- The DLP privacy datasheet (17 March 2026) states that DLP is hosted on AWS and GCP in locations including Germany, France, Switzerland and the UK, and processes data in the location with lowest latency to the user. Result logs (not snippets) are consolidated in the region the customer chooses at onboarding. Cross-border transfers rely on EU SCCs or other legally binding instruments [S16].
- Per the same datasheet, snippets and logs for Prisma Access and NGFW channels are kept for 90 days, extracted text for inspection for 24 hours, and customers can turn snippets off entirely, which helps with data minimisation [S16].

See `compliance-palo-alto-positioning` for the company's certifications and attestations.

## Open questions / not verified

- The official EUR-Lex text could not be machine-read during research; article content was checked against the gdpr-info.eu reproduction, which is unofficial.
- Whether the Garante appealed the March 2026 Court of Rome ruling was not confirmed. Sources also give two different judgment numbers.
- Whether a further appeal of the Latombe judgment to the CJEU is pending was not confirmed.
- The European Parliament's position on the GDPR parts of the Digital Omnibus, and any trilogue outcome, were not found as of November 2026.
- No EDPB guideline specifically on *employee* use of public chatbots was found; the Hamburg checklist is a single-authority, non-binding document.
