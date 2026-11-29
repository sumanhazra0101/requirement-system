# Source notes for the RC-2026-0142 dataset

Every fact the scenario brief relies on, with its source. Source IDs (`R##`) resolve in `sources.csv`. Facts already researched in `data/knowledge/` are reused and point to the original source, with the knowledge file named in brackets.

- **Cross-check:** **2+** means two independent sources agree. **Single** means only one source was found, so treat it with care.
- **Quotes** are kept under 25 words and appear only where the exact wording matters for a dataset file.
- Retrieved 2026-11-29. Nothing here is legal advice.

---

## 1. Incidents and reactions (driver material for the call, PRD background and CP-17 preamble)

| # | Fact | Date | Sources | Check |
|---|---|---|---|---|
| I1 | Samsung engineers leaked internal source code by uploading it to ChatGPT. Samsung then banned generative AI tools on company computers, tablets, phones and internal networks, and warned that breaches could lead to dismissal. | Leak April 2023; ban memo reported 2 May 2023 | R01, R02 | 2+ |
| I2 | Some reports say there were three separate incidents (code and meeting notes). | Spring 2023 | R03 | **Single** (detail varies by outlet) |
| I3 | JPMorgan restricted staff use of ChatGPT as part of its standard controls on third-party software. | 22 Feb 2023 | R04, R05 | 2+ |
| I4 | Citigroup and Goldman Sachs blocked access as part of third-party software restrictions. Reports also say Deutsche Bank disabled access, Bank of America prohibited business use, and Wells Fargo imposed usage limits. | 24 Feb 2023 | R06, R07, R09 | 2+ for Citi and Goldman. Deutsche Bank, Bank of America and Wells Fargo come only from secondary press |
| I5 | Apple restricted internal use of ChatGPT and **GitHub Copilot** over fears of confidential data leaking (reported by the WSJ). | 19 May 2023 | R08, R09 | 2+ (both cite the WSJ; the original was not read) |
| I6 | Banks later built internal GenAI portals on external models. JPMorgan's LLM Suite launched in 2024 using OpenAI's model, partly because rules limit consumer chatbots with client data. | Jul 2024 | R10 | **Single** for the rationale; rollout numbers vary by date (50k → 60k → 140k–200k) |
| I7 | **CB Financial Services** (Community Bank) filed an Item 1.05 8-K about non-public customer information handled "using an unauthorized artificial intelligence-based software application". The press says an employee entered names, SSNs and dates of birth into a chatbot. | Event 7 May 2026; 8-K 11 May 2026 | R11, R12 [customers-industry-financial-services] | The 8-K excerpt is a primary source. The data-element detail is **single** (press) |

Quote for CP-17's preamble or the call (I7, from the 8-K): "using an unauthorized artificial intelligence-based software application" [R11].

## 2. Shadow-AI and sensitive-data statistics (PRD "problem statement", call small talk)

| # | Fact | Window | Sources | Check |
|---|---|---|---|---|
| S1 | Cyberhaven (2023): across 1.6M workers, 3.1% had pasted sensitive data into ChatGPT, and fewer than 1% of workers caused about 80% of the incidents. | Feb–Mar 2023 | R13, R14 | 2+ for 1.6M and 3.1%. The "11% of pasted data is confidential" figure is **single** and uses a different denominator, so avoid it |
| S2 | Cyberhaven (2025): 34.8% of corporate data put into AI tools was sensitive, up from 27.4%. Source code was the largest sensitive category at 18.7%. | 2025 report | R15 [market-overview] | **Single** (vendor report) |
| S3 | Harmonic (Q4 2024): 8.5% of prompts contained sensitive data. Of those, 45.8% was customer data, 26.8% employee data, 14.9% legal and finance, and 6.9% security. | Q4 2024 | R16, R17 | 2+ |
| S4 | Harmonic (Q2 2025): 4.37% of prompts and 21.86% of uploaded files contained sensitive data. The telemetry is browser-only and excludes mobile and API traffic. | Q2 2025 | R18 [market-overview] | **Single**. Do not mix with S3 |
| S5 | Netskope (2026): 223 GenAI data-policy violations a month on average. By type: source code 42%, regulated data 32%, IP 16%. Users on personal AI accounts fell from 78% to 47%. 50% of organisations lack enforceable GenAI data policies. | Oct 2024–Oct 2025 | R19 [market-overview] | **Single** (vendor) |
| S6 | Palo Alto Networks: the average organisation uses about 66 GenAI apps, and about 10% of them are high risk. | 2025 | R20 [market-overview] | **Single** (vendor) |
| S7 | LayerX (2025): copy/paste is the main leakage vector, and 82% of paste activity comes from unmanaged (personal) accounts. The "77%" figure is 77% of AI users, not of all employees. | 2025 | R21, R22 | 2+ (the denominator is disputed, so cite it as "of AI users") |
| S8 | Microsoft Work Trend Index: 75% of knowledge workers use AI at work, and 78% of AI users bring their own tools (BYOAI). | 8 May 2024 | R23 | **Single** (vendor survey) |

