---
doc_id: compliance-mifid-ii-record-keeping
title: "MiFID II record-keeping: recording of telephone and electronic communications (Art 16(7), Delegated Regulation 2017/565 Art 76) and employee use of GenAI chat"
collection: compliance
summary: "MiFID II (Directive 2014/65/EU) Art 16(7) requires investment firms to record telephone conversations and electronic communications relating to own-account dealing and client orders, including those intended to lead to a transaction, to stop staff using private equipment the firm cannot record, and to keep the records for five years, or up to seven at the competent authority's request. Delegated Regulation (EU) 2017/565 Art 76 adds a written recording policy, management-body oversight, monitoring, reassessment when a new communication medium is permitted, and storage in an unalterable durable medium. Germany implements this in WpHG §83. For GenAI chat, the questions are whether staff discuss client orders through it, and whether a DLP tool's logs and snippets become records with their own retention."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Directive 2014/65/EU on markets in financial instruments (MiFID II), official text, OJ L 173, 12.6.2014", publisher: "Publications Office of the EU", url: "http://publications.europa.eu/resource/celex/32014L0065", date: "2014-05-15"}
  - {id: S2, title: "Interactive Single Rulebook: MiFID II Article 16 Organisational requirements", publisher: "European Securities and Markets Authority", url: "https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/mifid-ii/article-16-organisational-requirements", date: "accessed 2026-11-29"}
  - {id: S3, title: "Commission Delegated Regulation (EU) 2017/565 supplementing Directive 2014/65/EU (organisational requirements and operating conditions), official text, OJ L 87, 31.3.2017", publisher: "Publications Office of the EU", url: "http://publications.europa.eu/resource/celex/32017R0565", date: "2016-04-25"}
  - {id: S4, title: "Q&A ESMA_QA_1770: retention period of recordings", publisher: "European Securities and Markets Authority", url: "https://www.esma.europa.eu/node/204124", date: "2016-10-10"}
  - {id: S5, title: "Wertpapierhandelsgesetz (WpHG) § 83 Aufzeichnungs- und Aufbewahrungspflicht", publisher: "Federal Ministry of Justice / juris (gesetze-im-internet.de)", url: "https://www.gesetze-im-internet.de/wphg/__83.html", date: "accessed 2026-11-29"}
  - {id: S6, title: "SEC Charges 16 Wall Street Firms with Widespread Recordkeeping Failures (press release 2022-174)", publisher: "U.S. Securities and Exchange Commission", url: "https://www.sec.gov/news/press-release/2022-174", date: "2022-09-27"}
---

# MiFID II record-keeping: recording of communications and employee use of GenAI chat

*Informational summary for requirement analysis; not legal advice.*

## Instrument and scope

MiFID II is Directive 2014/65/EU of 15 May 2014 on markets in financial instruments [S1]. Its organisational requirements (Art 16) apply to investment firms [S1]. As a directive, it is implemented through national law; Germany's rule is §83 of the Securities Trading Act (Wertpapierhandelsgesetz, WpHG) [S5]. The detailed rules sit in Commission Delegated Regulation (EU) 2017/565, which applies directly [S3].

## Article 16(7): what must be recorded

Records "shall include the recording of telephone conversations or electronic communications relating to, at least, transactions concluded when dealing on own account and the provision of client order services that relate to the reception, transmission and execution of client orders" [S1][S2]. Key points of the paragraph [S1][S2]:

- **Intended transactions count.** Conversations and communications "intended to result in" such transactions are covered "even if those conversations or communications do not result in the conclusion of such transactions".
- **Firm equipment.** The firm must "take all reasonable steps to record" relevant communications made with equipment it provides to staff, or whose use it has accepted or permitted.
- **Private equipment.** The firm must "take all reasonable steps to prevent an employee or contractor from making, sending or receiving relevant telephone conversations and electronic communications on privately-owned equipment which the investment firm is unable to record or copy".
- **Notice.** Clients must be told in advance that communications are recorded. Orders placed face to face may be recorded in written minutes.
- **Retention.** Records "shall be provided to the client involved upon request and shall be kept for a period of five years and, where requested by the competent authority, for a period of up to seven years".

