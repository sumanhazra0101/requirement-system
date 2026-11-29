---
doc_id: customers-industry-healthcare
title: "Industry profile: healthcare (providers, health systems, payers)"
collection: customers
summary: "What hospitals, health systems and other healthcare organizations typically need from Palo Alto Networks: protecting PHI, securing connected medical devices, remote care, and controlled GenAI use. Covers HIPAA and the January 2025 proposed Security Rule update, the scale of the Change Healthcare breach, PANW's healthcare positioning (Medical IoT Security, Cortex, Prisma Access) and its published healthcare customers."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Healthcare cybersecurity (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/healthcare", date: "accessed 2026-11-29"}
  - {id: S2, title: "HIPAA Security Rule To Strengthen the Cybersecurity of Electronic Protected Health Information (NPRM)", publisher: "Federal Register / HHS OCR", url: "https://www.govinfo.gov/content/pkg/FR-2025-01-06/html/2024-30983.htm", date: "2025-01-06"}
  - {id: S3, title: "HIPAA Security Rule NPRM fact sheet", publisher: "U.S. HHS", url: "https://hhs.gov/hipaa/for-professionals/security/hipaa-security-rule-nprm/factsheet", date: "2024-12-27"}
  - {id: S4, title: "Proposed Changes to the HIPAA Security Rule (alert)", publisher: "Kirkland & Ellis", url: "https://www.kirkland.com/publications/kirkland-alert/2025/01/proposed-changes-to-the-hipaa-security-rule", date: "2025-01"}
  - {id: S5, title: "Change Healthcare Cybersecurity Incident FAQ", publisher: "U.S. HHS OCR", url: "https://www.hhs.gov/hipaa/for-professionals/special-topics/change-healthcare-cybersecurity-incident-frequently-asked-questions/index.html", date: "2025-03-14"}
  - {id: S6, title: "Change Healthcare breach total revised to 192.7 million (coverage of OCR breach portal)", publisher: "HIPAA Journal", url: "https://www.hipaajournal.com/?p=37979", date: "2025-08"}
  - {id: S7, title: "AI Chatbots and HIPAA: What Healthcare Providers Need to Know", publisher: "Holland & Hart", url: "https://www.hollandhart.com/ai-chatbots-and-hipaa-what-healthcare-providers-need-to-know-1", date: "accessed 2026-11-29"}
  - {id: S8, title: "Healthcare AI Deployment: Compliance Through Contracting, BAAs and Data Governance", publisher: "Morgan Lewis", url: "https://www.morganlewis.com/pubs/2026/05/healthcare-ai-deployment-compliance-through-contracting-baas-and-data-governance", date: "2026-05"}
  - {id: S9, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
  - {id: S10, title: "Prisma Access pros and cons (user reviews)", publisher: "PeerSpot", url: "https://www.peerspot.com/products/prisma-access-by-palo-alto-networks-pros-and-cons", date: "accessed 2026-11-29"}
  - {id: S11, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
---

# Industry profile: healthcare (providers, health systems, payers)

## Position of healthcare in PANW's base

Healthcare is one of the end-customer industries listed in PANW's FY2026 10-K [S11]. PANW's healthcare page claims the company serves "9 of 10 top U.S. hospitals" and "8 of 10 largest U.S. providers", neither with a stated source. It also claims "8 of the top 10 world's best hospitals", footnoted to Newsweek's 2021 best-hospitals list [S1]. These are vendor claims; cite them as such.

PANW is itself subject to HIPAA obligations for some of its activities, according to its 10-K [S11]. That point may matter when a customer asks whether PANW will sign a business associate agreement. This was not verified further.

## What healthcare organizations typically need

PANW's own framing [S1]:
- **Protecting patient data.** Gaps between disconnected point products leave "critical patient data" exposed.
- **Connected medical devices (IoMT).** Growing device fleets add cost and "security sprawl". PANW's main answer is **Medical IoT Security**.
- **Remote and dynamic care models,** such as telemedicine and remote staff, which legacy stacks "can't keep up" with.
- **A unified platform** across network, cloud and security operations, with consistent controls and automation to reduce complexity.
- **Measurable security programs** that support regulatory compliance.

The healthcare page does not discuss ransomware or GenAI specifically [S1]. GenAI requirements in healthcare therefore draw on product documentation and regulation rather than PANW's industry marketing.

### The GenAI and DLP angle

- **PHI in prompts.** The core healthcare GenAI risk is staff pasting PHI, such as notes, images or claim data, into public GenAI tools. Legal commentary generally treats an AI vendor that receives, creates, maintains or transmits PHI for a covered entity as a **business associate**, which requires a BAA before PHI reaches the tool [S7]. Contracts should spell out permitted use, including any use for model training [S8].
- **Practical consequence.** Where a GenAI tool is not covered by a BAA, the requirement is usually to block or redact PHI before it is submitted. That points to inline DLP on web and SaaS traffic and to GenAI app controls (see products/enterprise-dlp.md and the AI Access Security files).
- **Scale of the problem across industries.** PANW telemetry shows GenAI-related DLP incidents up 2.5x in early 2025, at 14% of all SaaS data security incidents [S9]. This is not healthcare-specific.

## Regulatory drivers (see compliance/hipaa.md)

| Item | Relevance | Date | Source |
|---|---|---|---|
| HIPAA Privacy and Security Rules | Safeguards for ePHI and business associate obligations | in force | [S7] |
| Proposed HIPAA Security Rule update (NPRM) | Would make encryption of ePHI at rest and in transit **required** rather than "addressable", require MFA, and require a written technology asset inventory and network map reviewed at least annually | Published Jan 6, 2025; comments closed Mar 7, 2025 | [S2][S3][S4] |
| Change Healthcare breach | About 192.7 million individuals affected, per the company's revised count reflected on the OCR breach portal (2025). It is the reference event for third-party and ransomware risk in U.S. healthcare | revised 2025 | [S6]; the HHS FAQ [S5] still showed the 500 placeholder as of Mar 2025 |

The proposed rule's final status was not confirmed during research (see Open questions).

## PANW products positioned for healthcare

From the healthcare page [S1]:
- **Medical IoT Security**: discovering, assessing and protecting connected medical devices.
- **Cortex XDR**, to see all care devices in one view and for detection and response.
- **Prisma Access** for remote users and telemedicine (linked from navigation).
- **Advanced Threat Prevention** (shown in a page banner, not healthcare-specific).
- Resource cited: the 2023 Gartner Market Guide for Medical Device Security Solutions (no figures quoted on the page).

## Named public customers (PANW-published)

| Customer | One-line summary | Source |
|---|---|---|
| BayCare Health System | Monitors 33,000 medical and IoT devices | [S1] |
| Nuffield Health (UK) | Unified network and internet security; automation reduced manual security work | [S1] |
| AZ Vesalius (Belgium) | Full visibility across integrated enforcement points | [S1] |
| Southern Nevada Health District | Moved about 400 staff to remote work within two weeks; cites HIPAA compliance | [S1] |
| Mayo Clinic | Featured in a video on the page; no further detail given | [S1] |

## Practitioner feedback relevant to healthcare

One PeerSpot review summary of Prisma Access notes "compatibility gaps with healthcare applications" as an area for improvement [S10]. This is a single aggregated user-review signal, not a documented product limit, but it is worth testing during proofs of concept with clinical applications.

## Implications for requirement analysis

- Requirements should name the data types that must never reach public GenAI tools: PHI identifiers, medical record numbers, insurance member IDs, and clinical images. They should also state whether the organization has BAA-covered GenAI tools that are sanctioned [S7][S8].
- Encryption, MFA and asset inventory are likely to become explicit requirements if the HIPAA NPRM is finalized [S2][S3]. Customers often write them into RFPs ahead of time.
- Medical devices and OT-like clinical systems are usually a separate track from GenAI DLP, but they are often bundled into the same platform deal [S1].

## Open questions / not verified

- **Status of the HIPAA Security Rule NPRM:** I found no confirmation that it has been finalized as of November 2026. Treat its provisions as proposed.
- **Change Healthcare figure:** the HHS FAQ [S5] still listed the initial placeholder when last updated in March 2025, while HIPAA Journal [S6] reports the 192.7 million figure on the OCR portal. Check the OCR breach portal directly before quoting it.
- The hospital penetration claims [S1] have no stated source except the Newsweek footnote.
- I found no PANW-published healthcare case study specifically about GenAI DLP.
- Whether PANW signs BAAs for Prisma Access or Enterprise DLP is not confirmed here; check product compliance documentation.