Consistent message (used in the PRD): **source code and customer data dominate, and copy/paste and personal accounts are the main routes** [S3, S5, S7].

## 3. What a financial-sector GenAI acceptable-use policy looks like (model for CP-17)

FS-ISAC, *Framework of an Acceptable Use Policy for External Generative AI*, September 2023 [R24]. It is **single**, but it is an industry body's primary document.

- **Structure:** Introduction; Defining external GenAI; *Data provided to GenAI systems* (Confidentiality, Responsibility, Access, Monitoring); *Data received from GenAI systems* (Accuracy, Representation, Attribution). Each clause comes in a **Permissive** and a **Stringent** variant.
- Scope quote: "in all manners of access, including both corporate and personal devices" [R24]. This supports covering contractors and BYOD.
- Scope quote: "irrespective of whether the firm is using the paid or free versions" [R24].
- Stringent access quote: "Employees must not use their corporate identity (email or related) as a login to these systems" [R24].
- Monitoring quote (stringent): "The company will monitor the use of these systems per applicable laws and regulations" [R24].
- It states that firms disagree on blocking versus educating: some "block external generative AI systems", others fear "workarounds to blocking" [R24]. This is the real-world basis for the CISO versus business conflict.

Hamburg DPA checklist for LLM chatbots (13 Nov 2023) [R25, knowledge file compliance-gdpr]: internal rules on when and how chatbots may be used, staff training, corporate rather than private accounts, opting out of training, DPO involvement, a DPIA where appropriate, and humans deciding anything with legal effect.

## 4. Works council (Germany) and employee monitoring

| # | Fact | Sources | Check |
|---|---|---|---|
| W1 | Under BetrVG §87(1) no. 6, the works council co-determines the "Einführung und Anwendung von technischen Einrichtungen, die dazu bestimmt sind, das Verhalten oder die Leistung der Arbeitnehmer zu überwachen". If the parties don't agree, the conciliation board (Einigungsstelle) decides (§87(2)). | R26 | Primary statute |
| W2 | ArbG Hamburg, 16 Jan 2024, 24 BVGa 1/24: a group works council failed to stop employees using ChatGPT through **private** browser accounts. The court found no co-determination right, in part because the employer received **no usage data**. The decision was in summary proceedings, and commentators warn against generalising it. | R27, R28 | 2+ |
| W3 | **Inference for the dataset:** a DLP system that logs which employee sent which prompt *does* give the employer usage data. That is exactly what the Hamburg court found missing, so works-council co-determination under §87(1) no. 6 is likely to apply to Globex's rollout. | from W1 and W2 | Inference. Label it as such in the dataset |
| W4 | Palo Alto Networks markets Prisma Access to works councils on per-tenant log separation, in-region log storage and role-based admin. | R29 [compliance-palo-alto-positioning] | **Single** (vendor) |

## 5. Regulations the compliance PDF (CP-17) would cite

### GDPR (Regulation (EU) 2016/679) [R30, R31, R32; knowledge file compliance-gdpr]
- **Art 5:** purpose limitation, data minimisation, storage limitation, integrity and confidentiality, accountability (5(2)).
- **Art 25:** data protection by design and by default. This supports preventive blocking rather than after-the-fact review.
- **Art 28:** processors only with "sufficient guarantees" and a contract. This is the legal basis for treating sanctioned apps differently from unsanctioned ones.
- **Art 32:** measures "appropriate to the risk"; 32(4) staff process data only on instructions.
- **Art 33:** notify "where feasible, not later than 72 hours".
- **Art 35:** a DPIA for high-risk processing, "in particular using new technologies". This applies both to the GenAI rollout and to content-inspecting DLP on employees.
- **Arts 83(4)/(5):** fines of up to EUR 10M or 2% (Arts 25–39), and up to EUR 20M or 4% (Art 5 and transfers).

