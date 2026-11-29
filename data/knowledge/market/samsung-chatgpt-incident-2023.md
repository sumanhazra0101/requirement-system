---
doc_id: market-samsung-chatgpt-incident-2023
title: "The 2023 Samsung ChatGPT incident: source code and meeting notes pasted into a public chatbot, and the company-wide restriction that followed"
collection: market
summary: "In March 2023, within about 20 days of Samsung's semiconductor division allowing ChatGPT, three employees entered confidential material into it: faulty source code, code for analysing yield and defective equipment, and a transcribed internal meeting. Samsung first capped prompt uploads at 1,024 bytes, then from 1 May 2023 restricted generative AI tools on company devices and internal networks, citing the difficulty of retrieving or deleting data held on external servers. Several US banks and Apple restricted staff use of ChatGPT around the same time. The incident is the most cited public example of employee data leakage into public GenAI tools."
as_of: 2023-05-19
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "[Exclusive] Fears come true: Samsung Electronics sees ChatGPT misuse right after lifting its ban (in Korean)", publisher: "The Economist Korea (economist.co.kr)", url: "https://economist.co.kr/article/view/ecn202303300057", date: "2023-03-30"}
  - {id: S2, title: "Samsung reportedly leaked its own secrets through ChatGPT", publisher: "The Register", url: "https://www.theregister.com/2023/04/06/samsung_reportedly_leaked_its_own", date: "2023-04-06"}
  - {id: S3, title: "Samsung Bans Staff's AI Use After Spotting ChatGPT Data Leak (Bloomberg, syndicated)", publisher: "Bloomberg via Yahoo Finance", url: "https://ca.finance.yahoo.com/news/samsung-bans-generative-ai-staff-004831399.html", date: "2023-05-02"}
  - {id: S4, title: "Samsung bans use of generative AI tools like ChatGPT after April internal data leak", publisher: "TechCrunch", url: "https://techcrunch.com/2023/05/02/samsung-bans-use-of-generative-ai-tools-like-chatgpt-after-april-internal-data-leak", date: "2023-05-02"}
  - {id: S5, title: "Apple reportedly limits internal use of AI-powered tools like ChatGPT and GitHub Copilot", publisher: "TechCrunch", url: "https://techcrunch.com/2023/05/19/apple-reportedly-limits-internal-use-of-ai-powered-tools-like-chatgpt-and-GitHub-copilot", date: "2023-05-19"}
---

# The 2023 Samsung ChatGPT incident

## Why it matters

This is the best-known public case of employees leaking confidential company data into a public GenAI tool. It involved no attacker and no breach of the AI provider: well-meaning engineers used ChatGPT to do their jobs faster. It shows the three typical leak patterns (pasting source code, pasting internal data for analysis, and uploading meeting content for summarising) and a common first corporate reaction, a blanket restriction.

## What happened (March 2023)

The Economist Korea reported on 30 March 2023 that Samsung Electronics' DS (Device Solutions, semiconductor) division had allowed employees to use ChatGPT from 11 March, and that three cases of misuse followed within less than 20 days [S1]:

1. **Source code for debugging.** An employee hit an error in the download program for a semiconductor equipment-measurement database and pasted the entire source code into ChatGPT to ask for a fix [S1].
2. **Source code for optimisation.** Another employee entered the full source code of a program for analysing yield and defective equipment and asked ChatGPT to optimise it [S1].
3. **Meeting notes.** A third employee recorded an internal meeting on a smartphone, converted it to text with a speech-to-text app (Naver Clova), and pasted the text into ChatGPT to produce minutes [S1].

The Register and other English-language outlets repeated these three cases, citing the Economist Korea report [S2].

## Samsung's first response: an upload cap

According to the original report, Samsung took an emergency measure limiting uploads to **1,024 bytes per question**, warned staff that ChatGPT could be blocked on the internal network if a similar incident recurred, and was considering building its own AI service through the DS division's innovation centre [S1][S2]. The DX (consumer electronics and mobile) division still did not allow ChatGPT at that time [S1].

## The restriction (May 2023)

On 2 May 2023 Bloomberg reported an internal memo restricting staff use of generative AI tools [S3]. TechCrunch reported the same day that the restriction took effect on 1 May 2023 [S4]. As reported:

- **Scope.** Generative AI tools were banned on company-owned computers, tablets and phones, and on Samsung's internal networks [S3][S4]. Staff using such tools on personal devices were told not to submit company information or personal data [S3]. The tools named included ChatGPT, Google Bard and Bing [S3].
- **Reason.** The memo said data sent to such platforms is stored on external servers, where it is "difficult to retrieve and delete", and could end up being disclosed to other users [S3].
- **Survey.** In an internal survey, about 65% of respondents said generative AI tools posed a security risk [S3][S4].
- **Sanction.** Breaking the rule could lead to "disciplinary action up to and including termination of employment" [S3].
- **Temporary, with an in-house alternative.** Samsung described the restriction as temporary while it worked on security measures, and was building internal AI tools for translation, document summarising and software development [S3].

## Other companies at the time

- Bloomberg reported that JPMorgan Chase, Bank of America and Citigroup had banned or restricted generative AI tools earlier in 2023 [S3]. TechCrunch also named Deutsche Bank, Goldman Sachs and Wells Fargo among firms restricting use [S4].
- In May 2023 Apple reportedly restricted some employees' use of ChatGPT and GitHub Copilot over concerns about confidential data, according to TechCrunch citing The Wall Street Journal [S5].

## Lessons for GenAI data-protection requirements (inference)

- **The data was intellectual property, not personal data.** Source code and meeting content are not covered by privacy-law patterns. A requirement should name source code and confidential business documents as protected data types, which needs classifiers or document fingerprinting, not only PII patterns.
- **Three channels in one incident.** Pasted text, pasted code and pasted transcripts all went through the prompt box. Controls on file uploads alone would have missed them.
- **A size cap is a blunt control.** A 1,024-byte limit reduces the amount leaked per prompt but does not tell sensitive from harmless content, and a short code snippet still fits.
- **Blanket bans move use elsewhere.** The restriction covered company devices and networks but relied on instruction for personal devices [S3]. A requirement should state how unmanaged devices are handled.
- **Deletion is hard after the fact.** Samsung's own stated concern was retrieval and deletion from external servers [S3], which argues for preventing the disclosure inline rather than relying on later clean-up.

## Open questions / not verified

- **Timing differs by outlet.** The Economist Korea places the three cases in March 2023, within 20 days of 11 March [S1]. TechCrunch's headline calls it an "April internal data leak" [S4]. Both are reported here.
- **What the 1,024-byte cap applied to.** The original report describes it as an emergency cap on uploads per ChatGPT question [S1]. Some later outlets describe it as a limit for a planned in-house tool. The original wording is used here.
- The month of the internal survey (April or May 2023) was not confirmed.
- Bloomberg's own page could not be fetched (HTTP 403). Its text was read from the syndicated Yahoo Finance copy [S3].
- Whether Samsung later lifted or replaced the restriction, and which in-house tools it deployed, was not researched.
- Reports that Amazon warned staff in January 2023 not to share confidential data with ChatGPT were seen only in search snippets and are not used.
