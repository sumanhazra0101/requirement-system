---
doc_id: compliance-eu-ai-act
title: "EU AI Act: obligations, application timeline (as amended by the 2026 Digital Omnibus) and relevance to enterprise GenAI use"
collection: compliance
summary: "The EU AI Act (Regulation (EU) 2024/1689) entered into force on 1 August 2024 and applies in stages; prohibitions and the AI literacy duty have applied since 2 February 2025 and general-purpose AI model rules since 2 August 2025. The Digital Omnibus on AI (Regulation (EU) 2026/1744, in force 27 July 2026) postponed high-risk obligations to 2 December 2027 (Annex III) and 2 August 2028 (Annex I). For an enterprise whose employees use ChatGPT-style tools, the main direct duties are as a deployer: AI literacy, transparency in specific cases, and high-risk duties only if the use falls in a high-risk category."
as_of: 2026-10-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Regulation (EU) 2024/1689 (Artificial Intelligence Act), official text", publisher: "EUR-Lex / Publications Office of the EU", url: "https://eur-lex.europa.eu/eli/reg/2024/1689/oj", date: "2024-07-12"}
  - {id: S2, title: "Regulation (EU) 2026/1744 (Digital Omnibus on AI), official text", publisher: "EUR-Lex / Publications Office of the EU", url: "https://eur-lex.europa.eu/eli/reg/2026/1744/oj", date: "2026-07-24"}
  - {id: S3, title: "AI Act Implementation Timeline", publisher: "artificialintelligenceact.eu (Future of Life Institute)", url: "https://artificialintelligenceact.eu/implementation-timeline/", date: "accessed 2026-11-29"}
  - {id: S4, title: "Digital Omnibus Adopted: AI Act High-Risk Delayed to 2027", publisher: "aiacto.eu", url: "https://www.aiacto.eu/en/blog/digital-omnibus-ai-act-report-2027", date: "2026-10-01"}
  - {id: S5, title: "EU AI Omnibus enters into force, amending the AI Act", publisher: "White & Case", url: "https://www.whitecase.com/insight-alert/eu-ai-omnibus-enters-force-amending-ai-act", date: "2026-07"}
  - {id: S6, title: "EU legislators agree to delay for high-risk AI rules", publisher: "Hogan Lovells", url: "https://www.hoganlovells.com/en/publications/eu-legislators-agree-to-delay-for-highrisk-ai-rules", date: "2026-05"}
  - {id: S7, title: "AI Act Article 3 - Definitions", publisher: "artificialintelligenceact.eu", url: "https://artificialintelligenceact.eu/article/3/", date: "accessed 2026-11-29"}
  - {id: S8, title: "AI Act Article 4 - AI literacy (original and amended)", publisher: "artificialintelligenceact.eu", url: "https://artificialintelligenceact.eu/article/4/", date: "accessed 2026-11-29"}
  - {id: S9, title: "AI Act Article 26 - Obligations of deployers of high-risk AI systems", publisher: "artificialintelligenceact.eu", url: "https://artificialintelligenceact.eu/article/26/", date: "accessed 2026-11-29"}
  - {id: S10, title: "AI Act Article 50 - Transparency obligations", publisher: "artificialintelligenceact.eu", url: "https://artificialintelligenceact.eu/article/50/", date: "accessed 2026-11-29"}
  - {id: S11, title: "AI Act Article 99 - Penalties", publisher: "artificialintelligenceact.eu", url: "https://artificialintelligenceact.eu/article/99/", date: "accessed 2026-11-29"}
  - {id: S12, title: "EU AI Act: European Commission publishes General-Purpose AI Code of Practice", publisher: "Jones Day", url: "https://www.jonesday.com/en/insights/2025/08/eu-ai-act-european-commission-publishes-generalpurpose-ai-code-of-practice", date: "2025-08"}
  - {id: S13, title: "European Commission delays full implementation of AI Act to 2027", publisher: "Euronews", url: "https://www.euronews.com/2025/11/19/european-commission-delays-full-implementation-of-ai-act-to-2027", date: "2025-11-19"}
  - {id: S14, title: "Palo Alto Networks Joins EU AI Pact for a Secure Digital Future", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2024/10/joins-eu-ai-pact-for-a-secure-digital-future/", date: "2024-10-08"}
---

# EU AI Act: obligations, application timeline and relevance to enterprise GenAI use

*Informational summary for requirement analysis; not legal advice.*

## Instrument and who it applies to

The Artificial Intelligence Act is Regulation (EU) 2024/1689 [S1]. It entered into force on 1 August 2024, with almost all obligations applying later in stages [S3]. It was amended by the **Digital Omnibus on AI, Regulation (EU) 2026/1744**, published in the Official Journal on 24 July 2026 and in force from 27 July 2026 [S2] [S4] [S5].

It assigns duties by role [S7]:

- **Provider**: develops an AI system or general-purpose AI (GPAI) model, or has one developed, and places it on the market or puts it into service under its own name (e.g. OpenAI for ChatGPT).
- **Deployer**: any person or body using an AI system under its authority, except for personal non-professional use. **An enterprise whose staff use ChatGPT for work is a deployer of that system.**
- A **GPAI model** shows significant generality and can perform a wide range of distinct tasks; a **GPAI system** is an AI system based on such a model [S7].

The Act is risk-tiered: prohibited practices; high-risk systems (Annex I product-safety areas and Annex III use cases such as employment, credit scoring, essential services, education and law enforcement); transparency duties for certain systems; and separate rules for GPAI model providers.

## Application timeline (after the 2026 amendment)

| Date | What applies | Source |
|---|---|---|
| 1 Aug 2024 | Entry into force; no requirements yet apply | [S3] |
| 2 Feb 2025 | Prohibited practices (Art 5) and **AI literacy** (Art 4) | [S3] [S8] |
| 2 Aug 2025 | GPAI model obligations (Chapter V), governance, penalties regime; Member States to designate national authorities | [S3] |
| 10 Jul 2025 | Commission published the voluntary GPAI Code of Practice (transparency, copyright, safety and security) | [S12] |
| 2 Aug 2026 | Remainder of the Act applies unless stated otherwise, including Art 50 transparency duties for providers and deployers; Commission enforcement powers (fines) over GPAI providers begin | [S3] [S6] [S12] |
| 2 Dec 2026 | Art 50(2) machine-readable marking for systems placed on the market before 2 Aug 2026; new prohibitions on non-consensual intimate imagery and CSAM added by the omnibus | [S3] [S4] |
| 2 Aug 2027 | GPAI models placed on the market before 2 Aug 2025 must comply; national sandboxes operational | [S3] [S4] |
| **2 Dec 2027** | **High-risk obligations for Annex III systems** (was 2 Aug 2026) | [S3] [S4] [S5] |
| **2 Aug 2028** | **High-risk obligations for Annex I (product-embedded) systems** (was 2 Aug 2027) | [S3] [S4] [S5] |

### How the delay happened

The Commission proposed the Digital Omnibus on 19 November 2025, linking the delay to missing standards and guidance [S13]. Parliament and Council reached political agreement on 7 May 2026 [S6]. Parliament voted on 16 June 2026 and the Council adopted it on 29 June 2026; it was signed on 8 July 2026 [S4]. Earlier briefings that describe the delay as "proposed" or "provisional" are now out of date.

## Obligations most relevant to enterprise GenAI use

### AI literacy (Article 4), applies to every deployer

Originally, providers and deployers had to take measures to ensure "a sufficient level of AI literacy" of staff dealing with AI systems [S8]. The omnibus reworded this to an obligation to take measures to "support the development of AI literacy", with the Commission and Member States to support organisations, especially SMEs [S8] [S4]. The duty still applies from 2 February 2025 [S8]. For GenAI DLP, user coaching at the moment of a risky GenAI action is a practical literacy measure, though the Act does not prescribe any particular tool.

### Transparency (Article 50), from 2 August 2026

Provider duties include telling people they are interacting with AI and machine-readable marking of synthetic content [S10]. Deployer duties cover disclosure when using emotion recognition or biometric categorisation, disclosure of deepfakes, and disclosure of AI-generated text published to inform the public on matters of public interest unless it has had human editorial review [S10]. Routine internal use of a chatbot to draft or summarise does not by itself trigger these deployer duties.

### High-risk deployer duties (Article 26), from 2 December 2027 for Annex III

If an enterprise uses AI for an Annex III purpose, for example screening job candidates or assessing creditworthiness, deployer duties apply: follow the provider's instructions, assign competent human oversight, ensure input data under its control is relevant and sufficiently representative, monitor and report risks and serious incidents, keep automatically generated logs for at least six months, inform workers' representatives before workplace use, and use provider information for GDPR DPIAs [S9]. Using a general chatbot for such a decision could bring that use into high-risk scope.

### GPAI providers (Chapter V)

Obligations on GPAI model providers (technical documentation, information for downstream providers, copyright policy, training-data summary, and extra duties for models with systemic risk) have applied since 2 August 2025, with enforcement powers from 2 August 2026 [S3] [S12]. These fall on OpenAI, Google, Anthropic and similar, not on enterprise users, but they affect the documentation an enterprise can request when approving a GenAI app.

## Penalties (Article 99)

| Infringement | Maximum | Source |
|---|---|---|
| Prohibited practices (Art 5) | EUR 35 million or 7% of worldwide annual turnover, whichever higher | [S11] |
| Operator obligations, including Arts 16, 22-26 and 50 | EUR 15 million or 3% | [S11] |
| Incorrect or misleading information to authorities | EUR 7.5 million or 1% | [S11] |

For SMEs and start-ups the lower of the two amounts applies; the omnibus extended similar relief to small mid-caps for the lower tiers [S11] [S4].

## Relationship to DLP

The AI Act does **not** contain a data loss prevention requirement. Leakage of personal data into GenAI tools is governed mainly by the GDPR (see `compliance-gdpr`); trade-secret and confidentiality leakage by contract and trade-secret law. The AI Act matters to a GenAI DLP programme in three indirect ways:

1. **Inventory**: deployers need to know which AI systems are in use to decide which obligations apply (and to spot high-risk uses). Shadow-AI discovery feeds that inventory.
2. **Literacy and acceptable use**: Article 4 supports documented policies, training and in-context coaching.
3. **Logging for high-risk use**: where a GenAI use is high-risk, deployers must keep logs for at least six months [S9].

## What this means for a GenAI DLP requirement

For an EU-operating customer, AI Act-derived GenAI DLP requirements would usually be:

- discover and classify all GenAI apps in use, including a flag for apps used in Annex III contexts such as HR or credit;
- enforce sanctioned and unsanctioned AI app policies so high-risk uses run only on approved, documented systems;
- provide user coaching and policy acknowledgement as AI literacy evidence;
- retain AI usage logs at least six months where uses could be high-risk;
- request provider documentation (GPAI transparency information) during app approval.

## Palo Alto Networks position

Palo Alto Networks was among the first signatories of the voluntary **EU AI Pact** (launched 25 September 2024), committing to an AI governance strategy, mapping its own high-risk AI systems, and AI literacy for staff [S14]. The post says the company will implement AI Act requirements ahead of deadlines, but it makes **no claim that any product is AI Act compliant** [S14]. No Palo Alto Networks document mapping AI Access Security or Prisma AIRS to AI Act articles was found (checked 2026-11-29). See `compliance-palo-alto-positioning`.

## Open questions / not verified

- EUR-Lex pages could not be machine-read; article content was checked against artificialintelligenceact.eu, which reproduces the text and flags amendments. Its Article 99 page had garbled passages.
- Vote counts for the Parliament's June 2026 adoption differ between secondary sources and were not checked on the Parliament website.
- Whether national market surveillance authorities in all 27 Member States were designated on time was not checked.
- Commission guidelines on AI literacy and on the GPAI definition were not reviewed.
- Some sources say a two-year grace for pre-existing GPAI models runs to 2027 while others give only 2 August 2026 for enforcement; both are recorded above.
