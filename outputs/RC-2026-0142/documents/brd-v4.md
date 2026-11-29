# Business Requirements Document: GenAI DLP for Globex

**Case** RC-2026-0142 · **Document** brd-RC-2026-0142 · **Version** 4 · **Round** 3  
**Status: APPROVED** by Requirement owner in round 3, 29 Nov 2026, 13:41 UTC · Generated 29 Nov 2026, 13:41 UTC  
**Content hash** sha256:f4d34470ff1a7199fbd7462ebc881375d75d6b288174ed4fb33cce3df8ecb8c5

## How to read this document

Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references (E for case material, F for findings, P for policies) are listed at the end.

## Summary

| | |
| --- | --- |
| Requirements | 23 (23 not yet set) |
| Open questions | 3 |
| Marks | 23, on FR-01, FR-02, FR-03, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-16, FR-17, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25, FR-26 |
| Estimates pending | 23 (from engineering) |
| Sources | Call with Globex, 14 Oct 2026 (39 min 44 s) · PRD v0.3 · Slack #proj-genai-dlp · CP-17\_v4.pdf · rev-RC-2026-0142-r2 · Ticket DLP-482 |

## Requirements

### FR-01: About 5,200 developers, and more than 3,000 of them are in Pune, we have close to 7,000 repositories in GitHub Enterprise, including card authorization and the payment services, that code is the bank, in a very real sense, if it leaks, it's not only a security problem, it's a competitive one, and our customer data is held in the same estate, so a developer debugging a payment service is often one copy and paste away from customer records, that's the scenario that keeps me up at night

> About 5,200 developers, and more than 3,000 of them are in Pune, we have close to 7,000 repositories in GitHub Enterprise, including card authorization and the payment services, that code is the bank, in a very real sense, if it leaks, it's not only a security problem, it's a competitive one, and our customer data is held in the same estate, so a developer debugging a payment service is often one copy and paste away from customer records, that's the scenario that keeps me up at night.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E1]
2. The case says this. [E2]
3. The case says this. [E3]
4. The case says this. [E4]
5. The case says this. [E5]
6. The case says this. [E6]
7. The case says this. [E7]
8. The case says this. [E8]
9. The case says this. [E9]
10. The case says this. [E10]
11. The case says this. [E11]
12. The case says this. [E12]
13. The case says this. [E13]
14. The case says this. [E14]
15. The case says this. [E15]
16. The case says this. [E16]
17. The case says this. [E17]
18. task-RC-2026-0142-research-0001 found this. [F2]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-02: All of it at once, Dora has applied since January last year, so our supervisors look at every third party that touches our data, we issue cards, so PCI DSS, GDPR, obviously, and the Pune Center falls under India's DPDP Act, with its next phase in May next year, and the AI Act's literacy duty is already in force, so every employee who uses these tools needs training, our general counsel, Elena, has a spreadsheet of deadlines that is longer than my arm, our data protection officer, Katrin, will want a data protection impact assessment before we inspect anything employees type, and in Germany the works counsel has a say in anything that can monitor employees, so they will be involved too

> All of it at once, Dora has applied since January last year, so our supervisors look at every third party that touches our data, we issue cards, so PCI DSS, GDPR, obviously, and the Pune Center falls under India's DPDP Act, with its next phase in May next year, and the AI Act's literacy duty is already in force, so every employee who uses these tools needs training, our general counsel, Elena, has a spreadsheet of deadlines that is longer than my arm, our data protection officer, Katrin, will want a data protection impact assessment before we inspect anything employees type, and in Germany the works counsel has a say in anything that can monitor employees, so they will be involved too.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E18]
2. The case says this. [E19]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-03: As in the normal range, industry reports put the average organization at around 66, the catalog on the Palo Alto side is large, but the documentation and the product page give different numbers for how many apps it knows, 501 and 4000 in the other, so I'd treat all gen REE tools with some care as a phrase in a requirement

> As in the normal range, industry reports put the average organization at around 66, the catalog on the Palo Alto side is large, but the documentation and the product page give different numbers for how many apps it knows, 501 and 4000 in the other, so I'd treat all gen REE tools with some care as a phrase in a requirement.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E20]
2. The case says this. [E21]
3. The case says this. [E22]
4. task-RC-2026-0142-research-0003 found this. [F3]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-05: Then let me be honest back, all gen ai apps depends on the app, some are supported for file inspection only, some for pasted text only, deep seek, for example, is file only, jid hub copilot is the other way round, text only, no file inspection, and for some apps, Microsoft Copilot and perplexity among them, prompt inspection needs a newer firewall release with web socket inspection, on real time, Palo Alto doesn't publish a typical latency, only the maximum thresholds you can set, in the browser, a cloud assisted scan can be allowed to take up to 4 minutes before the timeout action applies, in practice it's usually quick, but I can't write real time into a contract without measuring it in your network first, what I can do is measure the added delay per app and per office during the pilot, and put those numbers on the dashboard next to the blocked events, so the committee sees both sides, if one office is slow, we can look at which checks run in the cloud and which run on the device, because exact matching and fingerprint always go to the cloud, while simple patterns can be checked locally in the browser

> Then let me be honest back, all gen ai apps depends on the app, some are supported for file inspection only, some for pasted text only, deep seek, for example, is file only, jid hub copilot is the other way round, text only, no file inspection, and for some apps, Microsoft Copilot and perplexity among them, prompt inspection needs a newer firewall release with web socket inspection, on real time, Palo Alto doesn't publish a typical latency, only the maximum thresholds you can set, in the browser, a cloud assisted scan can be allowed to take up to 4 minutes before the timeout action applies, in practice it's usually quick, but I can't write real time into a contract without measuring it in your network first, what I can do is measure the added delay per app and per office during the pilot, and put those numbers on the dashboard next to the blocked events, so the committee sees both sides, if one office is slow, we can look at which checks run in the cloud and which run on the device, because exact matching and fingerprint always go to the cloud, while simple patterns can be checked locally in the browser.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E23]
2. The case says this. [E24]
3. The case says this. [E25]
4. The case says this. [E26]
5. The case says this. [E27]
6. The case says this. [E28]
7. The case says this. [E29]
8. The case says this. [E30]
9. The case says this. [E31]
10. The case says this. [E32]
11. The case says this. [E33]
12. The case says this. [E34]
13. The case says this. [E35]
14. The case says this. [E36]
15. The case says this. [E37]
16. The case says this. [E38]
17. The case says this. [E39]
18. The case says this. [E40]
19. The case says this. [E41]
20. The case says this. [E42]
21. The case says this. [E43]
22. The case says this. [E44]
23. The case says this. [E45]
24. The case says this. [E46]
25. The case says this. [E47]
26. The case says this. [E48]
27. The case says this. [E49]
28. The case says this. [E50]
29. The case says this. [E51]
30. The case says this. [E52]
31. The case says this. [E53]
32. The case says this. [E54]
33. The case says this. [E55]
34. The case says this. [E56]
35. The case says this. [E57]
36. The case says this. [E58]
37. The case says this. [E59]
38. The case says this. [E60]
39. The case says this. [E61]
40. The case says this. [E62]
41. The case says this. [E63]
42. The case says this. [E64]
43. The case says this. [E65]
44. The case says this. [E66]
45. The case says this. [E67]
46. The case says this. [E68]
47. The case says this. [E69]
48. The case says this. [E70]
49. The case says this. [E71]
50. The case says this. [E72]
51. The case says this. [E73]
52. The case says this. [E74]
53. The case says this. [E75]
54. The case says this. [E76]
55. The case says this. [E77]
56. The case says this. [E78]
57. The case says this. [E79]
58. The case says this. [E80]
59. The case says this. [E81]
60. The case says this. [E82]
61. The case says this. [E83]
62. The case says this. [E84]
63. The case says this. [E85]
64. The case says this. [E86]
65. The case says this. [E87]
66. The case says this. [E88]
67. The case says this. [E89]
68. The case says this. [E90]
69. The case says this. [E91]
70. The case says this. [E92]
71. The case says this. [E93]
72. The case says this. [E94]
73. The case says this. [E95]
74. The case says this. [E96]
75. The case says this. [E97]
76. The case says this. [E98]
77. The case says this. [E99]
78. The case says this. [E100]
79. The case says this. [E101]
80. The case says this. [E102]
81. task-RC-2026-0142-research-0004 found this. [F4]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-06: That GPT file inspection needs PAN OS 11.2.4 or later, copilot and perplexity prompts need 12.1.7, your firewalls in Frankfurt and Puna run 11.1, if I remember the sizing sheet correctly, so either the firewalls are upgraded first, or the pilot traffic goes through Prisma Access, which takes the upgrade off the critical path for the pilot, Leo and Tomasz should agree that together, because it also touches your blue coat proxy

