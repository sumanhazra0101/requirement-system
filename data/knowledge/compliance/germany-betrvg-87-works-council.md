---
doc_id: compliance-germany-betrvg-87-works-council
title: "Germany: works council co-determination over monitoring technology (BetrVG §87(1) no. 6) and what it means for rolling out DLP and GenAI controls"
collection: compliance
summary: "Under §87(1) no. 6 of the German Works Constitution Act (Betriebsverfassungsgesetz, BetrVG), the works council must agree to the introduction and use of technical devices designed to monitor employees' behaviour or performance. The Federal Labour Court (BAG) holds that a device is 'designed' to monitor if it is objectively suitable to collect behaviour or performance data; the employer's intent does not matter. Without agreement the conciliation committee decides, and the works council can stop a rollout that skips it. In practice a DLP, web-inspection or GenAI-monitoring tool that logs per-user events needs a works agreement (Betriebsvereinbarung) before go-live in a German establishment with a works council."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Betriebsverfassungsgesetz § 87 Mitbestimmungsrechte", publisher: "Federal Ministry of Justice / juris (gesetze-im-internet.de)", url: "https://www.gesetze-im-internet.de/betrvg/__87.html", date: "accessed 2026-11-29"}
  - {id: S2, title: "Works Constitution Act (Betriebsverfassungsgesetz), official English translation", publisher: "Federal Ministry of Justice / juris (gesetze-im-internet.de), translation by the BMAS Language Service", url: "https://www.gesetze-im-internet.de/englisch_betrvg/englisch_betrvg.html", date: "2024-07-19 (amendments covered)"}
  - {id: S3, title: "BAG, Beschluss vom 13.12.2016, 1 ABR 7/15 (Facebook page as a technical monitoring device)", publisher: "Bundesarbeitsgericht", url: "https://www.bundesarbeitsgericht.de/entscheidung/1-abr-7-15/", date: "2016-12-13"}
  - {id: S4, title: "Arbeitsgericht Hamburg zu ChatGPT: Kein Mitbestimmungsrecht des Betriebsrats", publisher: "Gleiss Lutz", url: "https://www.gleisslutz.com/de/know-how/arbeitsgericht-hamburg-zu-chatgpt-kein-mitbestimmungsrecht-des-betriebsrats", date: "2024"}
  - {id: S5, title: "ArbG Hamburg: Keine Mitbestimmung beim Einsatz von ChatGPT", publisher: "beck-aktuell", url: "https://www.beck-aktuell.de/heute-im-recht/rechtsprechung/arbg-hamburg-keine-mitbestimmung-beim-einsatz-von-chatgpt-2024-02-14", date: "2024-02-14"}
---

# Germany: works council co-determination over monitoring technology (BetrVG §87(1) no. 6)

*Informational summary for requirement analysis; not legal advice.*

## The rule

The Works Constitution Act (Betriebsverfassungsgesetz, BetrVG) gives the works council (Betriebsrat) a right of co-determination in listed matters, in so far as no statute or collective agreement already settles them [S1][S2]. Item 6 of §87(1) covers "the introduction and use of technical devices designed to monitor the behaviour or performance of the employees" [S2]. The German text reads "Einführung und Anwendung von technischen Einrichtungen, die dazu bestimmt sind, das Verhalten oder die Leistung der Arbeitnehmer zu überwachen" [S1].

Co-determination means the employer cannot act alone. If employer and works council cannot agree, "the conciliation committee makes a decision" (§87(2)), and its award replaces the agreement [S1][S2]. The right covers both the "introduction" and the "use" of the device [S1][S2]. **Inference:** later changes to what a tool collects or who can see it are therefore also in scope.

## "Designed to monitor" means objectively suitable

The Federal Labour Court (Bundesarbeitsgericht, BAG) reads "designed to" (bestimmt) broadly. In its 13 December 2016 decision on an employer's Facebook page (1 ABR 7/15), it repeated its settled case law: technical devices are designed to monitor "if they are objectively suitable" to collect and record information on employees' behaviour or performance, and "the employer's subjective intention to monitor does not matter" (Rn. 22, paraphrased translation) [S3]. It is enough that only part of the monitoring is done technically, or that the data is entered by hand and then processed by the device [S3]. The court cited its earlier decisions 1 ABR 43/12 (2013), 1 ABR 7/03 (2004) and 1 ABR 39/81 (1985) for this line [S3].

