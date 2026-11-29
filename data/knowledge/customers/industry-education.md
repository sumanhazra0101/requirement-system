---
doc_id: customers-industry-education
title: "Industry profile: education (K-12 and higher education)"
collection: customers
summary: "What schools, districts and universities need from Palo Alto Networks: protecting student and staff data with small security teams, content filtering and CIPA compliance, E-Rate funding, secure access for large and changing user populations, and managing student and staff use of GenAI. Covers FERPA/COPPA context, the PowerSchool breach, CISA's K-12 recommendations, and PANW-published education customers (Alameda County Office of Education, Los Rios, Cardiff University and others)."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Cybersecurity for K-12 (industry page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/education/k-12", date: "accessed 2026-11-29"}
  - {id: S2, title: "Public Sector cybersecurity (industry page, Education tab)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/industry/public-sector", date: "accessed 2026-11-29"}
  - {id: S3, title: "Cardiff University secures modern threats with platformization (case study)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/cardiff-university-secures-modern-threats-with-platformization", date: "2026-07"}
  - {id: S4, title: "Protecting Our Future: Partnering to Safeguard K-12 Organizations from Cybersecurity Threats", publisher: "CISA", url: "https://www.cisa.gov/resources-tools/resources/protecting-our-future-partnering-safeguard-k-12-organizations", date: "2023-01-24"}
  - {id: S5, title: "Children's Online Privacy Protection Rule (final rule)", publisher: "Federal Register / FTC", url: "https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule", date: "2025-04-22"}
  - {id: S6, title: "PowerSchool begins notifying students and teachers after massive data breach", publisher: "TechCrunch", url: "https://techcrunch.com/2025/01/28/powerschool-begins-notifying-students-and-teachers-after-massive-data-breach", date: "2025-01-28"}
  - {id: S7, title: "PowerSchool hacker claims they stole data of 62 million students", publisher: "BleepingComputer", url: "https://www.bleepingcomputer.com/news/security/powerschool-hacker-claims-they-stole-data-of-62-million-students/", date: "2025-01"}
  - {id: S8, title: "University of Sunderland / Canterbury Christ Church University case studies (higher education)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/canterbury-christ-church-university", date: "accessed 2026-11-29"}
  - {id: S9, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S10, title: "GenAI's Impact: Surging Adoption and Rising Risks in 2025", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/06/genais-impact-surging-adoption-rising-risks/", date: "2025-06-05"}
---

# Industry profile: education (K-12 and higher education)

## Position of education in PANW's base

Education is the first industry listed among PANW's end-customer industries in the FY2026 10-K [S9]. On PANW's website, education sits under the public-sector page, alongside federal and state and local government [S2], and K-12 also has its own page [S1].

## What education customers typically need

**PANW's framing, public sector page, Education tab** [S2]:
- "Secure and compliant learning environments."
- Secure access for students and staff from anywhere.
- Visibility over connected devices.
- Compliance with cybersecurity frameworks.

**PANW's framing, K-12 page** [S1]:
- Solutions that give "customized management and compliance across the digital estate".
- Protecting sensitive student and staff data.
- Defending against ransomware and extortion, with Unit 42 research cited.
- Working within "workforce, time, and effort constraints". PANW claims automation of "over 90% of monitoring and response", a vendor claim with no cited source.
- Keeping students away from inappropriate content and enforcing internet-use policies.

**CISA's recommendations for K-12** (report of Jan 24, 2023, required by the K-12 Cybersecurity Act of 2021) [S4]:
1. Invest in the highest-impact security measures, using CISA's Cybersecurity Performance Goals and the NIST CSF, and move from on-premises to cloud-native services where possible.
2. The second recommendation was not confirmed in the sources reviewed.
3. Share information and build relationships with outside groups, such as MS-ISAC or K12 SIX, and with CISA and FBI field staff.

The report also calls for leadership involvement and procurement expectations for vendors [S4].

### The GenAI and DLP angle

- Students and staff use public GenAI tools widely. For schools the DLP concern is mostly **student records**: grades, special-education and health data, and identifiers. These are covered by FERPA and, for children under 13 using online services, COPPA.
- Higher education adds research data, which may be export-controlled or sponsor-confidential, and a mixed population of managed and unmanaged (BYOD) devices.
- Typical requirements are: allow approved GenAI tools for teaching; block or coach on uploads of student records; apply age-appropriate content controls; and cover unmanaged devices through browser-based or agentless controls. These requirement patterns are analyst inference. PANW's K-12 page does not discuss GenAI [S1].
- Across PANW's customer telemetry, GenAI-related DLP incidents rose 2.5x in early 2025 [S10]. That figure is cross-industry.

## Regulatory and funding context (see compliance collection)

| Item | Relevance | Date | Source |
|---|---|---|---|
| CIPA (Children's Internet Protection Act) | Internet-safety and filtering policy. PANW publishes a CIPA compliance datasheet | ongoing | [S1] |
| E-Rate | PANW says its NGFWs and associated SD-WAN and malware-prevention services are E-Rate eligible | page accessed Nov 2026 | [S1] |
| COPPA Rule amendments (FTC) | Finalized Jan 16, 2025; published Apr 22, 2025; effective June 23, 2025; compliance generally required by Apr 22, 2026. The FTC did **not** finalize its proposed ed-tech/school-authorization changes, to avoid conflict with possible FERPA changes | 2025 to 2026 | [S5] |
| FERPA | Federal student-records privacy law. Not mentioned on PANW's K-12 page | ongoing | [S1][S5] |

## Threat context: the PowerSchool breach

PowerSchool, a widely used student-information-system vendor, suffered a breach disclosed in late December 2024 and began notifying affected people in January 2025 [S6]. The attacker claimed data on about **62.5 million students and 9.5 million teachers**, but PowerSchool has not confirmed these figures [S6][S7]. The incident shows that third-party ed-tech platforms holding student data are a major exposure, which strengthens SaaS security and data-governance requirements.

## PANW products positioned for education

From the K-12 page [S1]: ML-powered NGFWs with SD-WAN; Advanced Threat Prevention, Advanced URL Filtering, Advanced WildFire and Advanced DNS Security; Enterprise IoT Security; Strata Cloud Manager and PAN-OS; Cortex XSIAM and Cortex XDR; and Unit 42 services. Free offers include a K-12 Cybersecurity Reference Blueprint and a Security Lifecycle Review [S1].

## Named public customers (PANW-published)

| Customer | Segment | Summary | Source |
|---|---|---|---|
| Alameda County Office of Education (California) | K-12 | Blocks threats across 18 school districts; flexible school-level policies; protection from inappropriate content | [S1] |
| Los Rios Community College District (California) | Community college | 13,000 endpoints secured across 16 locations in 5 counties | [S2] |
| Cardiff University (UK) | Higher ed | Over 15,000 users and endpoints in Wales and Kazakhstan. Replaced four endpoint tools; uses NGFW, **Prisma Browser**, cloud-delivered security services, Cortex XDR/XSOAR and Unit 42 MDR. 99.99% of 468,000 security cases auto-resolved over two months; Cortex XDR on 10,000 endpoints in 20 days | [S3] |
| Canterbury Christ Church University (UK) | Higher ed | Panorama and Prisma Access; next phase to add the latest NGFWs and Prisma Access | [S8] |

## Implications for requirement analysis

- Small security teams and tight budgets are the norm [S1][S4]. Requirements should favor automation, managed detection and response, and controls that are simple to operate.
- Student populations are large and change every year. Identity-based policy and unmanaged-device coverage matter [S2]. Cardiff's use of Prisma Browser is a published example of a browser-based control in education [S3].
- In the U.S., E-Rate eligibility [S1] can affect which components a district buys. Confirm with the USAC eligible services list for the funding year.

## Open questions / not verified

- I did not confirm CISA's second recommendation, and the wording of the other two comes from secondary summaries. Check the report PDF [S4].
- **PowerSchool totals** (62.5M students, 9.5M teachers) are attacker claims repeated by media, not confirmed by PowerSchool [S6][S7].
- The Canterbury Christ Church summary [S8] comes from search snippets; the University of Sunderland story (Prisma Access as remote-access VPN, 27,000+ students) was seen only in snippets and is not cited above.
- No PANW-published education case study specifically on GenAI DLP was found.
- E-Rate eligibility of specific SKUs was not verified against USAC.
