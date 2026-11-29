---
doc_id: customers-industry-telecom
title: "Industry profile: telecommunications and service providers (5G, managed security)"
collection: customers
summary: "Telecom operators matter to Palo Alto Networks in two ways. They are end-customers who protect their own mobile and 5G networks with high-throughput NGFWs, and they are channel partners who resell managed SASE and Prisma SASE 5G to enterprises. Covers PANW's service-provider offers, named operators (UScellular, Singtel, AT&T, Deutsche Telekom, Orange and others), the Salt Typhoon hardening guidance, and the large Q4 FY2026 telecom deal."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Palo Alto Networks Form 10-K for fiscal year ended July 31, 2026", publisher: "U.S. SEC (EDGAR)", url: "https://www.sec.gov/Archives/edgar/data/0001327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S2, title: "5G for Service Providers (Prisma SASE 5G page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase/5G-for-service-providers", date: "accessed 2026-11-29"}
  - {id: S3, title: "Palo Alto Networks Prisma SASE 5G: Enabling Service Providers to Offer Best-in-Class Protection for the 5G Era", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-prisma-sase-5g--enabling-service-providers-to-offer-best-in-class-protection-for-the-5g-era", date: "2025-03-03"}
  - {id: S4, title: "UScellular and Palo Alto Networks Join Forces to Secure 5G", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2024/12/uscellular-and-palo-alto-networks-secure-5g/", date: "2024-12-16"}
  - {id: S5, title: "Service Providers (partner page)", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/partners/service-providers", date: "accessed 2026-11-29"}
  - {id: S6, title: "Palo Alto Networks Q4 FY2026 earnings coverage", publisher: "SDxCentral", url: "https://www.sdxcentral.com/news/palo-alto-networks-earnings-highlight-sase-and-network-security-wins/", date: "2026-09-03"}
  - {id: S7, title: "Enhanced Visibility and Hardening Guidance for Communications Infrastructure", publisher: "CISA, NSA, FBI and international partners", url: "https://cisa.gov/resources-tools/resources/enhanced-visibility-and-hardening-guidance-communications-infrastructure", date: "2024-12-04"}
  - {id: S8, title: "Salt Typhoon cyberattacks: new federal cybersecurity guidelines for telecoms", publisher: "Perkins Coie", url: "https://perkinscoie.com/insights/update/salt-typhoon-cyberattacks-new-federal-cybersecurity-guidelines-telecoms", date: "2024-12"}
  - {id: S9, title: "AT&T and Palo Alto Networks strategic agreement on secure connectivity for business customers", publisher: "AT&T Newsroom", url: "https://about.att.com/story/2025/palo-alto-networks-dynamic-defense.html", date: "2025-04-29"}
  - {id: S10, title: "Palo Alto Networks Q1 FY2027 earnings call transcript coverage", publisher: "TradingKey", url: "https://www.tradingkey.com/news/transcripts/262311927-", date: "2026-11-18"}
  - {id: S11, title: "Managed Security Services Provider program / MSSP Path at a Glance", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/content/dam/pan/en_US/partners/managed-security-service-providers/mssp-path-at-a-glance.pdf", date: "accessed 2026-11-29"}
---

# Industry profile: telecommunications and service providers (5G, managed security)

## Two roles: customer and channel

1. **End-customer.** "Service providers" is one of PANW's three end-customer types, and telecommunications is one of its named industries [S1]. PANW says its firewalls scale up to "large-scale data centers and service providers" [S1].
2. **Channel partner.** Service providers and MSSPs are among PANW's named partner types [S1]. Operators package PANW technology as managed SASE, managed firewall, or 5G security for their own enterprise customers [S2][S5].

For a GenAI DLP requirement, the second role matters most. An enterprise may get Prisma SASE, and therefore its DLP and GenAI controls, as a managed service from its carrier rather than directly from PANW.

## Operators as end-customers: protecting the network

**UScellular** is the clearest PANW-published operator example (blog dated Dec 16, 2024) [S4]:
- It uses **PA-7080** NGFWs in Gi-LAN environments, managed through Panorama across multiple sites.
- Its drivers were protecting LTE and 5G networks against growing threats, an attack surface widened by 5G and IoT/OT devices, and more network complexity. Its VP of enterprise infrastructure and security said "it's imperative to build security into our networks from the ground up" [S4].
- Expected benefits included five-nines availability for mission-critical and emergency services, scalability, and lower operating overhead and total cost of ownership. These were stated as goals, not measured outcomes [S4].

**Large telecom deal.** In Q4 FY2026, PANW disclosed a **$126M deal with an unnamed telecom provider**. SDxCentral described it as a full network-security platformization led by SASE and NGFW [S6].

## Operators as channel: managed SASE and Prisma SASE 5G

**Prisma SASE 5G**, announced March 3, 2025, ahead of MWC [S3]:
- A cloud-delivered Zero Trust offer that mobile network operators (MNOs) and multiple-system operators (MSOs) sell to their enterprise customers [S2][S3].
- It plugs into operator 5G networks through a SASE cloud interconnect "with minimal infrastructure changes" [S2][S3].
- It uses the operator's **SIM-based authentication**. Policy can be set per user or per device using 5G identifiers such as IMSI and IMEI [S2][S3].
- It inspects traffic leaving the 5G network for internet, SaaS and private apps, using Prisma SASE services (Advanced URL Filtering, Advanced Threat Prevention, DNS Security) [S2].
- The pitch to operators is new revenue streams and higher ARPU [S2].

**Named operators and partners**

| Operator / partner | Role described by PANW | Source |
|---|---|---|
| Singtel | SASE partner, adding "Unified SASE Convergence" to its enterprise suite (CUBE network solutions) | [S3] |
| NTT DATA | Private 5G plus NGFW for IT/OT visibility | [S3] |
| Telenor | Open Lab using PANW technology for zero-touch network slicing orchestration | [S3] |
| Nokia | NGFW integration for OT perimeter security | [S3] |
| AT&T | Strategic agreement (Apr 29, 2025) to provide secure connectivity for business customers | [S9] |
| Bell | Managed service for visibility and security of public-cloud workloads | [S5] |
| Deutsche Telekom, T-Mobile | Highlighted for SASE-based offers | [S5] |
| AT&T, Bell, BT, CBTS, Deutsche Telekom, Lumen, Orange, T-Mobile, Verizon, Vodafone | Listed on PANW's service-provider partner page | [S5] |

The MSSP partner path has four levels: Registered, Innovator, Platinum and Diamond [S11].

## What telecom organizations typically need

- **Carrier-grade throughput and availability** for core and Gi/SGi-LAN inspection [S4].
- **Visibility and hardening against nation-state intrusions.** After the Salt Typhoon campaign, CISA, NSA, FBI and international partners issued guidance on Dec 4, 2024 for communications infrastructure. It has two themes, **strengthening visibility** (including packet capture and logging) and **hardening devices**, plus a Cisco-specific section, because the actors exploited Cisco features and defaults [S7][S8].
- **Monetizable managed services** that can be offered to enterprise and SMB customers [S2][S5].
- **Securing AI traffic.** On the Q1 FY2027 call, PANW said agentic AI traffic on its SASE platform was up about 9x year on year [S10]. Coverage of the Q4 FY2026 call cited 9x growth over nine months [S6].

### The GenAI and DLP angle

- Operators hold large volumes of subscriber data, such as CDRs, location data, and identity and billing records, as well as network configuration. Internally, the GenAI DLP requirement is the same as in other enterprises: keep subscriber PII and network secrets out of public GenAI tools. This is analyst inference; no source here gives telecom-specific leakage data.
- When operating as a channel, operators need **multi-tenant** management and per-customer policy, so they can offer GenAI app controls and DLP to many enterprise tenants [S2]. Confirm the multi-tenant capabilities in the product documentation.

## Regulatory context

- U.S.: the CISA/NSA/FBI hardening guidance above [S7][S8] is guidance, not regulation.
- EU: telecom providers fall under NIS2. I did not verify the Annex and sector classification here; see compliance files.
- Privacy laws (GDPR, India's DPDP Act and others) cover subscriber data. See the compliance collection.

## Implications for requirement analysis

- Clarify early whether the customer wants a **direct** PANW deployment or a **carrier-managed** service [S2][S5]. This affects who owns DLP policy, where logs reside, and who signs data processing terms.
- For operators as end-customers, availability and throughput requirements dominate [S4]. GenAI DLP is a corporate-IT requirement, separate from network-core protection.

## Open questions / not verified

- I could not confirm the identity of the $126M Q4 FY2026 telecom customer, or whether the deal displaced incumbent proxy vendors [S6]. One search summary claimed proxy displacement, but no primary text confirmed it, so it is dropped.
- I could not open the AT&T newsroom release [S9]; the product name and scope come from search snippets only.
- NIS2 classification of telecom providers was not verified in this file.
- No PANW-published operator case study was found on GenAI DLP.
- I found no confirmation of which operators currently sell Prisma SASE 5G commercially, beyond the March 2025 partner statements [S3].