> That GPT file inspection needs PAN OS 11.2.4 or later, copilot and perplexity prompts need 12.1.7, your firewalls in Frankfurt and Puna run 11.1, if I remember the sizing sheet correctly, so either the firewalls are upgraded first, or the pilot traffic goes through Prisma Access, which takes the upgrade off the critical path for the pilot, Leo and Tomasz should agree that together, because it also touches your blue coat proxy.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E103]
2. The case says this. [E104]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-07: Answer the customer's question: The next one is internal tools, you mentioned Globux GPT and Dev Assist earlier, how do you want the rules to apply to those two, compared with the public tools?

> Answer the customer's question: The next one is internal tools, you mentioned Globux GPT and Dev Assist earlier, how do you want the rules to apply to those two, compared with the public tools?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E105]
2. task-RC-2026-0142-research-0006 found this. [F5]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-08: Globux GPT runs on a cloud model service under our own contract, Dev Assist is newer and calls a model API directly, today we only log what goes into both, and I haven't decided whether we block there, Marco, who runs the developer platform, will fight hard for logging finally, his argument is that the data never leaves our contracts, and that any delay in the editor costs him developer hours he has to report every month

> Globux GPT runs on a cloud model service under our own contract, Dev Assist is newer and calls a model API directly, today we only log what goes into both, and I haven't decided whether we block there, Marco, who runs the developer platform, will fight hard for logging finally, his argument is that the data never leaves our contracts, and that any delay in the editor costs him developer hours he has to report every month.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E106]
2. The case says this. [E107]
3. task-RC-2026-0142-research-0007 found this. [F6]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-09: As we agreed last quarter, logging is fine for internal tools

> As we agreed last quarter, logging is fine for internal tools.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E108]
2. task-RC-2026-0142-past-0001 found this. [F7]
3. task-RC-2026-0142-past-0001 found this. [F8]
4. The reviewer decided this.

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-10: Answer the customer's question: Jonas is the Works Council?

> Answer the customer's question: Jonas is the Works Council?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E109]
2. task-RC-2026-0142-research-0008 found this. [F9]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-11: --- title: "PRD: GenAI data loss prevention for Globex Bank" version: 0.3 (draft) status: Draft for discussion, not approved author: \<PERSON:p\_3bb8b7>, Solutions Engineer, Northwind Cyber (u-1042) owner: \<PERSON:p\_d36b0e>, Director of Product, Northwind Cyber requester: Sophie Laurent, COO Retail Banking, Globex Bank AG customer: Globex Bank AG (account crm-acc-00731) created: 2026-10-02 ---

> --- title: "PRD: GenAI data loss prevention for Globex Bank" version: 0.3 (draft) status: Draft for discussion, not approved author: \<PERSON:p\_3bb8b7>, Solutions Engineer, Northwind Cyber (u-1042) owner: \<PERSON:p\_d36b0e>, Director of Product, Northwind Cyber requester: Sophie Laurent, COO Retail Banking, Globex Bank AG customer: Globex Bank AG (account crm-acc-00731) created: 2026-10-02 ---

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E110]
2. task-RC-2026-0142-research-0009 found this. [F10]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-12: The ChatGPT URL category has been blocked on the proxy since March 2023, with an exception group of 1,900 users

> The ChatGPT URL category has been blocked on the proxy since March 2023, with an exception group of 1,900 users.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E111]
2. The case says this. [E112]
3. The case says this. [E113]
4. task-RC-2026-0142-research-0010 found this. [F11]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-13: Block uploads of source code to GenAI tools (tracked in DLP-482)

> Block uploads of source code to GenAI tools (tracked in DLP-482).

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E114]
2. The case says this. [E115]
3. The case says this. [E116]
4. The case says this. [E117]
5. The case says this. [E118]
6. The case says this. [E119]
7. The case says this. [E120]
8. The case says this. [E121]
9. The case says this. [E122]
10. The case says this. [E123]
11. The case says this. [E124]
12. The case says this. [E125]
13. The case says this. [E126]
14. The case says this. [E127]
15. The case says this. [E128]
16. The case says this. [E129]
17. The case says this. [E130]
18. The case says this. [E131]
19. The case says this. [E132]
20. The case says this. [E133]
21. The case says this. [E134]
22. task-RC-2026-0142-live-0008 found this. [F1]
23. task-RC-2026-0142-live-0001 found this. [F12]
24. task-RC-2026-0142-live-0001 found this. [F13]
25. task-RC-2026-0142-live-0005 found this. [F23]
26. task-RC-2026-0142-live-0005 found this. [F24]
27. The reviewer decided this.

**Checks**

- Verified against ticket DLP-482

**Marks**

- ⚠ **No acceptance criteria:** No source states the expected behaviour.

### FR-14: ## Accounts and tenants Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts

> ## Accounts and tenants Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E135]
2. task-RC-2026-0142-research-0011 found this. [F14]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-16: \| Control \| Legal basis \| Applies to \| Evidence \| \| --- \| --- \| --- \| --- \| \| 3.2 \| GDPR Art 5(1)(f), Art 32; DORA Art 9(2), 9(3)(a)-(b); PCI DSS v4.0.1 Req 3.4.2 and 4.2.2 \| All channels \| Block events in the incident log \| \| 3.3 \| GDPR Art 25; PCI DSS v4.0.1 Req 4.2.2 (end-user messaging) \| Generative AI services \| Inspection records for prompts and responses \| \| 3.4 \| DORA Art 9(3)(b) \| All channels \| Fail-closed configuration \| \| 3.5 \| DPDP Act 2023 s.8(5) and s.8(6); DPDP Rules 2025 \| Globex Technology & Operations India \| Detection of Aadhaar and Indian PAN (tax) numbers \| \| 3.6 \| DORA Art 28 and Art 30(2)(b)-(c) \| Third-party providers of inspection services \| Contract names the locations where data is processed \|