On the facts, a Facebook page whose visitor-post function let the public comment on named employees was a monitoring device, and the employer was ordered not to enable visitor posts until the works council agreed or the conciliation committee decided [S3].

## Consequence of skipping the works council

In the same decision the BAG confirmed that the works council can demand that the employer stop a measure taken in breach of §87 (a general injunctive claim, allgemeiner Unterlassungsanspruch), without needing to show a gross breach under §23(3) [S3]. **Inference:** a monitoring tool rolled out without agreement can be halted by court order, which turns a missing works agreement into a project-schedule risk.

## Works agreements and information rights

- **Works agreement (Betriebsvereinbarung).** Agreements between employer and works council "are to be negotiated by the works council and the employer and recorded in writing" and signed by both sides, unless based on a conciliation committee award (§77(2)) [S2]. This is the usual form for regulating a monitoring tool: purpose, data collected, retention, who may access it, and a ban on using it for performance evaluation.
- **Information.** The employer must give the works council "comprehensive information" in good time (§80(2)) [S2], and must inform it in due time of plans concerning technical plants and working procedures, "including the use of artificial intelligence" (§90(1)) [S2].

## GenAI tools themselves: ArbG Hamburg, 16 January 2024

The Hamburg Labour Court (Arbeitsgericht Hamburg, 24 BVGa 1/24) refused a group works council's urgent application against an employer's guidelines allowing staff to use ChatGPT and similar tools [S4][S5]. As summarised by Gleiss Lutz and beck-aktuell:

- The tools were not installed on company systems. Employees used them in a web browser with their own accounts [S4][S5].
- The guidelines governed how work is done (Arbeitsverhalten), which is not co-determined under §87(1) no. 1 [S4][S5].
- On §87(1) no. 6, the employer received no usage data from the providers, so any monitoring pressure did not come from the employer. Browser history monitoring was already covered by an existing group works agreement on browsers [S4].
- Commentators note the result could differ if the employer runs its own AI system or can access usage data [S4].

## What this means for a DLP or GenAI-control rollout (inference)

The Hamburg decision concerns *allowing* GenAI use. A control that *watches* it is different. A DLP, secure web gateway, CASB or enterprise-browser control that inspects prompts and uploads and records incidents per user (user, time, app, matched content or snippet) is objectively suitable to monitor behaviour, so under the BAG test [S3] it falls under §87(1) no. 6 whatever its security purpose. For a German establishment with a works council, a requirement set should therefore include:

1. **A works agreement before go-live**, covering each enforcement point (network, browser, endpoint), the GenAI apps in scope, and later policy changes that widen collection [S1][S2].
2. **Purpose limitation**: incidents used for data protection, not for performance or productivity evaluation.
3. **Data minimisation options in the tool**: pseudonymised or masked user identity in dashboards, the option to turn off content snippets, role-based access, and short log retention. These are typical works-agreement terms.
4. **Early information to the works council** on plans that involve AI and new technical systems [S2].
5. **A schedule that allows for the conciliation committee** if agreement is not reached [S2].

This sits alongside GDPR duties for monitoring employee traffic (DPIA, transparency); see `compliance-gdpr`.

## Open questions / not verified

- The full text of the ArbG Hamburg decision was not read; it is reported here through two secondary summaries [S4][S5]. One other source gives the file number as 42 BVGa 1/24, which appears to be a typo.
- Older BAG decisions often cited for the suitability test (for example the 1975 "Produktograph" decisions) were not found in a reliable source and are not cited.
- Whether a works agreement is needed where only the group or central works council is competent (multi-site companies) depends on facts not covered here.
- No published German decision specifically on DLP or GenAI prompt inspection was found.
- How the employee-data rules of the Federal Data Protection Act (BDSG) interact with a works agreement was not researched.