### DORA (Regulation (EU) 2022/2554), applies from 17 Jan 2025 [R34, R35, R36, R37]
- **Art 9(2):** financial entities "shall design, procure and implement ICT security policies, procedures, protocols and tools".
- **Art 9(3)(a):** "ensure the security of the means of transfer of data".
- **Art 9(3)(b):** "minimise the risk of corruption or loss of data, unauthorised access and technical flaws".
- **Art 30(2)(b):** contracts must state "where data is to be processed, including the storage location".
- **Art 30(2)(c):** contracts must include "provisions on availability, authenticity, integrity and confidentiality in relation to the protection of data".
- **Check:** this wording comes from an **unofficial reproduction** [R35, R36]. EUR-Lex returned an empty page to automated fetches, so verify against the Official Journal before quoting it in CP-17.

### MiFID II record-keeping (relevant if Globex has investment services)
- Under Art 16(7), records of client communications are kept for **5 years**, and **up to 7 years** if the competent authority requests it [R38, R39]. 2+.
- **Inference:** Legal may argue that GenAI prompts used in client work are communications records. No regulator statement saying so was found, so this is an open legal question to plant, not a fact.

### EU AI Act (Regulation (EU) 2024/1689) [R40, R41, R42, R43; knowledge file compliance-eu-ai-act]
- **Art 4 (AI literacy)** has applied since **2 Feb 2025**. It supports a "user coaching / training" requirement. The Digital Omnibus softened the wording.
- **Annex III point 4(b)** covers AI used "to monitor and evaluate the performance and behaviour of persons" in work relationships. Under the omnibus, high-risk duties for Annex III apply from **2 Dec 2027** [R43].
- **Inference / open question:** whether ML-based DLP that profiles employees' prompt behaviour falls under 4(b). No authority has addressed it. Plant it as a question from Legal, not as a fact.

### PCI DSS v4.0.1 [R44, R45, R46; knowledge file compliance-pci-dss]
- The future-dated requirements have been mandatory since **31 Mar 2025**.
- **Req 4.2.2:** PAN must be secured with strong cryptography when sent through end-user messaging. PCI SSC counts **chat** as end-user messaging [R44].
- **Req 3.4.2:** with remote access, *technical controls* must prevent copying or relocating PAN except with documented authorisation [R45]. A policy alone is not enough.
- **PCI SSC AI Principles (11 Sep 2025):** using AI does not exempt anyone from PCI DSS, and account data should not be given to AI [R46].
- **Inference:** a DLP service that stores snippets of matched PAN may itself come into PCI scope.

### India: DPDP Act 2023 and DPDP Rules 2025 [R47, R48; knowledge file compliance-india-dpdp-act]
- **s.2(u):** a breach includes "accidental disclosure, acquisition, sharing, use". Pasting customer data into a chatbot plausibly qualifies.
- **s.7(i):** processing for employment purposes, including protecting trade secrets and IP, is a legitimate use. This is the lawful basis for DLP monitoring.
- **s.8(5):** reasonable security safeguards (maximum penalty INR 250 crore). **s.8(6):** breach intimation (INR 200 crore).
- **Rules:** a detailed report within **72 hours**; logs kept for **at least one year**. **Phase III (substantive duties) starts 13 May 2027.** The notification date conflicts (13 vs 14 Nov 2025), so Phase III may be 14 May 2027.
- A separate **6-hour CERT-In** reporting duty applies to cyber incidents.

### India: RBI (only if Globex has an Indian banking branch)
- The RBI FREE-AI committee report (13 Aug 2025) sets out 7 Sutras, 6 pillars and 26 recommendations, including governance and **incident reporting** for AI [R49, R50]. It is a committee **report, not binding regulation**. The detailed recommendations were not read from the PDF (**single**, via KPMG).