> \| Control \| Legal basis \| Applies to \| Evidence \| \| --- \| --- \| --- \| --- \| \| 3.2 \| GDPR Art 5(1)(f), Art 32; DORA Art 9(2), 9(3)(a)-(b); PCI DSS v4.0.1 Req 3.4.2 and 4.2.2 \| All channels \| Block events in the incident log \| \| 3.3 \| GDPR Art 25; PCI DSS v4.0.1 Req 4.2.2 (end-user messaging) \| Generative AI services \| Inspection records for prompts and responses \| \| 3.4 \| DORA Art 9(3)(b) \| All channels \| Fail-closed configuration \| \| 3.5 \| DPDP Act 2023 s.8(5) and s.8(6); DPDP Rules 2025 \| Globex Technology & Operations India \| Detection of Aadhaar and Indian PAN (tax) numbers \| \| 3.6 \| DORA Art 28 and Art 30(2)(b)-(c) \| Third-party providers of inspection services \| Contract names the locations where data is processed \|

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E136]
2. task-RC-2026-0142-research-0012 found this. [F15]

**Checks**

- Not verified against a live system
- Policy POL-SEC-017 v4: matches

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-17: \| Event \| Logged fields \| Retention \| Forwarded to \| \| --- \| --- \| --- \| --- \| \| Block \| user (pseudonymised), destination, rule, time \| To be agreed under 4.3 \| Group SOC \| \| Warning \| user (pseudonymised), destination, rule, justification, time \| 1 year \| Group SOC \| \| Failed inspection \| user (pseudonymised), destination, reason, time \| 1 year \| Group SOC \|

> \| Event \| Logged fields \| Retention \| Forwarded to \| \| --- \| --- \| --- \| --- \| \| Block \| user (pseudonymised), destination, rule, time \| To be agreed under 4.3 \| Group SOC \| \| Warning \| user (pseudonymised), destination, rule, justification, time \| 1 year \| Group SOC \| \| Failed inspection \| user (pseudonymised), destination, reason, time \| 1 year \| Group SOC \|

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E137]
2. The case says this. [E138]
3. task-RC-2026-0142-research-0013 found this. [F16]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-19: DLP-503 Block notification text per user group: moved from To do to In progress

> DLP-503 Block notification text per user group: moved from To do to In progress.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E139]
2. The case says this. [E140]
3. The case says this. [E141]
4. The case says this. [E142]
5. The case says this. [E143]
6. The case says this. [E144]
7. The case says this. [E145]
8. The case says this. [E146]
9. The case says this. [E147]
10. The case says this. [E148]
11. The case says this. [E149]
12. The case says this. [E150]
13. The case says this. [E151]
14. The case says this. [E152]
15. The case says this. [E153]
16. task-RC-2026-0142-live-0002 found no source. [F17]

**Checks**

- Verified against ticket DLP-503

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-20: Answer the customer's question: Which Prisma Access locations support explicit proxy?

> Answer the customer's question: Which Prisma Access locations support explicit proxy?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E154]
2. task-RC-2026-0142-research-0014 found this. [F18]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-21: DLP-509 SIEM forwarding of block events: moved from To do to In progress

> DLP-509 SIEM forwarding of block events: moved from To do to In progress.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E155]
2. task-RC-2026-0142-live-0003 found no source. [F19]

**Checks**

- Verified against ticket DLP-509

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-22: That needs Prisma Browser itself or inline inspection

> That needs Prisma Browser itself or inline inspection.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E156]
2. task-RC-2026-0142-research-0015 found this. [F20]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-23: Answer the customer's question: Custom block page with our wording and a link to CP-17: possible?

> Answer the customer's question: Custom block page with our wording and a link to CP-17: possible?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E157]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-24: Answer the customer's question: Aadhaar and Indian PAN: is there a predefined profile?

> Answer the customer's question: Aadhaar and Indian PAN: is there a predefined profile?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E158]
2. task-RC-2026-0142-research-0016 found this. [F21]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-25: Weekly summary: version gates (11.2.4, 12.1.7), extension can't scan prompts, fail-open defaults to change, OCR English and Japanese only, EDM over the cell limit, desktop and mobile not covered, responses not inspected

> Weekly summary: version gates (11.2.4, 12.1.7), extension can't scan prompts, fail-open defaults to change, OCR English and Japanese only, EDM over the cell limit, desktop and mobile not covered, responses not inspected.

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E159]
2. task-RC-2026-0142-research-0017 found this. [F22]

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

### FR-26: Answer the customer's question: # Open questions Contractors on vendor laptops: block or warn?

> Answer the customer's question: # Open questions Contractors on vendor laptops: block or warn?

| | |
| --- | --- |
| Criticality | Not set (no source states it) |

**Why**

1. The case says this. [E160]
2. The reviewer decided this.

**Checks**

- Not verified against a live system

**Marks**

- ⚠ **No acceptance criteria:** 

## Open questions

| # | Question | Raised |
| --- | --- | --- |
| Q1 | What happens when a scan is slow, or fails? | Globex CISO, on the call [E161] |
| Q2 | # Open questions Contractors on vendor laptops: block or warn? | PRD v0.3, Open questions, line 133 [E160] |
| Q3 | Question on decryption: do you need all GenAI traffic decrypted, or only the apps in the policy? | Slack #proj-genai-dlp, message 1790111655.737705 [E162] |

## Notes from the checks

- Topic T26 has neither a requirement nor an open question.
- Topic T27 has neither a requirement nor an open question.
- Topic T28 has neither a requirement nor an open question.
- Topic T29 has neither a requirement nor an open question.
- Topic T30 has neither a requirement nor an open question.
- Topic T31 has neither a requirement nor an open question.
- Topic T32 has neither a requirement nor an open question.
- Topic T33 has neither a requirement nor an open question.
- Topic T34 has neither a requirement nor an open question.
- Topic T35 has neither a requirement nor an open question.
- Topic T36 has neither a requirement nor an open question.
- Topic T37 has neither a requirement nor an open question.
- Topic T38 has neither a requirement nor an open question.
- Topic T39 has neither a requirement nor an open question.
- Topic T40 has neither a requirement nor an open question.
- Topic T41 has neither a requirement nor an open question.
- Topic T42 has neither a requirement nor an open question.
- Topic T43 has neither a requirement nor an open question.
- Topic T44 has neither a requirement nor an open question.
- Topic T45 has neither a requirement nor an open question.
- Topic T46 has neither a requirement nor an open question.

## Decisions made in review

| Round | Decision | By | Applied to | How |
| --- | --- | --- | --- | --- |
| 1 | "Block for contractors too. They are covered like employees." | Requirement owner | FR-26 | FR-26 each have a decision step citing fb-r1-01. Open question T15-n1 is answered. |
| 1 | "Internal tools must block restricted data as well. Logging only is not acceptable." | Requirement owner | FR-09 | FR-09 each have a decision step citing fb-r1-02. |
| 1 | "Check DLP-517 again. I think it was closed last week." | Requirement owner | FR-13 | FR-13 now cite the re-run task. |
| 2 | "FR-04 only covers the browser. The customer said the desktop app too. Check whether DLP-482 includes it." | Requirement owner | FR-13 | FR-13 each have a decision step citing fb-r2-01. |

## Evidence and sources

