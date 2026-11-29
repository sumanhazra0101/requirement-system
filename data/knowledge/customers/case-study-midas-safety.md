---
doc_id: customers-case-study-midas-safety
title: "Case study: Midas Safety — Prisma SASE for a multi-country glove manufacturer across South Asia"
collection: customers
summary: "Midas Safety, a private-label safety-glove manufacturer with 17 locations including India, Pakistan, Bangladesh and Sri Lanka, consolidated multi-vendor tools onto Prisma SASE (Prisma Access, Prisma SD-WAN, ADEM) with Cortex XDR. The vendor reports an 85% fall in malicious DNS requests and a 25% cut in WAN circuit costs, and the customer cites cloud and GDPR compliance across geographies."
as_of: 2025-07-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Prisma SASE shields Midas Safety with a unified cloud platform, enriching the user experience", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/prisma-sase-shields-midas-safety-with-a-unified-cloud-platform-enriching-the-user-experience", date: "2025-07"}
  - {id: S2, title: "About Us", publisher: "Midas Safety", url: "https://www.midassafety.com/about-us/", date: "accessed 2026-11-29"}
---

# Case study: Midas Safety

## At a glance

| Field | Detail |
|---|---|
| Customer | Midas Safety [S1] |
| Industry | Manufacturing (private-label hand protection / safety gloves) [S1] |
| Region | APAC / South Asia operations (Bangladesh, India, Pakistan, Sri Lanka, plus China, Singapore, Canada; remote offices in China, Russia, Malaysia) [S1]; company founded in 1979 with a sales office in Toronto, Canada [S2] |
| Scale | 17 locations; supplies more than 50 countries; described as the second-largest OEM glove manufacturer in the world [S1][S2] |
| Products | Prisma SASE: Prisma Access, Prisma SD-WAN (ION devices), ADEM; Cortex XDR [S1] |
| Headline outcomes (vendor-published) | 85% decrease in malicious DNS requests (16,000 to 2,500); 25% reduction in WAN circuit costs; "0 gaps" in user experience [S1] |
| Published | July 2025 [S1] |

## Location cross-check

The vendor story's customer details list Sri Lanka as the country [S1], while Midas Safety's own site places its founding sales office and contact address in Toronto, Canada, with factories in Asia [S2]. Both are reported; the story does not claim Sri Lanka is the headquarters.

## Problem

- Multiple security tools from multiple vendors, complex to manage, especially at remote sites [S1].
- Remote offices without secure firewalls, relying on simple VPNs back to the data centre; remote work rose by as much as 70% during the pandemic [S1].
- VPN load raised security and privacy concerns, with gaps when employees switched networks [S1].
- Growing need for cloud compliance and adherence to **local data protection laws** across countries [S1].
- Inconsistent user experience across locations [S1].

## Products and deployment approach

- Moved to a SASE model converging networking and security into one cloud-delivered service [S1].
- **Prisma SD-WAN on ION devices** replaced MPLS and traditional customer-premises equipment, with application-specific load balancing, WAN prioritisation and automatic failover [S1].
- **Prisma Access** gives remote workers access from anywhere on any device with least-privilege, continuously verified access [S1].
- **ADEM** provides a unified view of user experience across remote sites and branches [S1].
- **Cortex XDR** is in use and described by the customer as integrating well with the SASE environment [S1].

No deployment timeline is given; the DNS metrics cover June 2023 to December 2024 [S1].

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Malicious DNS requests | Down 85%, from 16,000 to 2,500 (June 2023 to December 2024) [S1] |
| WAN data circuit costs | Down 25% (summary calls it "network costs") [S1] |
| User experience gaps | 0; a secondary line takes over automatically if the primary fails [S1] |
| Compliance | Customer reports cloud compliance and GDPR compliance across geographies [S1] |

## Open questions / not verified

- Employee count is not published by either source.
- Headquarters country is ambiguous between the vendor story (Sri Lanka listed) and the company site (Toronto).
- "Second-largest OEM glove manufacturer" is the vendor story's description and was not independently verified.
- How GDPR compliance is achieved, and by which controls, is not explained.