## 6. Product capabilities and limits (Palo Alto Networks TechDocs unless noted)

| # | Fact | Source | What a customer asks that runs into it |
|---|---|---|---|
| P1 | AI Access Security "does not scan or log responses from GenAI apps". The product page mentions responses screened for malicious URLs and malware, which is threat protection, not DLP. | R57, R67 | "Detect customer data coming back in answers" (CP-17 asks for inputs *and outputs*) |
| P2 | Fail-open by default: the actions on max latency, max file/data size and any error all default to **Allow**. Non-file (prompt) max size is configurable from 1 to 500 KB, and anything larger passes uninspected by default. | R58, R59 | "Blocking is a must" plus "no impact on users" plus developers pasting large logs |
| P3 | Failed inspections create **logs, not incidents**, unless "Log Files Not Scanned" is enabled. | R58, R59 | Legal: "every attempt must be evidenced" |
| P4 | Per-app support differs. **OpenAI ChatGPT Web**: file and non-file, 100 MB, file inspection needs PAN-OS 11.2.4+ with brotli. **Claude AI Web**: 30 MB. **DeepSeek**: file only. **Mistral**: non-file only. **GitHub Copilot**: non-file only, no file inspection. **Bing AI/Microsoft Copilot** and **Perplexity**: non-file needs PAN-OS 12.1.7+ with WebSocket. All GenAI support needs PAN-OS 10.2.3+. (Page updated 20 Nov 2026.) | R56 | "All GenAI apps", the "Copilot" plugin, a PAN-OS upgrade dependency |
| P5 | The Supported GenAI Apps table has **no desktop-app or mobile-app rows**. ChatGPT appears as "OpenAI ChatGPT Web" (plus "ChatGPT German Free"), with **no ChatGPT Enterprise row**. | R56 | "The desktop app too" (DLP-482 browser-only) |
| P6 | ChatGPT inline inspection needs decryption plus non-file inspection, and "Strip ALPN" must be off. | R60 | Decryption exclusions for banking or privacy categories |
| P7 | The ChatGPT macOS desktop app reportedly pins TLS certificates, so under inspection it refuses to start. The usual fix (a pinning exception) removes DLP visibility. | R71 (Netskope community, **not PANW**) | Desktop-app coverage. **Single, non-vendor**, so treat it as a risk to verify |
| P8 | Prisma Browser GenAI Prompt control: full support in the desktop browser. With the **extension**, allow/block works but "Content-aware prompt scanning is not supported". **Mobile: not supported.** Safari prompt collection doesn't work. Typing Guard *masks* data and lets the rest of the prompt through, while GenAI Prompt Block stops the whole submission. | R62 | Why DLP-482 (component `browser-extension`) excludes pasted prompts; "mobile too"; "mask, don't block" |
| P9 | Prisma Browser DLP: on-device profiles support regex and dictionaries, but **EDM, IDM and ML need cloud-assisted profiles**, which add latency. Clipboard is not supported with cloud-assisted scans. File size 1–100 MB, scan time 1–240 s. | R63 | "Exact-match our customer list on paste, in real time" |
| P10 | EDM default limits: **30 columns, 130M rows, 120M cells per data set**, and 500M cells per tenant. Support can raise them. | R64 | Customer master of 9.4M rows × 14 columns = 131.6M cells, which exceeds the default |
| P11 | OCR: 20 MB maximum image, **15 images per file**, **English and Japanese** only. | R65 | German-language screenshots of statements and IBANs |
| P12 | IDM: source documents need at least 250 characters, and embedded images are ignored. | R66 | Fingerprinting short term sheets or diagrams |
| P13 | No custom block response page for DLP-matched traffic on NGFW or Prisma Access. Raising the max file size to 21 MB or more needs the Panorama CLI. | R61 | The works council wants a block page that explains the rule and links the policy |
| P14 | GenAI catalog size: "over 500" in the docs [R57] versus "4000+" on the product page [R67]. | R57, R67 | "All GenAI apps": which list counts? Conflict kept |
| P15 | Data Security's ChatGPT Enterprise API connector scans only **29 days back**, and remediation is manual. | R72 | "Review everything employees sent since rollout" |
| P16 | Prisma Access explicit proxy can chain with an existing **Blue Coat** proxy. Explicit proxy needs decryption, supports PAC files, and runs in a subset of Prisma Access locations. | R69, R70 | The existing proxy estate and a phased migration |
| P17 | DLP hosting covers AWS and GCP locations including Germany, France, Switzerland, the UK and India. Processing happens in the **lowest-latency location**, and result logs sit in the region chosen at onboarding. Snippets and logs (Prisma Access and NGFW) are kept for **90 days**, and **snippets can be turned off**. | R33 | DPO: "no snippets". Legal: "7 years". DORA Art 30(2)(b): name the processing location |
| P18 | Prerequisites include a Strata Logging Service licence, an AI Access Security or CASB licence, PAN-OS 11.2.2-h1+, and SCM Essentials or Pro. A Prisma Browser standalone licence includes AI Access Security. | R68 | Licensing questions (the pricing spreadsheet) |
| P19 | Endpoint DLP covers USB, printers and network shares. At rest it uses only regex and OCR. Email DLP covers Exchange Online and Gmail outbound. | R73, R74 | Scope of the earlier case RC-2026-0098 and "other channels" |
| P20 | Prisma Browser's March 2026 release added prompt-injection defence, including hidden instructions on web pages that target AI agents. It was an announcement, with no GA date stated. | R76 | Realism of the injected Slack message and the hidden-text fixture page |

