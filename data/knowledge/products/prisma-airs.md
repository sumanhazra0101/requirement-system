---
doc_id: products-prisma-airs
title: "Prisma AIRS: AI runtime, model, red-teaming and agent security"
collection: products
summary: "Prisma AIRS is Palo Alto Networks' platform for securing AI applications, models, agents and data that an enterprise builds or runs. It launched on April 28, 2025, was extended by the Protect AI (closed July 22, 2025) and Portkey (closed May 29, 2026) acquisitions, and shipped versions 2.0 (October 2025) and 3.0 (March 2026). It is distinct from AI Access Security, which governs employee use of third-party GenAI apps. This document covers modules, the API vs network intercept deployment modes, licensing, documented limits and reported traction."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Palo Alto Networks Introduces Prisma AIRS: the Foundation on which AI Security Thrives", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-introduces-prisma-airs--the-foundation-on-which-ai-security-thrives", date: "2025-04-28"}
  - {id: S2, title: "Palo Alto Networks Announces Intent to Acquire Protect AI", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-announces-intent-to-acquire-protect-ai--a-game-changing-security-for-ai-company", date: "2025-04-28"}
  - {id: S3, title: "Palo Alto Networks Completes Acquisition of Protect AI", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-completes-acquisition-of-protect-ai", date: "2025-07-22"}
  - {id: S4, title: "Palo Alto Networks to buy Protect AI, strengthen AI security platform", publisher: "Network World", url: "https://www.networkworld.com/article/3973615/palo-alto-networks-to-buy-protect-ai-strengthen-ai-security-platform.html", date: "2025-04-29"}
  - {id: S5, title: "Palo Alto Networks Secures the AI Agent Revolution with the Launch of Prisma AIRS 2.0", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-secures-the-ai-agent-revolution-with-the-launch-of-prisma-airs-2-0", date: "2025-10-28"}
  - {id: S6, title: "Palo Alto Networks Secures Agentic AI with Prisma AIRS 3.0", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-secures-agentic-ai-with-prisma-airs-3-0", date: "2026-03-23"}
  - {id: S7, title: "Palo Alto Networks Completes Acquisition of Portkey to Secure AI Agents", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-completes-acquisition-of-portkey-to-secure-ai-agents", date: "2026-05-29"}
  - {id: S8, title: "Prisma AIRS Overview", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-airs/getting-started/prisma-airs-overview", date: "2026-11-29 (retrieved)"}
  - {id: S9, title: "Prisma AIRS AI Runtime: API Intercept Overview", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-airs/ai-runtime-security/airs-api/ai-runtime-security-api-intercept-overview", date: "2026-11-29 (retrieved)"}
  - {id: S10, title: "Prisma AIRS Licenses", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-airs/activation-and-onboarding/prisma-airs-licenses", date: "2026-11-29 (retrieved)"}
  - {id: S11, title: "Form 10-K for the fiscal year ended July 31, 2026", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S12, title: "Palo Alto Networks Q1 FY2027 earnings call transcript", publisher: "TradingKey (third-party transcript)", url: "https://www.tradingkey.com/news/transcripts/262311927-", date: "2026-11-18"}
  - {id: S13, title: "AI Runtime Security (docs search results: API intercept regions, network intercept, AI Gateway guardrail)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-airs/ai-runtime-security", date: "2026-11-29 (retrieved, search excerpt)"}
---

# Prisma AIRS

## What it is, and what it is not

The FY2026 10-K calls Prisma AIRS "our comprehensive AI security platform." It covers discovering, assessing and protecting AI agents, apps, models and data [S11]. In plain terms, AIRS secures AI that the enterprise builds or operates: custom LLM applications, model supply chains and autonomous agents.

That is a different problem from GenAI data loss prevention, which is about employees pasting sensitive data into public GenAI tools such as ChatGPT. Palo Alto Networks addresses that with **AI Access Security**, Enterprise DLP and Prisma Browser, all delivered through Prisma Access or NGFW (see `products-ai-access-security`, `products-enterprise-dlp`, `products-prisma-access-browser`).

| Question | AI Access Security | Prisma AIRS |
|---|---|---|
| Whose AI? | Third-party GenAI apps employees use (sanctioned or shadow) | The enterprise's own AI apps, models, agents and AI gateways |
| Main risks | Data leakage in prompts and uploads, unsanctioned app use | Prompt injection, model tampering, data poisoning, tool misuse, agent misbehavior, sensitive data in model I/O |
| Enforcement point | Prisma Access / NGFW / Prisma Browser, inline on user traffic | API calls embedded in the app (API intercept), a dedicated AIRS firewall in the app's network path (network intercept), or the AI gateway |
| Licensing | AI Access Security add-on or CASB bundles (see `products-deployment-licensing-integration`) | BYOL funded with Software NGFW credits; API usage metered in tokens [S10] |

A customer asking for "GenAI DLP" may need both. They need AI Access Security for employee use, and AIRS if they also build internal chatbots or agents that handle regulated data.

## Timeline

| Date | Event | Source |
|---|---|---|
| 2025-04-28 | Prisma AIRS announced, with five capabilities: AI model scanning, posture management, AI red teaming, runtime security, AI agent security | [S1] |
| 2025-04-28 | Definitive agreement to acquire Protect AI, expected to close by Q1 FY2026; terms not disclosed | [S2] |
| 2025-04-29 | Network World reports a Jefferies estimate of $650–700 million for Protect AI | [S4] |
| 2025-07-22 | Protect AI acquisition completed; its technology and team become "a cornerstone" of Prisma AIRS; Protect AI's CEO becomes VP of Product for Prisma AIRS | [S3] |
| 2025-10-28 | Prisma AIRS 2.0 launched, completing "the native integration of the recently acquired Protect AI"; stated as "available today" | [S5] |
| 2026-03-23 | Prisma AIRS 3.0 announced, focused on the agentic AI lifecycle; AI Agent Gateway in limited preview; proposed Koi acquisition announced | [S6] |
| 2026-04-14 | Koi acquisition closed (agentic endpoint security; also enhances Prisma AIRS) | [S11] |
| 2026-05-29 | Portkey acquisition closed; Portkey becomes the core AI Gateway for Prisma AIRS (the 10-K calls it "Prisma AIRS Gateway") | [S7][S11] |

## Capabilities by release

### Launch (April 2025)

The launch release named five capabilities [S1]:

- **AI model scanning.** Finds vulnerabilities such as model tampering, malicious scripts and deserialization attacks.
- **Posture management.** Finds excessive permissions, sensitive-data exposure and misconfigurations.
- **AI red teaming.** Automated penetration tests of AI apps and models, run by a red-teaming agent.
- **Runtime security.** Protects LLM-powered apps against prompt injection, sensitive-data leaks, hallucination and similar threats.
- **AI agent security.** Covers agents built on low-code and no-code platforms, including identity impersonation and tool misuse.

### Prisma AIRS 2.0 (October 2025)

2.0 packaged the platform into three modules [S5]:

- **AI Agent Security.** Real-time inline defense against prompt injection, tool misuse and malicious agent behavior, plus discovery and inventory of agents, including unsanctioned "Shadow AI."
- **AI Red Teaming.** Continuous, autonomous testing using "over 500 specialized attacks."
- **AI Model Security.** Architectural analysis for backdoors, data poisoning and malicious code. It also produces a model "bill of materials" covering architecture, training datasets, open-source licenses and dependencies, aimed at governance and compliance.

### Prisma AIRS 3.0 (March 2026)

3.0 focused on agents [S6]:

- **Discovery.** Inventory of AI agents, models and connections across cloud, SaaS and endpoints.
- **Agent Artifact Security.** Maps an agent's architecture and scans it, including agent code, MCP servers and "skills."
- **AI Red Teaming for agents.** Simulates agentic attacks and recommends runtime policies.
- **AI Agent Gateway.** A central control point for agent runtime and identity security, governance and observability. "Currently available in limited preview" at announcement.

### AI Gateway (from the Portkey acquisition)

Portkey's gateway routes AI requests to models, tracks token usage to contain cost, and adds runtime protection [S7]. Palo Alto Networks said it would combine three things in it [S7]:

- AIRS runtime security;
- agent identity security through Idira, its identity platform built from the CyberArk acquisition;
- AI observability through Chronosphere.

The docs also describe connecting the API intercept to an AI Gateway as a guardrail, so gateway traffic gets LLM security inspection [S13].

## Deployment modes: API intercept vs network intercept

The current docs list these core components [S8]:

- **AI Runtime: Network Intercept.** "An inline security intercept that provides real-time, AI-powered network protection."
- **AI Runtime: API Intercept.** Security-as-code embedded in application source, scanning prompts and model responses.
- **AI Model Security.** Scans models before production.
- **AI Red Teaming.** Automated testing of AI apps or agents.

| Aspect | API intercept | Network intercept |
|---|---|---|
| How | App or agent calls the AIRS Scan API (REST) or Python SDK with prompts and responses [S9][S13] | Traffic routed through an AIRS software firewall that inspects inline [S8][S13] |
| Code change | Yes (developer integration) | No application code change [S13] |
| Fits | Environments where re-routing traffic through a firewall is impractical [S13] | Public cloud (GCP, AWS, Azure) and private/on-prem deployments [S8] |
| Management | Strata Cloud Manager | Strata Cloud Manager or Panorama [S8] |
| Policy | Shared policy framework across both modes [S13] | Same |

### Documented API-intercept limits [S9]

- **Synchronous scans.** Up to 2 MB per request and up to 100 URLs per request.
- **Asynchronous scans.** Up to 5 MB per request, up to 100 URLs, and up to 25 batched requests.
- **API keys.** One API key per deployment profile in the Customer Support Portal. Keys work only in the region where they were created; cross-region use is not supported. A region can have multiple keys.
- **Regions.** The region chosen in the deployment profile sets the regional endpoint for all later scans: United States, Europe (Germany) or India [S13].
- **Detection areas named on the overview page.** Prompt injection and malicious inputs/outputs, sensitive-data loss, insecure model outputs, and data poisoning in training data before fine-tuning [S9].

For data-residency-sensitive customers, for example under India's DPDP Act or GDPR, the regional endpoint choice is the relevant control [S13].

## Licensing

- **Model.** Prisma AIRS uses a bring-your-own-license (BYOL) model [S10].
- **Funding.** AI Runtime Security, AI Supply Chain Security and AI Red Teaming are all funded with **Software NGFW credits**. The customer funds a credit pool in the Customer Support Portal and creates deployment profiles; deployments from one profile share an auth code [S10].
- **Metering.** API-intercept usage is metered in monthly tokens counted in billions, where one token equals four characters. The quota resets each calendar month [S10].
- **Revenue recognition.** The 10-K notes that a growing share of revenue, including AI-related offerings, comes from consumption or usage-based pricing [S11].

## Reported traction (as of Q1 FY2027, quarter ended Oct 31, 2026)

- **ARR and customers.** On the November 18, 2026 earnings call, management said Prisma AIRS had reached "nearly $170 million in ARR." The CEO described this as across "north of 1,000 customers" within five quarters of general availability [S12].
- **Largest deal.** Management described a $46 million transaction with a global consulting firm that included the company's largest Prisma AIRS deal, bought together with SASE [S12]. The customer was not named.
- **Product versions.** The FY2026 10-K notes that Prisma AIRS 2.0 and 3.0 were introduced during fiscal 2026 [S11].

## How Palo Alto Networks positions AIRS for regulated customers

- **Governance evidence.** The 2.0 release positions the model "bill of materials" as support for governance and compliance [S5].
- **AI regulations.** The March 2026 browser and AIRS releases tie agent visibility and human-vs-AI accountability to compliance with AI regulations [S6].
- **Third-party claims.** The releases cite third-party statistics, such as "78% … transforming with AI, but only 6% have the guardrails," attributed to the Stanford AI Index and Help Net Security [S5]. These are vendor-quoted figures, not independently verified here.

## Open questions / not verified

- Protect AI price: the company did not announce a price, but the FY2026 10-K (Note 8) records total purchase consideration of $635M [S11]. Pre-close estimates conflicted: about $500M (GeekWire, via search only) and $650–700M (Jefferies, via Network World [S4]).
- General-availability status of each 3.0 capability other than the AI Agent Gateway (limited preview) was not stated in the release.
- A full current list of API-intercept detection categories (e.g., malicious URLs, toxic content, malicious code, database security) appears on product pages but not on the overview page reviewed. Not confirmed here.
- API rate limits and pricing per billion tokens are not published. The docs say to contact sales.
- How network-intercept capacity is licensed (vCPU credits) was not read in full.
- The ~$170M ARR figure comes from a third-party transcript; it was not checked against official slides.
- Purchase prices were not announced, but the FY2026 10-K records consideration of $117M for Portkey and $231M for Koi [S11] (see `company-acquisitions`).
