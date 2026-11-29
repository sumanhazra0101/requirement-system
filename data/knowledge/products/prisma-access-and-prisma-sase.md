---
doc_id: products-prisma-access-sase
title: "Prisma Access and Prisma SASE: architecture, connection methods, licensing and limits"
collection: products
summary: "Prisma Access is Palo Alto Networks' cloud-delivered security service (SWG, ZTNA, FWaaS, CASB) for mobile users and branches, sold with Prisma SD-WAN and Prisma Browser as the Prisma SASE platform. This document covers its components, connection methods, management options (Strata Cloud Manager vs Panorama), license editions and add-ons (including Enterprise DLP, AI Access Security and SaaS Security), data-processing locations and documented limits."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Prisma Access Overview", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-overview", date: "2026-11-29 (retrieved)"}
  - {id: S2, title: "Your Prisma Access License", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/activation-and-onboarding/your-prisma-access-license", date: "2026-11-29 (retrieved)"}
  - {id: S3, title: "All Available Apps and Services (Prisma Access)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/your-prisma-access-license/all-available-apps-and-services", date: "2026-11-29 (retrieved)"}
  - {id: S4, title: "Explicit Proxy Guidelines", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-mobile-users/mobile-users-explicit-proxy/explicit-proxy-guidelines", date: "2026-11-29 (retrieved)"}
  - {id: S5, title: "Prisma Access and Associated Services Processing Locations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-overview/list-of-prisma-access-locations/prisma-access-and-associated-services-processing-locations", date: "2026-11-29 (retrieved)"}
  - {id: S6, title: "Prisma SD-WAN CloudBlades Integration with Prisma Access", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-sd-wan/cloudblades/prisma-access-integrations/prisma-sd-wan-cloudblades-integration-with-prisma-access", date: "2026-11-29 (retrieved)"}
  - {id: S7, title: "Prisma SASE product page", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/sase", date: "2026-11-29 (retrieved)"}
  - {id: S8, title: "Form 10-K for the fiscal year ended July 31, 2026", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S9, title: "Palo Alto Networks Bolsters SASE Capabilities for Modern Workplace", publisher: "Palo Alto Networks press release", url: "https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-bolsters-sase-capabilities-for-modern-workplace", date: "2025-04-28"}
  - {id: S10, title: "Palo Alto Networks Reports Fiscal First Quarter 2027 Financial Results", publisher: "Palo Alto Networks press release (PR Newswire mirror on Placera)", url: "https://www.placera.se/pressmeddelanden/palo-alto-networks-reports-fiscal-first-quarter-2027-financial-results-20261118", date: "2026-11-18"}
  - {id: S11, title: "Palo Alto Networks Q1 FY2027 earnings call transcript", publisher: "TradingKey (third-party transcript)", url: "https://www.tradingkey.com/news/transcripts/262311927-", date: "2026-11-18"}
  - {id: S12, title: "Strata Cloud Manager Licenses: Essentials and Pro", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/strata-cloud-manager/activation-and-onboarding/strata-cloud-manager-licenses-and-support/strata-cloud-manager-essentials-and-pro", date: "2026-11-29 (retrieved)"}
  - {id: S13, title: "Explicit Proxy Locations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-overview/list-of-prisma-access-locations/supported-explicit-proxy-locations", date: "2026-11-24 (site updated)"}
  - {id: S14, title: "Mobile Users: Explicit Proxy", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-mobile-users/mobile-users-explicit-proxy", date: "2026-11-24 (site updated)"}
  - {id: S15, title: "PAC File Guidelines", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-mobile-users/mobile-users-explicit-proxy/pac-file-guidelines", date: "2026-11-24 (site updated)"}
  - {id: S16, title: "Configure Proxy Chaining on Prisma Access Explicit Proxy", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-mobile-users/mobile-users-explicit-proxy/configure-proxy-chaining-on-prisma-access-explicit-proxy", date: "2026-11-24 (site updated)"}
  - {id: S17, title: "GlobalProtect in Proxy Mode", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/prisma-access/administration/prisma-access-mobile-users/mobile-users-explicit-proxy/agent-based-proxy-globalprotect-proxy-mode.html", date: "2026-11-24 (site updated)"}
---

# Prisma Access and Prisma SASE

## What Prisma Access is

Prisma Access is Palo Alto Networks' cloud-delivered security service. The vendor operates the security infrastructure, so customers do not deploy firewalls at branches or colocation sites, and policy applies to users "at headquarters, office branches, and on the road" [S1]. The service inspects traffic on all ports. It applies threat prevention, malware prevention, URL filtering, SSL decryption and application-based policy, and sends all logs to Strata Logging Service [S1].

The FY2026 10-K describes Prisma Access as a service that "consolidates point products into a single cloud-delivered solution." It groups Prisma Access, Prisma SD-WAN and Prisma Browser under SASE, inside the company's Network & AI Security offerings [S8].

## Prisma SASE: the platform around Prisma Access

The Prisma SASE product page lists these components [S7]:

| Component | Role |
|---|---|
| Prisma Access | Cloud-delivered security (SWG, ZTNA, FWaaS, CASB functions) |
| Prisma SD-WAN | Branch networking, including a "Zero Trust branch" |
| Prisma Browser | Secure enterprise browser (formerly Prisma Access Browser; see `products-prisma-access-browser`) |
| ADEM | Autonomous Digital Experience Management (digital experience monitoring) |
| App Acceleration | Application performance optimization |
| Enterprise DLP, SaaS Security, Remote Browser Isolation | Data and SaaS protection |
| AI Access Security, Prisma AIRS | Securing employee GenAI use and enterprise AI apps |
| Prisma SASE 5G | Variant for telecom service providers |

The page says Palo Alto Networks is a four-time ("4X") Leader in the Gartner Magic Quadrant for SASE Platforms and for Security Service Edge [S7]. This is the vendor's own claim; see the `market` collection for analyst context.

## Architecture and components

The overview documentation describes these building blocks [S1]:

- **Service infrastructure.** The customer provides a subnet. Prisma Access uses it for an internal network that links remote networks, mobile users and service connections, and routes inside it dynamically.
- **Security processing nodes.** Mobile User SPNs (MU-SPNs) and Remote Network SPNs (RN-SPNs) process traffic. Service Connection Corporate Access Nodes (SC-CANs) connect to data centers. The service "dynamically scales in and out per region" based on where users are.
- **Service connections.** IPsec tunnels from Prisma Access to HQ or data-center resources. They are available only if the license includes them. The docs recommend creating one even without HQ or data-center resources, so that mobile users and remote networks can reach each other.
- **Mobile users.** Three connection methods (next section).
- **Remote networks.** Branch sites secured by cloud-based NGFWs. Branch subnets are reachable via static routes, BGP or both, and all onboarded remote networks are fully meshed.
- **ZTNA Connector.** Gives users access to private apps over an automated tunnel, without customer-built IPsec tunnels or routing. Per the docs, it "does not require any routing from the customer infrastructure" and supports overlapping IP addresses.
- **Strata Logging Service.** An instance is selected during activation. Log traffic does not consume licensed bandwidth.

## Mobile-user connection methods

| Method | What it does | Notes |
|---|---|---|
| GlobalProtect agent | Tunnels device traffic to Prisma Access; supplies Host Information Profile (HIP) data for device-posture policy | Supported on Windows, macOS, iOS, Android, ChromeOS and Linux [S1]; the app must be installed on each endpoint [S2] |
| Explicit proxy | Proxy/PAC-file approach for outbound web traffic; eases migration from legacy proxies | One mobile-user license covers GlobalProtect, explicit proxy or both [S2] |
| Clientless VPN | Access for unmanaged devices | Clientless VPN users count as license units [S2] |

Agentless options also include agentless SAML and Kerberos modes of explicit proxy [S4] and Prisma Browser for unmanaged devices [S7]. The April 2025 SASE release also announced a "Next-Generation Unified SASE Agent," a single agent for SASE use cases [S9].

## Documented limits of explicit proxy

The explicit-proxy guidelines list constraints that matter when sizing a GenAI-DLP rollout for proxy-only users [S4]:

- **Protocols.** Most modes handle only proxy-aware HTTP/HTTPS, not UDP. "Proxy Mode on Agent" with GlobalProtect 6.3.1 supports all TCP traffic. Non-browser desktop apps may therefore need GlobalProtect.
- **HTTP/2.** Decrypted HTTP/2 flows are downgraded to HTTP/1.
- **DNS Security.** DNS Security profiles cannot be applied to explicit-proxy flows. Only domain blocking is available.
- **User-ID.** With SAML, client-app flows get no User-ID, and auth-bypass traffic gets none either.
- **IP affinity.** Apps that need a stable source IP during a session are not supported.
- **External dynamic lists.** Explicit proxy does not fetch on-premises EDLs.
- **Decryption.** Agentless SAML needs decryption so Prisma Access can read the authentication cookie. Without it, the docs warn, the proxy could be abused as an open proxy.
- **Posture and features.** HIP works only in Proxy Mode on Agent. ZTNA Connector, Colo-Connect and site-based licensing are not supported in most modes.
- **Browsers.** Chrome, Edge and Firefox 115 or later are supported, and cookies must stay enabled.

## Explicit proxy: supported locations, PAC files and proxy chaining

**Locations.** Explicit proxy runs in a subset of Prisma Access locations, published as a separate "Explicit Proxy Locations" list rather than as a column in the main locations list. GeoDNS sends each user to the closest enabled explicit-proxy location [S13]. As listed on 29 November 2026 [S13]:

| Region | Explicit-proxy locations |
|---|---|
| Africa, Europe and Middle East (22) | Bahrain, Belgium, Finland, France North, France Southeast, France South, Germany Central, Ireland, Israel, Italy, Netherlands Central, Poland, Qatar, Saudi Arabia, Saudi Arabia West, South Africa Central, South Africa West, Spain Central, Sweden, Switzerland, UAE, UK |
| Asia, Australia and Japan (13) | Australia South, Australia Southeast, China, Hong Kong, Japan Central, Japan South, India North, India South Central, India West, Indonesia, Singapore, South Korea, Taiwan |
| Americas (16) | Brazil South, Chile, Canada Central, Canada East, Canada West, Colombia, Mexico Central, Mexico Northeast, US Central, US East, US Midwest, US Northwest, US South, US Southeast, US Southwest, US Central West |

That is 51 locations, against "more than 100" Prisma Access locations overall [S5]. **Inference:** a customer that must keep web inspection in particular countries and wants to use explicit proxy should check its countries against this list, not the general one. Users in a country with no explicit-proxy location would be sent by GeoDNS to the nearest listed one, possibly in another country.

**How users connect.** Explicit proxy is a cloud secure web gateway connection method licensed under Mobile Users. It targets organisations that already use proxies and PAC files [S14]. The options are GlobalProtect in Proxy Mode, GlobalProtect in Tunnel and Proxy Mode, PAC file with SAML, PAC file with Kerberos, and Forwarding Profiles. With PAC files alone, authentication is Kerberos or SAML [S14]. In GlobalProtect Proxy Mode there is no tunnel: the app follows a PAC file hosted by Prisma Access or by the customer and listens on local port 9999 by default. It needs Prisma Access 5.2 and GlobalProtect 6.2 on Windows or macOS, and can run alongside a third-party VPN [S17].

**PAC files.** Prisma Access hosts one PAC file, in the US. Customers that need the file hosted elsewhere can host their own [S15]. A PAC file is limited to 256 KB, ASCII only, with IPv4 only in PROXY statements. A new upload overwrites the old file, which cannot be deleted. The identity-provider, ACS, portal and gateway domains must be bypassed in the PAC file [S15].

**Proxy chaining.** Prisma Access can act as the downstream proxy and forward to a third-party upstream proxy. Chaining rules match on source IP, user or group (through Cloud Identity Engine) or URL category, and fail open or closed if the upstream proxy is unreachable [S16]. It can add X-Forwarded-For and X-Authenticated-User headers, and needs Prisma Access 5.2.2 with PAN-OS dataplane 11.2.6. PAC-with-Kerberos and remote-network explicit proxy can chain only to cloud upstream proxies [S16]. In the other direction, an on-premises proxy can forward into Prisma Access by pointing it at the explicit-proxy URL [S4].

**Coverage.** Agentless explicit proxy covers internet and SaaS traffic only. Proxy Mode on Agent and Prisma Browser also cover private apps, and are the only modes that support IPv6 [S4]. Explicit proxy is cloud only; for an on-premises proxy, the docs point to the PAN-OS web proxy [S4].

## Prisma SD-WAN

Prisma SD-WAN pairs a cloud controller with ION data-plane devices at customer sites. The controller, not the device, is the source of truth for policy [S6]. ION sites connect to Prisma Access through the "Prisma Access for Networks" CloudBlade, which comes in two models [S6]:

- **Panorama-managed.** ION software 5.1.9 or later.
- **Cloud-managed.** The SD-WAN and Prisma Access tenants sit under the same tenant service group (TSG). Recommended ION version is 5.4.3 or higher, with 5.1.9 the minimum. The integration needs Prisma Access for Networks 2.1.1 or later with Aggregate Bandwidth Licensing.

The April 2025 release extended App Acceleration to branches through the SD-WAN integration [S9].

## Management: Strata Cloud Manager vs Panorama

Prisma Access is offered as "Managed by Strata Cloud Manager" or "Managed by Panorama" [S1].

- **SCM-managed.** Requires SCM Essentials (free with Prisma Access) or SCM Pro (paid; includes Strata Logging Service) [S2][S12].
- **Panorama-managed.** Requires Panorama with a valid support license and the Cloud Services plugin, with the auth code bound to a licensed Panorama serial number [S2].
- **Choosing a path.** The docs do not compare the two in detail [S1]. Some features differ by management plane: for example, SaaS Security Inline is "built into" the SCM-managed version [S3], and the Enterprise DLP add-on is on by default for Panorama-managed tenants but must be enabled manually for SCM-managed ones (see `products-deployment-licensing-integration`).

## License editions and units

**Units** [S2]:

- One mobile user = one unit. One mobile-user unit covers GlobalProtect, explicit proxy or both, and clientless VPN users also count.
- For remote networks, one unit = 1 Mbps.
- Mobile-user counts are not strictly policed. Unique users are tracked over 30 days, and stricter enforcement may apply if overages persist.

**Editions** (current licensing page) [S2]:

| Edition | Scope | Underlying license | Features listed |
|---|---|---|---|
| Secure Web Gateway (shown as "Business Premium" for existing customers) | Internet and SaaS | Prisma Access Core | Internet/SaaS access, ADEM Core, GenAI visibility/control, SaaS visibility/control, Advanced Threat Prevention, Advanced URL Filtering, Advanced WildFire, Advanced DNS |
| ZTNA | Private apps | Prisma Access Core | Private-app access, ADEM Core, Advanced Threat Prevention, Advanced WildFire |
| Enterprise | All apps | Prisma Access Core, Pro or Platinum | Internet/SaaS access, ADEM Core, GenAI visibility/control, SaaS Inline, Prisma Browser Core, Advanced Threat Prevention, Advanced URL Filtering, Advanced WildFire, Advanced DNS |

If a configuration uses capabilities the edition does not license, Prisma Access removes it and does not enforce it until the customer moves to a supporting edition [S2].

## Add-on licenses relevant to GenAI data loss prevention

The licensing page lists these add-ons [S2]:

- **Data security:** AI Access Security; Data Security (Enterprise DLP / SaaS Security API); Endpoint DLP; Email DLP; Enterprise DLP with Prisma Access; Next-Generation CASB bundle; SaaS Security Inline; SaaS Security Posture Management (SSPM).
- **Browser:** Prisma Browser Core and Prisma Browser Pro.
- **Infrastructure:** Colo-Connect, Interconnect, Private App Access (service connections and ZTNA connectors), Secure Agentless Access.
- **Experience:** App Acceleration, ADEM, SCM Pro.
- **Other:** Remote Browser Isolation, Device Security (IoT), Bring Your Own IP, Traffic Replication, Excess Data Transfer, App Security, Advanced Threat Prevention Plus.

The apps-and-services page describes a CASB bundle that includes SaaS Security Inline, Enterprise DLP Inline, SaaS Security API, DLP API and SSPM. A standalone "Next-Generation CASB-X" license contains the same CASB components [S3].

**Reading this for a GenAI DLP requirement:** The base SWG and Enterprise editions include "GenAI Vis/Control" [S2], which is app-level visibility and control. Content-level inspection of prompts and uploads needs the Enterprise DLP and/or AI Access Security add-ons, or a CASB bundle that includes them [S2][S3]. Products in scope are covered in `products-enterprise-dlp` and `products-ai-access-security`.

## Expiration behavior

After a license expires, the service and log collection keep running for 15 days, but configuration changes are blocked. Instances shut down at 15 days, and instances and tenants are deleted at 30 days [S2].

## Locations and data residency

- **Footprint.** Prisma Access says it offers "a local experience in more than 100 locations worldwide," each mapped to a security compute location. Customers who must keep compute in specific countries can deploy only the locations mapped to those countries [S5].
- **Log storage.** The Strata Logging Service region chosen at activation governs where logging data for associated services is processed. The processing-locations table lists 16 logging regions [S5]. Strata Logging Service must be in the same region as Prisma Access [S2].
- **Processing elsewhere.** Some services process outside the logging region. For example, SCM configuration data for the Netherlands, France, Israel and Saudi Arabia is processed in Germany, Taiwan maps to Singapore, and Canada's SaaS Security Inline processing is in the United States [S5].
- **India.** For an India logging region, SCM configuration, Prisma Access Insights, ADEM and SaaS Security Inline are processed in India, while Device Security is processed in Singapore [S5]. This is relevant to DPDP-sensitive customers (see `compliance` collection).
- **Not covered.** The processing-locations table does not cover Enterprise DLP or AI Access Security [S5]. Their processing location must be confirmed separately.

## Commercial traction (as last reported)

- **Q1 FY2027.** For the quarter ended October 31, 2026, the company reported total revenue of $3.44 billion (+39% y/y) and Next-Generation Security ARR of $9.73 billion (+66% y/y) [S10]. The press-release copy reviewed gives no SASE ARR dollar figure [S10].
- **SASE ARR.** On the earnings call, management said demand "was particularly strong for SD-WAN and secure browser" [S11]. Secondary summaries report SASE ARR growth of 30% y/y, but the transcript reviewed attributes the 30% figure ambiguously. Treat it as unverified.

## Open questions / not verified

- No current SASE ARR dollar figure for Q1 FY2027 was found in primary material. An older ">$1.3B SASE ARR" figure circulates in secondary press and was not used.
- The 30% y/y SASE ARR growth figure for Q1 FY2027 appears only in secondary summaries.
- The exact current number and list of Prisma Access locations and Strata Logging Service regions was not captured. Older pages list fewer regions than the current processing table.
- The GlobalProtect version needed for all-TCP Proxy Mode differs between pages: 6.3.0 [S17] versus 6.3.1 [S4].
- No maximum number of explicit-proxy locations per tenant is documented.
- Where Enterprise DLP and AI Access Security process inspected content (by region) is not in the processing-locations page. Ask Palo Alto Networks or check the DLP docs.
- Prisma Access Pro vs Platinum feature differences were not found in public docs.
- A Prisma Access 6.2 release (June 2026, adding App Security and business-continuity features) appeared only in search snippets and was not verified.
- Gartner "4X Leader" claims are vendor-stated. Exact report years were not checked here.