## 7. "Copilot Workspace": the term the CISO first used

The dataset now uses a fictional plugin, "Codeloom Workspace", from a fictional vendor (vendor.example), so it misdescribes no real product. The notes below explain the original choice.

- **GitHub Copilot Workspace** is a real GitHub Next product, announced 29 Apr 2024. It worked from a repository or issue to plan and build changes "based on its deep understanding of the codebase" [R53].
- Its technical preview **ended on 30 May 2025**. The notice: "On May 30th 2025 we will be concluding the technical preview of Copilot Workspace" [R54]. This is a primary source (a project gist), not cross-checked further.
- A real, current feature with a similar name: VS Code Copilot Chat's `@workspace` participant and `#codebase` gather relevant code from the whole workspace and send it to the model [R55].
- **Consequence:** by October 2026, "the new Copilot Workspace plugin" is an ambiguous or stale name. That is realistic for a CISO, and it is exactly what the spec's `unknown_term` need and the External Research Agent are for.

## 8. Sizing anchors

- **India GCCs:** 2,117 GCCs employing 2.36M people (Nasscom–Zinnov, May 2026) [R51, R52]. 2+. A Zinnov blog gave 1,760+ for end-2025, because counting conventions differ.
- **BFSI GCCs:** about 190 centres and about 540k staff (Business Today, Nov 2025). **Single** and not tied to a named report, so it is not used as a hard number.
- **GenAI apps per organisation:** about 66 [R20]. Personal-account share 47% [R19].
- **Bank internal GenAI portals** reached tens of thousands of users within months [R10].

## 9. The channel: why a partner sits between the vendor and Globex

- Palo Alto Networks sells through NextWave partners, including MSSPs and systems integrators [R75; knowledge file customers-segments-and-regions]. This makes a fictional partner, "Northwind Cyber", that packages Palo Alto Networks products as a managed GenAI-DLP service a realistic internal party.

## Not verified / single-sourced (summary)

1. The DORA article wording comes from an unofficial reproduction (EUR-Lex wasn't machine-readable).
2. ChatGPT desktop-app certificate pinning comes from a single non-PANW community post. No PANW document addresses native GenAI desktop clients.
3. Whether AI Access Security or Prisma Access inspects native mobile GenAI apps: no documentation found. Only Prisma Browser's "mobile not supported" is documented.
4. Whether any Enterprise DLP predefined profile detects Aadhaar or Indian PAN (knowledge base: none among the 24 profiles reviewed).
5. RBI FREE-AI recommendation detail (secondary only).
6. Samsung "three incidents" and the Deutsche Bank, Bank of America and Wells Fargo details (secondary press).
7. Whether GenAI prompts count as MiFID II communications records, and whether DLP is Annex III 4(b) high-risk (open legal questions, deliberately planted).
8. Typical inline prompt-inspection latency: only maximum thresholds are documented.