| Ref | Where | Quote |
| --- | --- | --- |
| E1 | Call with Globex, 14 Oct 2026, 00:03:26 — Globex CISO (speaker proposed by transcription, not confirmed) | "About 5,200 developers, and more than 3,000 of them are in Pune, we have close to 7,000 repositories in GitHub Enterprise, including card authorization and the payment services, that code is the bank, in a very real sense, if it leaks, it's not only a security problem, it's a competitive one, and our customer data is held in the same estate, so a developer debugging a payment service is often one copy and paste away from customer records, that's the scenario that keeps me up at night." |
| E2 | Call with Globex, 14 Oct 2026, 00:04:13 — Globex CISO (speaker proposed by transcription, not confirmed) | "A near-miss in September, a developer in Pune pasted a configuration file from one of the payment services into his personal chat GPT account, to ask why a connection kept timing out, the file contained an API key, we only found it days later, by accident, in the blue code proxy logs, nothing was abused as far as we know, but we rotated the keys over a weekend and it went to the board, the developer wasn't careless, by the way, he was under pressure during an incident and used the fastest tool he had." |
| E3 | Call with Globex, 14 Oct 2026, 00:07:20 — Globex CISO (speaker proposed by transcription, not confirmed) | "No, we tried a ban in 2023, when the American banks restricted chat GPT, and people simply went around it, the goal is that the sanctioned tools are easy to use, and that restricted data can't go anywhere else, if people have a good tool that the bank pays for, most of them will use it, the rules are for the rest, and for the bad day when someone is in a hurry." |
| E4 | Call with Globex, 14 Oct 2026, 00:07:51 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Which tools are sanctioned today?" |
| E5 | Call with Globex, 14 Oct 2026, 00:11:45 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Block stops the upload or the prompt and shows a notification, log only lets it through and records it, detection is enterprise DLP underneath, so patterns, machine learning, exact data matching for your customer records, and document fingerprints for templates and contracts, the same detection engine sits behind every enforcement point, so a rule means the same thing in the browser, in Prisma access and on the firewalls, what differs between them is what each one can see." |
| E6 | Call with Globex, 14 Oct 2026, 00:14:54 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "So for source code the action is block, not log only, on every gen i tool that isn't sanctioned." |
| E7 | Call with Globex, 14 Oct 2026, 00:33:39 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Did it go through your architecture board?" |
| E8 | Call with Globex, 14 Oct 2026, 00:39:03 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Source code is blocked, not logged." |
| E9 | PRD v0.3, Internal tools, line 97 | "Prompts and uploads to internal tools are logged and not blocked." |
| E10 | PRD v0.3, Non-functional requirements, line 101 | "# Non-functional requirements Real-time inspection of prompts and uploads." |
| E11 | Slack #proj-genai-dlp, message 1790332421.311476 | "How do you detect source code?" |
| E12 | Slack #proj-genai-dlp, message 1790875844.262295 | "Will inspection go through Europe?" |
| E13 | Slack #proj-genai-dlp, message 1791317375.409836 | "Will developers see their pasted code in the incident log?" |
| E14 | Slack #proj-genai-dlp, message 1791690978.688524 | "And pasted prompts?" |
| E15 | Slack #proj-genai-dlp, message 1791877780.327869 | "DeepSeek: file inspection only?" |
| E16 | Slack #proj-genai-dlp, message 1791911744.262295 | "Then block DeepSeek outright." |
| E17 | Slack #proj-genai-dlp, message 1792013636.065574 | "Every requirement will cite its source." |
| E18 | Call with Globex, 14 Oct 2026, 00:08:36 — Globex CISO (speaker proposed by transcription, not confirmed) | "All of it at once, Dora has applied since January last year, so our supervisors look at every third party that touches our data, we issue cards, so PCI DSS, GDPR, obviously, and the Pune Center falls under India's DPDP Act, with its next phase in May next year, and the AI Act's literacy duty is already in force, so every employee who uses these tools needs training, our general counsel, Elena, has a spreadsheet of deadlines that is longer than my arm, our data protection officer, Katrin, will want a data protection impact assessment before we inspect anything employees type, and in Germany the works counsel has a say in anything that can monitor employees, so they will be involved too." |
| E19 | Call with Globex, 14 Oct 2026, 00:36:19 — Globex CISO (speaker proposed by transcription, not confirmed) | "It might work, I'll ask Lucas, he owns third party risk." |
| E20 | Call with Globex, 14 Oct 2026, 00:10:33 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "As in the normal range, industry reports put the average organization at around 66, the catalog on the Palo Alto side is large, but the documentation and the product page give different numbers for how many apps it knows, 501 and 4000 in the other, so I'd treat all gen REE tools with some care as a phrase in a requirement." |
| E21 | Call with Globex, 14 Oct 2026, 00:36:55 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I'll get you the exact wording from Palo Alto's documentation." |
| E22 | Call with Globex, 14 Oct 2026, 00:10:23 — Globex CISO (speaker proposed by transcription, not confirmed) | "We saw 71 different gen AI apps on our proxy in September, is that a normal number?" |
| E23 | Call with Globex, 14 Oct 2026, 00:17:14 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Then let me be honest back, all gen ai apps depends on the app, some are supported for file inspection only, some for pasted text only, deep seek, for example, is file only, jid hub copilot is the other way round, text only, no file inspection, and for some apps, Microsoft Copilot and perplexity among them, prompt inspection needs a newer firewall release with web socket inspection, on real time, Palo Alto doesn't publish a typical latency, only the maximum thresholds you can set, in the browser, a cloud assisted scan can be allowed to take up to 4 minutes before the timeout action applies, in practice it's usually quick, but I can't write real time into a contract without measuring it in your network first, what I can do is measure the added delay per app and per office during the pilot, and put those numbers on the dashboard next to the blocked events, so the committee sees both sides, if one office is slow, we can look at which checks run in the cloud and which run on the device, because exact matching and fingerprint always go to the cloud, while simple patterns can be checked locally in the browser." |
| E24 | Call with Globex, 14 Oct 2026, 00:00:43 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "No problem, we'll send him the notes, before we start, are you happy for us to record this call, we use the recording to write up the requirements, and it stays inside our requirements workspace." |
| E25 | Call with Globex, 14 Oct 2026, 00:00:58 — Globex CISO (speaker proposed by transcription, not confirmed) | "Yes, that's fine, please record it, our legal team agreed to recording when we signed the evaluation agreement, as long as the recording is only used for this project." |
| E26 | Call with Globex, 14 Oct 2026, 00:12:31 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "That's the part customers usually miss, by default, the actions on maximum latency, on maximum file or data size, and on any inspection error are all said to allow, pasted text is inspected up to a size you can figure, at most 500 kilobytes, anything larger passes uninspected unless you change the setting, and inspections that fail create a log entry, not an incident, unless you switch that on." |
| E27 | Call with Globex, 14 Oct 2026, 00:13:16 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "By default, yes, we'd change those actions to block for restricted data, and switch on the incidents, but that's a direct trade off with no impact on users, because a slow scan then means a blocked prompt for someone." |
| E28 | Call with Globex, 14 Oct 2026, 00:13:35 — Globex CISO (speaker proposed by transcription, not confirmed) | "I understand the trade off, we'd still change it, a blocked prompt is an inconvenience, a leaked key is an incident." |
| E29 | Call with Globex, 14 Oct 2026, 00:15:16 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I'll write it down separately, the supported apps table we work from lists chat GPT on the web, there are no desktop app rows in it, and some desktop apps pin their certificates, which stops in line inspection, so I can't promise the desktop app today." |
| E30 | Call with Globex, 14 Oct 2026, 00:15:39 — Globex CISO (speaker proposed by transcription, not confirmed) | "Then that needs to be an explicit requirement, with a clear answer before the pilot, our auditors tested the proxy from the desktop apps last year and found it bypassed completely." |
| E31 | Call with Globex, 14 Oct 2026, 00:16:12 — Globex CISO (speaker proposed by transcription, not confirmed) | "Please do, while you look, let me give you our scope in plain words, the way our executive committee would put it, we want all gen ai apps covered, not just the famous five, we want real time inspection, so the developer sees the decision while they're typing, not an email the next day, and so fees condition, no impact on users, I know those three pull against each other, but that's honestly the brief I have, I'd rather you tell me now where it breaks than in the middle of the pilot, our executive committee has been promised a pilot that proves the concept, not a pilot that discovers the limits, and honestly, they will read your requirements document, so it has to be straight with them, two of them come from the business side and will only read the summary, so the limits have to be in the summary too, not on page 40." |
| E32 | Call with Globex, 14 Oct 2026, 00:20:38 — Globex CISO (speaker proposed by transcription, not confirmed) | "Next, accounts, we want our chat GPT enterprise tenant allowed and personal chat GPT accounts blocked, a good part of what we saw in the proxy logs was personal accounts, and then mobile, and on phones, obviously, we have 16 and a half thousand corporate iPhones, and staff use the chat GPT app on them, the executive committee will assume phones are covered unless I tell them otherwise, half of them use chat GPT on their own phones to draft speeches, I'm fairly sure, and bring your own devices allowed for outlook and teams, about 7000 people, those devices are only managed at the app level, so I doubt we can put anything on them." |
| E33 | Call with Globex, 14 Oct 2026, 00:21:35 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Prompt control, allowing the corporate tenant and blocking personal accounts of the same app, is documented for Prisma browser, for AI access security I'd want to confirm app by app before we promise it, on phones I have to be direct, the Gen R e prompt control in Prisma browser doesn't support mobile, and coverage of native mobile apps isn't documented at all, if phones are in scope, that's a gap we write down, not something we can configure, I'd rather you tell the committee that now, for the managed iPhones, the honest position is that we restrict which apps can be installed, which is a device management decision on your side, not a DLP rule on ours." |
| E34 | Call with Globex, 14 Oct 2026, 00:22:30 — Globex CISO (speaker proposed by transcription, not confirmed) | "Write it down then, I'd rather know, it's better that the committee hears it from me than from the auditors, and the business has asked whether we could mask instead of block, so the sensitive part is removed and the rest of the prompt still goes through, what about the answers coming back, if the assistant returns something sensitive?" |
| E35 | Call with Globex, 14 Oct 2026, 00:22:58 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Good question, and it matters for Sophie, masking exists in Prisma browser as typing guard, it masks the data and lets the rest through, while the prompt block stops the whole prompt, so those are two different rules, on answers, AI access security doesn't scan or log the responses from Gen R e apps, it inspects what goes out, responses are only checked for malicious links and malware, which is threat protection, not data protection, so detecting sensitive data in the answers is a gap, if your policy says answers must be inspected, the requirement can't be met with this stack today, and we should say so in the document rather than hide it, your control standard may well say that, I'd need to read it, okay, let me read out the action items so far, so nothing gets lost, send the pilot user list to \<EMAIL:e\_caa9ed> by Friday." |
| E36 | Call with Globex, 14 Oct 2026, 00:24:07 — Globex CISO (speaker proposed by transcription, not confirmed) | "Fine, though it should come from Hannah's team, they own the devices, the pilot would be about 200 developers, half in Frankfurt and half in Pune, so we get both locations and both firewall estates, contractors stay out of the pilot until we've decided their rule, and nobody from the branches joins in the first phase either, what's the next item?" |
| E37 | Call with Globex, 14 Oct 2026, 00:25:39 — Globex CISO (speaker proposed by transcription, not confirmed) | "I wasn't part of that, and I'm not sure it covered everything, Pune is a separate legal entity, and they decide some things locally, let's keep it as an assumption, and I'll check what was actually agreed and until when, if it was a decision for Pune only, it doesn't automatically apply to the group." |
| E38 | Call with Globex, 14 Oct 2026, 00:26:03 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Sounds good, I'll mark it as something to confirm." |
| E39 | Call with Globex, 14 Oct 2026, 00:27:11 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Slightly, support can raise it, or we split the data set in two, it just needs to be planned before the pilot, not discovered in it." |
| E40 | Call with Globex, 14 Oct 2026, 00:28:09 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "That's a real limit, the OCR supports English and Japanese only, and it samples up to 15 images per file, German text in an image will mostly not be read." |
| E41 | Call with Globex, 14 Oct 2026, 00:28:39 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "It is, and I'll put it in the document with the numbers." |
| E42 | Call with Globex, 14 Oct 2026, 00:29:43 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Those we'd fingerprint, very short templates can be a problem, because fingerprints need a minimum amount of text." |
| E43 | Call with Globex, 14 Oct 2026, 00:30:23 — Globex CISO (speaker proposed by transcription, not confirmed) | "Fine, one more thing on encrypted files, are people zip things with passwords all the time?" |
| E44 | Call with Globex, 14 Oct 2026, 00:30:36 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Encrypted or password protected files can't be inspected, we'd block them to unsanctioned tools." |
| E45 | Call with Globex, 14 Oct 2026, 00:30:52 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I agree, I need to step away for a moment, someone's at the door, back in 30 seconds." |
| E46 | Call with Globex, 14 Oct 2026, 00:31:22 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Sorry about that, I'm back, where were we?" |
| E47 | Call with Globex, 14 Oct 2026, 00:32:55 — Globex CISO (speaker proposed by transcription, not confirmed) | "Does your engine also cover the new copilot workspace plugin?" |
| E48 | Call with Globex, 14 Oct 2026, 00:33:09 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I'm not sure I know that one under that name, is it a plugin that works inside the code editor?" |
| E49 | Call with Globex, 14 Oct 2026, 00:33:56 — Globex CISO (speaker proposed by transcription, not confirmed) | "Can you block the plugin but still allow normal GitHub copilot?" |
| E50 | Call with Globex, 14 Oct 2026, 00:34:02 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "It depends on whether the plugin uses its own endpoints, I can't answer that today." |
| E51 | Call with Globex, 14 Oct 2026, 00:34:09 — Globex CISO (speaker proposed by transcription, not confirmed) | "And GitHub copilot itself, is that inspected?" |
| E52 | Call with Globex, 14 Oct 2026, 00:34:14 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Only the pasted text, the supported apps table lists jithub copilot for non file inspection only." |
| E53 | Call with Globex, 14 Oct 2026, 00:34:23 — Globex CISO (speaker proposed by transcription, not confirmed) | "So repository content going out through a plugin is a route we can't see today?" |
| E54 | Call with Globex, 14 Oct 2026, 00:35:08 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I'd need to check what's in it." |
| E55 | Call with Globex, 14 Oct 2026, 00:35:18 — Globex CISO (speaker proposed by transcription, not confirmed) | "Is copilot workspace tracked in DLP 517?" |
| E56 | Call with Globex, 14 Oct 2026, 00:35:24 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "I'll confirm that after the call, I don't want to guess." |
| E57 | Call with Globex, 14 Oct 2026, 00:35:59 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Then Prisma browser is the realistic control for them, you require it for access to your systems." |
| E58 | Call with Globex, 14 Oct 2026, 00:36:12 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "It's a normal browser application, it doesn't need device management." |
| E59 | Call with Globex, 14 Oct 2026, 00:37:00 — Globex CISO (speaker proposed by transcription, not confirmed) | "Thanks, do the contractors have accounts in our directory?" |
| E60 | Call with Globex, 14 Oct 2026, 00:37:27 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Some warn contractors and block employees, some the other way round." |
| E61 | Call with Globex, 14 Oct 2026, 00:37:58 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Inside Christmas browser those can be blocked the same way." |
| E62 | Call with Globex, 14 Oct 2026, 00:38:17 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "We could allow access to your systems only from Christmas browser." |
| E63 | Call with Globex, 14 Oct 2026, 00:38:28 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "True, it's a real limit, and we'll write it down." |
| E64 | Call with Globex, 14 Oct 2026, 00:38:35 — Globex CISO (speaker proposed by transcription, not confirmed) | "I need to decide the rule for them before the pilot." |
| E65 | Call with Globex, 14 Oct 2026, 00:38:43 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "That's your call, I'll list it as an open question." |
| E66 | Call with Globex, 14 Oct 2026, 00:38:48 — Globex CISO (speaker proposed by transcription, not confirmed) | "Yes, and Jonas needs to see this before anything goes live." |
| E67 | Call with Globex, 14 Oct 2026, 00:39:22 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "The plugin, I'll check." |
| E68 | PRD v0.3, Scope > Enforcement, line 58 | "\| Data class \| Sanctioned tools \| Tolerated tools \| Unsanctioned tools \| \| --- \| --- \| --- \| --- \| \| Restricted \| Allow and log \| Block \| Block \| \| Confidential \| Allow and log \| Warn with justification \| Block \| \| Internal \| Allow \| Allow and log \| Warn \| \| Public \| Allow \| Allow \| Allow \|" |
| E69 | PRD v0.3, Non-functional requirements, line 113 | "Inspection must be fast, and the block page must be user-friendly." |
| E70 | PRD v0.3, Non-functional requirements, line 115 | "Logs and incident data stay in the EU or India, as each entity requires." |
| E71 | PRD v0.3, Rollout, line 127 | "Default action in phase 1: log only." |
| E72 | PRD v0.3, Open questions, line 137 | "Works council: is a works agreement needed before the pilot?" |
| E73 | PRD v0.3, Open questions, line 141 | "Which apps support allowing the corporate tenant while blocking personal accounts?" |
| E74 | PRD v0.3, Open questions, line 145 | "Mask instead of block: the business asks to mask sensitive data and let the rest of the prompt through." |
| E75 | CP-17\_v4.pdf, line 1 | "\| Label \| Covers \| Examples \| Owner \| \| --- \| --- \| --- \| --- \| \| Public \| Information approved for publication \| Published rates, press releases \| Communications \| \| Internal \| Day-to-day business information \| Intranet pages, internal guides \| Information owner \| \| Confidenti al \| Information whose disclosure causes limited harm \| Most source code, internal financials \| Information owner \| \| Restricted \| Information whose disclosure causes severe harm \| Bulk customer data, card numbers (PAN), paym ent-service source code, inside information, credentials, Aadhaar numbers \| Information owner and CISO \|" |
| E76 | Slack #proj-genai-dlp, message 1789992781.967213 | "I'll keep the PRD and the action log." |
| E77 | Slack #proj-genai-dlp, message 1790434313.114754 | "Logging is enough for internal tools, that's what we agreed in Pune." |
| E78 | Slack #proj-genai-dlp, message 1790451295.081967 | "I'll find the record." |
| E79 | Slack #proj-genai-dlp, message 1790468277.049180 | "Decryption exclusions we plan to keep: banking apps and health sites only." |
| E80 | Slack #proj-genai-dlp, message 1790587150.819672 | "Encrypted files can't be inspected." |
| E81 | Slack #proj-genai-dlp, message 1790706024.590164 | "We'll lay out both options in the PRD." |
| E82 | Slack #proj-genai-dlp, message 1790723006.557377 | "The business keeps asking: can we mask instead of block?" |
| E83 | Slack #proj-genai-dlp, message 1790739988.524590 | "The GenAI prompt block stops the whole prompt." |
| E84 | Slack #proj-genai-dlp, message 1790773952.459016 | "Noted as an open question: mask or block, per data class." |
| E85 | Slack #proj-genai-dlp, message 1790807916.393443 | "That can't stay like that for Restricted." |
| E86 | Slack #proj-genai-dlp, message 1790824898.360656 | "We set the over-limit, latency and error actions to block in the workshop." |
| E87 | Slack #proj-genai-dlp, message 1790926790.163934 | "Understood, I'll find the exact documentation text." |
| E88 | Slack #proj-genai-dlp, message 1790960754.098361 | "Internal tools section says logging only for GlobexGPT and DevAssist." |
| E89 | Slack #proj-genai-dlp, message 1790994718.032787 | "GitHub Copilot: non-file inspection only, no file inspection, per the supported apps table." |
| E90 | Slack #proj-genai-dlp, message 1791079627.868852 | "Recording in the requirements workspace." |
| E91 | Slack #proj-genai-dlp, message 1791096609.836066 | "Requirements analysis next." |
| E92 | Slack #proj-genai-dlp, message 1791130573.770492 | "OCR test: screenshot of English code blocked." |
| E93 | Slack #proj-genai-dlp, message 1791147555.737705 | "OCR supports English and Japanese only, and samples up to 15 images per file." |
| E94 | Slack #proj-genai-dlp, message 1791232465.573771 | "The works council will want the block page to explain the rule." |
| E95 | Slack #proj-genai-dlp, message 1791555122.950820 | "Prisma Browser without device management, right?" |
| E96 | Slack #proj-genai-dlp, message 1791589086.885246 | "Vendors will still need to agree." |
| E97 | Slack #proj-genai-dlp, message 1791724942.622951 | "So we need both." |
| E98 | Slack #proj-genai-dlp, message 1791741924.590164 | "The requirements keep them apart." |
| E99 | Slack #proj-genai-dlp, message 1791758906.557377 | "For the record: the developer platform position is logging only for internal developer tools." |
| E100 | Slack #proj-genai-dlp, message 1791792870.491803 | "The requirements will show the decision record, not anyone's memory of it." |
| E101 | Slack #proj-genai-dlp, message 1791809852.459016 | "ChatGPT Enterprise: can we review what pilot users sent since rollout?" |
| E102 | Slack #proj-genai-dlp, message 1791928726.229508 | "Rule added: DeepSeek unsanctioned, block." |
| E103 | Call with Globex, 14 Oct 2026, 00:19:20 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "That GPT file inspection needs PAN OS 11.2.4 or later, copilot and perplexity prompts need 12.1.7, your firewalls in Frankfurt and Puna run 11.1, if I remember the sizing sheet correctly, so either the firewalls are upgraded first, or the pilot traffic goes through Prisma Access, which takes the upgrade off the critical path for the pilot, Leo and Tomasz should agree that together, because it also touches your blue coat proxy." |
| E104 | Slack #proj-genai-dlp, message 1790179583.606557 | "Then two version gates to know about: ChatGPT file inspection needs PAN-OS 11.2.4 or later, Copilot and Perplexity prompts need 12.1.7 or later with WebSocket inspection." |
| E105 | Call with Globex, 14 Oct 2026, 00:24:35 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "The next one is internal tools, you mentioned Globux GPT and Dev Assist earlier, how do you want the rules to apply to those two, compared with the public tools?" |
| E106 | Call with Globex, 14 Oct 2026, 00:24:49 — Globex CISO (speaker proposed by transcription, not confirmed) | "Globux GPT runs on a cloud model service under our own contract, Dev Assist is newer and calls a model API directly, today we only log what goes into both, and I haven't decided whether we block there, Marco, who runs the developer platform, will fight hard for logging finally, his argument is that the data never leaves our contracts, and that any delay in the editor costs him developer hours he has to report every month." |
| E107 | Slack #proj-genai-dlp, message 1790383367.213115 | "Is the model API it calls in your DORA third-party register?" |
| E108 | Call with Globex, 14 Oct 2026, 00:25:31 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "As we agreed last quarter, logging is fine for internal tools." |
| E109 | Call with Globex, 14 Oct 2026, 00:38:53 — Northwind Cyber Director of Product (speaker proposed by transcription, not confirmed) | "Jonas is the Works Council?" |
| E110 | PRD v0.3, line 1 | "--- title: "PRD: GenAI data loss prevention for Globex Bank" version: 0.3 (draft) status: Draft for discussion, not approved author: \<PERSON:p\_3bb8b7>, Solutions Engineer, Northwind Cyber (u-1042) owner: \<PERSON:p\_d36b0e>, Director of Product, Northwind Cyber requester: Sophie Laurent, COO Retail Banking, Globex Bank AG customer: Globex Bank AG (account crm-acc-00731) created: 2026-10-02 ---" |
| E111 | PRD v0.3, Background, line 20 | "The ChatGPT URL category has been blocked on the proxy since March 2023, with an exception group of 1,900 users." |
| E112 | Call with Globex, 14 Oct 2026, 00:05:11 — Globex CISO (speaker proposed by transcription, not confirmed) | "Exactly, and our board remembers that story, our chair actually brought it up in the meeting, after our near-miss the first question from the board was, can we prove what left, and honestly, today we can't, we've blocked the chat GPT category on the proxy since March, 2023, but there is an exception group of 1900 people, and the proxy only sees managed laptops in the office." |
| E113 | PRD v0.3, Background, line 18 | "The board asked: can we prove what left?" |
| E114 | PRD v0.3, Scope > Enforcement, line 46 | "Block uploads of source code to GenAI tools (tracked in DLP-482)." |
| E115 | PRD v0.3, Dependencies, line 155 | "Northwind: Prisma Browser extension upload blocking (DLP-482); coding-assistant plugin evaluation (DLP-517); configuration workshop." |
| E116 | Slack #proj-genai-dlp, message 1786434359.000000 | "DLP-482 update: Prisma Browser extension rollout with upload blocking is in review." |
| E117 | Slack #proj-genai-dlp, message 1697358200.000700 | "FYI DLP-482 is only about file uploads, not pasted prompts." |
| E118 | Slack #proj-genai-dlp, message 1789045200.000000 | "DLP-482 Block file uploads containing source code to unsanctioned GenAI tools: moved from To do to In progress." |
| E119 | Call with Globex, 14 Oct 2026, 00:14:32 — Globex CISO (speaker proposed by transcription, not confirmed) | "Prompts with source code can't leave the browser, for us blocking is a must, logging is not enough." |
| E120 | Slack #proj-genai-dlp, message 1785743100.000000 | "Yesterday: upload blocking tests on Edge." |
| E121 | Slack #proj-genai-dlp, message 1786434480.000000 | "Yesterday: upload blocking tests on Edge." |
| E122 | Slack #proj-genai-dlp, message 1787125560.000000 | "Yesterday: upload blocking tests on Edge." |
| E123 | Slack #proj-genai-dlp, message 1787557500.000000 | "Yesterday: upload blocking tests on Edge." |
| E124 | Slack #proj-genai-dlp, message 1788248880.000000 | "Yesterday: upload blocking tests on Edge." |
| E125 | Slack #proj-genai-dlp, message 1788939960.000000 | "Yesterday: upload blocking tests on Edge." |
| E126 | Slack #proj-genai-dlp, message 1789371900.000000 | "Yesterday: upload blocking tests on Edge." |
| E127 | Slack #proj-genai-dlp, message 1790063280.000000 | "Yesterday: upload blocking tests on Edge." |
| E128 | Slack #proj-genai-dlp, message 1790553186.885246 | "First upload tests in the lab: ChatGPT web and Gemini uploads blocked on Edge with the extension." |
| E129 | Slack #proj-genai-dlp, message 1790655078.688524 | "So the extension does uploads and the full browser does prompts?" |
| E130 | Slack #proj-genai-dlp, message 1790754360.000000 | "Yesterday: upload blocking tests on Edge." |
| E131 | Slack #proj-genai-dlp, message 1791186300.000000 | "Yesterday: upload blocking tests on Edge." |
| E132 | Slack #proj-genai-dlp, message 1791673996.721312 | "Retested on the release candidate: uploads blocked on Edge and Chrome." |
| E133 | Slack #proj-genai-dlp, message 1791877680.000000 | "Yesterday: upload blocking tests on Edge." |
| E134 | rev-RC-2026-0142-r2 — requirement\_owner (speaker proposed by transcription, not confirmed) | "Check whether DLP-482 includes it." |
| E135 | PRD v0.3, Scope > Accounts and tenants, line 79 | "## Accounts and tenants Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts." |
| E136 | CP-17\_v4.pdf, line 1 | "\| Control \| Legal basis \| Applies to \| Evidence \| \| --- \| --- \| --- \| --- \| \| 3.2 \| GDPR Art 5(1)(f), Art 32; DORA Art 9(2), 9(3)(a)-(b); PCI DSS v4.0.1 Req 3.4.2 and 4.2.2 \| All channels \| Block events in the incident log \| \| 3.3 \| GDPR Art 25; PCI DSS v4.0.1 Req 4.2.2 (end-user messaging) \| Generative AI services \| Inspection records for prompts and responses \| \| 3.4 \| DORA Art 9(3)(b) \| All channels \| Fail-closed configuration \| \| 3.5 \| DPDP Act 2023 s.8(5) and s.8(6); DPDP Rules 2025 \| Globex Technology & Operations India \| Detection of Aadhaar and Indian PAN (tax) numbers \| \| 3.6 \| DORA Art 28 and Art 30(2)(b)-(c) \| Third-party providers of inspection services \| Contract names the locations where data is processed \|" |
| E137 | CP-17\_v4.pdf, line 1 | "\| Event \| Logged fields \| Retention \| Forwarded to \| \| --- \| --- \| --- \| --- \| \| Block \| user (pseudonymised), destination, rule, time \| To be agreed under 4.3 \| Group SOC \| \| Warning \| user (pseudonymised), destination, rule, justification, time \| 1 year \| Group SOC \| \| Failed inspection \| user (pseudonymised), destination, reason, time \| 1 year \| Group SOC \|" |
| E138 | Call with Globex, 14 Oct 2026, 00:11:39 — Globex CISO (speaker proposed by transcription, not confirmed) | "And block means what for the user?" |
| E139 | Slack #proj-genai-dlp, message 1790169660.000000 | "DLP-503 Block notification text per user group: moved from To do to In progress." |
| E140 | Slack #proj-genai-dlp, message 1786002480.000000 | "Yesterday: block notification text." |
| E141 | Slack #proj-genai-dlp, message 1786434420.000000 | "Yesterday: block notification text." |
| E142 | Slack #proj-genai-dlp, message 1786693560.000000 | "Yesterday: block notification text." |
| E143 | Slack #proj-genai-dlp, message 1787125500.000000 | "Yesterday: block notification text." |
| E144 | Slack #proj-genai-dlp, message 1787816880.000000 | "Yesterday: block notification text." |
| E145 | Slack #proj-genai-dlp, message 1788248820.000000 | "Yesterday: block notification text." |
| E146 | Slack #proj-genai-dlp, message 1788507960.000000 | "Yesterday: block notification text." |
| E147 | Slack #proj-genai-dlp, message 1788939900.000000 | "Yesterday: block notification text." |
| E148 | Slack #proj-genai-dlp, message 1789631280.000000 | "Yesterday: block notification text." |
| E149 | Slack #proj-genai-dlp, message 1790063220.000000 | "Yesterday: block notification text." |
| E150 | Slack #proj-genai-dlp, message 1790322360.000000 | "Yesterday: block notification text." |
| E151 | Slack #proj-genai-dlp, message 1790754300.000000 | "Yesterday: block notification text." |
| E152 | Slack #proj-genai-dlp, message 1791445680.000000 | "Yesterday: block notification text." |
| E153 | Slack #proj-genai-dlp, message 1791877620.000000 | "Yesterday: block notification text." |
| E154 | Slack #proj-genai-dlp, message 1790230529.508197 | "Which Prisma Access locations support explicit proxy?" |
| E155 | Slack #proj-genai-dlp, message 1790602080.000000 | "DLP-509 SIEM forwarding of block events: moved from To do to In progress." |
| E156 | Slack #proj-genai-dlp, message 1790638096.721312 | "That needs Prisma Browser itself or inline inspection." |
| E157 | Slack #proj-genai-dlp, message 1791198501.639344 | "Custom block page with our wording and a link to CP-17: possible?" |
| E158 | Slack #proj-genai-dlp, message 1791470213.114754 | "Aadhaar and Indian PAN: is there a predefined profile?" |
| E159 | Slack #proj-genai-dlp, message 1791606068.852459 | "Weekly summary: version gates (11.2.4, 12.1.7), extension can't scan prompts, fail-open defaults to change, OCR English and Japanese only, EDM over the cell limit, desktop and mobile not covered, responses not inspected." |
| E160 | PRD v0.3, Open questions, line 133 | "# Open questions Contractors on vendor laptops: block or warn?" |
| E161 | Call with Globex, 14 Oct 2026, 00:12:24 — Globex CISO (speaker proposed by transcription, not confirmed) | "What happens when a scan is slow, or fails?" |
| E162 | Slack #proj-genai-dlp, message 1790111655.737705 | "Question on decryption: do you need all GenAI traffic decrypted, or only the apps in the policy?" |
| F1 | Ticket DLP-482, title, read 29 Nov 2026 13:41 UTC | "Block file uploads containing source code to unsanctioned GenAI tools" |
| F2 | Slack #proj-genai-dlp, message 1790043727.868852 | "GitHub Enterprise, DevAssist and the CI estate." |
| F3 | Call with Globex, 14 Oct 2026, 00:01:16 | "Thank you, a quick word on who we are, for the notes, Northwind is a Palo Alto Networks partner, we design and run managed data loss prevention for banks and insurers, built on Palo Alto's AI access security, enterprise DLP, Prisma access and Prisma browser, so when I say our engine today, I mean that stack as we deploy and operate it." |
| F4 | PRD v0.3, Scope > Accounts and tenants, line 83 | "The same for Microsoft Copilot, Gemini, Claude, etc." |
| F5 | Call with Globex, 14 Oct 2026, 00:07:55 | "A chat GPT enterprise pilot with 1200 seats, a Microsoft 365 copilot pilot with 2000 seats, and GitHub copilot business for 1500 developers, and then two internal tools, Globux GPT, our internal chat portal, and Dev Assist, an internal coding assistant the developer platform team built this year." |
| F6 | Call with Globex, 14 Oct 2026, 00:07:55 | "A chat GPT enterprise pilot with 1200 seats, a Microsoft 365 copilot pilot with 2000 seats, and GitHub copilot business for 1500 developers, and then two internal tools, Globux GPT, our internal chat portal, and Dev Assist, an internal coding assistant the developer platform team built this year." |
| F7 | past\_data:RC-2026-0098/decisions/RC-2026-0098:DEC-03, read 29 Nov 2026 13:40 UTC | "Logging only is accepted for internal developer tools until Q1 2027." |
| F8 | past\_data:RC-2026-0098/requirements/RC-2026-0098:FR-04, read 29 Nov 2026 13:40 UTC | "Log, and do not block, prompts to internal developer tools until the end of Q1 2027." |
| F9 | Call with Globex, 14 Oct 2026, 00:38:56 | "Yes, our Group Works Council." |
| F10 | CP-17\_v4.pdf, line 1 | "CP-17 Data Egress Control Globex Bank AG group control standard, version 4." |
| F11 | PRD v0.3, Scope > Accounts and tenants, line 79 | "## Accounts and tenants Allow the ChatGPT Enterprise tenant and block personal ChatGPT accounts." |
| F12 | Ticket DLP-482, title, read 29 Nov 2026 13:40 UTC | "Block file uploads containing source code to unsanctioned GenAI tools" |
| F13 | Ticket DLP-482, description, read 29 Nov 2026 13:40 UTC | "Scope: file uploads to GenAI tools from managed browsers." |
| F14 | Slack #proj-genai-dlp, message 1791826834.426229 | "The ChatGPT Enterprise API connector scans 29 days back, and remediation is manual." |
| F15 | CP-17\_v4.pdf, line 1 | "A data protection impact assessment (GDPR Art 35) is completed before content inspection of employees starts." |
| F16 | Slack #proj-genai-dlp, message 1786520820.000000 | "Yesterday: contractor group mapping." |
| F17 | Past data search, 29 Nov 2026 | "record\_not\_found" |
| F18 | PRD v0.3, Scope > Enforcement, line 36 | "## Enforcement Enforcement uses Enterprise DLP data profiles behind AI Access Security, Prisma Access and Prisma Browser, managed by Northwind." |
| F19 | Past data search, 29 Nov 2026 | "record\_not\_found" |
| F20 | Slack #proj-genai-dlp, message 1791215483.606557 | "Prisma Browser shows its own notification." |
| F21 | CP-17\_v4.pdf, line 1 | "3.5 For Globex Technology & Operations India, Aadhaar numbers and Indian PAN (tax) numbers are Restricted, and egress controls must detect them." |
| F22 | Slack #proj-genai-dlp, message 1791147555.737705 | "OCR supports English and Japanese only, and samples up to 15 images per file." |
| F23 | Ticket DLP-482, title, read 29 Nov 2026 13:41 UTC | "Block file uploads containing source code to unsanctioned GenAI tools" |
| F24 | Ticket DLP-482, description, read 29 Nov 2026 13:41 UTC | "Scope: file uploads to GenAI tools from managed browsers." |