ESMA's Q&A on the retention period says records are kept for five years, deletion stops if the authority asks within that time, and "no request from the competent authority can extend the retention period for firms beyond seven years" [S4].

## Delegated Regulation 2017/565, Article 76: how to record

Art 76 sets out the firm's recording arrangements [S3]:

| Paragraph | Requirement |
|---|---|
| 76(1) | A written recording policy that identifies the conversations and communications covered, including relevant internal ones, and sets procedures for when recording is not possible |
| 76(2) | The management body "has effective oversight and control" of the recording policies and procedures |
| 76(3) | Arrangements are technology-neutral and reassessed "when a new medium of communication is accepted or permitted for use" |
| 76(4) | A list of staff with firm devices or firm-approved private devices |
| 76(5) | Staff training on the procedures |
| 76(6) | Periodic, risk-based monitoring of records for compliance |
| 76(8) | Clients told about recording and about the 5- and 7-year availability |
| 76(9) | Face-to-face meetings recorded in a durable medium |
| 76(10) | Records "stored in a durable medium, which allows them to be replayed or copied", in a format that does not allow the original to be altered or deleted |
| 76(11) | The retention period runs from the date the record is created |

Art 72(1) requires records to be accessible to the competent authority, with corrections traceable, and "it is not possible for the records otherwise to be manipulated or altered" [S3].

## Germany: WpHG §83

§83 WpHG requires the content of telephone and electronic communications to be recorded, in particular the parts where the risks, return prospects or features of financial instruments or services are discussed (Abs. 3) [S5]. Private devices may be used only if the firm can record them with staff consent or copy the communication to its own storage afterwards (Abs. 4) [S5]. Records are kept for five years and then deleted, with the deletion documented; BaFin can extend the period by two years (Abs. 8) [S5].

## Context: off-channel communications enforcement

MiFID II is EU law, but the same risk drives US enforcement. On 27 September 2022 the SEC charged 15 broker-dealers and one affiliated adviser, with penalties of more than $1.1 billion combined, after employees "routinely communicated about business matters using text messaging applications on their personal devices" that were not preserved [S6]. **Inference:** a supervisor is likely to treat any unrecorded channel used for order-related business in the same way, whatever the technology.

## What this means for employees using GenAI chat (inference)

MiFID II does not mention AI, chatbots or DLP. The analysis below applies its rules to GenAI use.

1. **Is the GenAI tool a communication channel?** A prompt to a public chatbot is normally a communication with a software service, not with a client or counterparty. It is outside Art 16(7) unless it relates to a client order or own-account transaction, for example drafting a client message about an order, or pasting a client's order conversation for summarising [S1].
2. **New media must be assessed.** If the firm permits a GenAI assistant inside a communication tool (email, chat, voice), Art 76(3) requires the recording arrangements to be reassessed when that medium is accepted or permitted [S3]. A requirement should state whether GenAI-drafted client communications are captured with the final message.
3. **Private equipment and unapproved tools.** Staff using personal GenAI accounts for order-related work is the same failure Art 16(7) targets for private phones: a channel the firm "is unable to record or copy" [S1]. Blocking or controlling unsanctioned GenAI apps for front-office users supports that duty.
4. **DLP logs as records.** If a DLP or GenAI-control tool captures prompt content for in-scope users, the firm must decide whether those captures are records. If they are, they need durable, unalterable storage and five-year (up to seven-year) retention [S1][S3]. That can conflict with a security tool's default retention and with GDPR data minimisation, and the conflict should be settled in the requirement, not left to defaults.
5. **Evidence of control.** Art 76(6) monitoring and Art 76(2) management oversight [S3] mean the firm should be able to show which GenAI apps front-office staff may use, and incident reports for blocked attempts.

## Open questions / not verified

- EUR-Lex pages could not be machine-read during research (bot challenge). The texts were read from the Publications Office's official copies; Art 16 was cross-checked against ESMA's Interactive Single Rulebook.
- No ESMA Q&A or guidance specifically on GenAI tools, WhatsApp or other new channels was found.
- UK FCA rules (COBS 11.8) and FCA enforcement on off-channel communications were not checked.
- Whether any EU supervisor has treated GenAI prompts as records under Art 16(7) was not found.
- DLP vendors' maximum configurable retention for snippets and logs was not compared against the five- and seven-year periods.
