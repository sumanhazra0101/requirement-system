---
doc_id: customers-case-study-medquest-imaging
title: "Case study: MedQuest Imaging — Prisma SASE, SD-WAN and Strata Cloud Manager for an M&A-driven healthcare network"
collection: customers
summary: "MedQuest Imaging, a US operator of diagnostic imaging centres with about 5,000 employees, expanded a decade-long NGFW relationship into Prisma SASE (Prisma Access and Prisma SD-WAN) managed through Strata Cloud Manager while exiting its data centre for AWS. The vendor reports a projected $5.7M three-year ROI, 83% faster site onboarding and about $50,000 a month in circuit savings, with the architecture positioned as supporting HIPAA, SOC 2 and NIST compliance."
as_of: 2026-04-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "MedQuest accelerates M&A and modernizes security with Palo Alto Networks", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/medquest-accelerates-m-a-and-modernizes-security-with-palo-alto-networks", date: "2026-04"}
---

# Case study: MedQuest Imaging

## At a glance

| Field | Detail |
|---|---|
| Customer | MedQuest Imaging [S1] |
| Industry | Healthcare (diagnostic imaging centres) [S1] |
| Region | United States [S1] |
| Scale | 5,000 employees; growth via M&A, joint ventures and health-system partnerships [S1] |
| Products | Prisma SASE (Prisma Access, Prisma SD-WAN with ION devices), Strata Cloud Manager, Next-Generation Firewalls [S1] |
| Partner | CDW (pre-configured hardware before shipping to sites) [S1] |
| Headline outcomes (vendor-published) | $5.7M projected three-year ROI; 83% faster site onboarding; ~50% faster network incident resolution; ~$50,000/month circuit savings; 18 new centres onboarded in one month [S1] |
| Published | April 2026 [S1] |

## Problem

- A hub-and-spoke MPLS network was costly, slow to provision and a bottleneck to acquisition-led growth; provisioning a single site took three months or more [S1].
- All traffic was backhauled to a central data centre, adding latency to clinical applications [S1].
- IT had a firm deadline to exit its on-premises data centre and move more than 300 resources to AWS without disrupting clinical workflows [S1].
- Root-cause diagnosis was slow, sometimes waiting on engineers in other time zones [S1].

## Products and deployment approach

- **Starting point:** about ten years as an NGFW customer, using firewalls to set security baselines across imaging centres [S1].
- **Prisma SD-WAN** replaced MPLS with broadband direct internet access and application-defined routing, using ION devices with zero-touch provisioning; CDW pre-configured hardware [S1].
- **Prisma Access** replaced shipping hardware appliances to remote workers, with remote access tied to user identity rather than device or IP [S1].
- **Strata Cloud Manager** consolidated several consoles, letting MedQuest decommission on-premises management hardware [S1].
- **Security model:** identity-based Zero Trust access, east-west segmentation, centralised policy, deep packet inspection and centralised logging for Internet of Medical Things devices, and automatic discovery of imaging assets with Zero Trust profiles to contain a compromised device [S1].

## Stated outcomes

| Metric (as published) | Value |
|---|---|
| Return on investment | $5.7M over three years (described in the body as projected total benefit) [S1] |
| Site onboarding speed | 83% faster than the legacy process [S1] |
| Network incident resolution | ~50% faster [S1] |
| Circuit cost savings | ~$50,000 per month after leaving MPLS [S1] |
| New centres onboarded | 18 in one month [S1] |
| Operational resiliency | "100%" (headline figure, not defined) [S1] |

The CIO is quoted: "It's the most secure environment I've ever led." [S1]

## Compliance angle

The story says the architecture supports a path toward SOC 2, HIPAA and NIST compliance [S1]. It is phrased as a path, not as an attestation or audit result.

## Open questions / not verified

- Total site count is not published.
- The $5.7M ROI is a projection; methodology is not described.
- "100% operational resiliency" is undefined.
- Whether MedQuest uses Medical IoT Security (listed as a product link on the page) is not stated.
