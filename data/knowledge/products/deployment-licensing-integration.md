---
doc_id: products-deployment-licensing-integration
title: "Deploying and licensing Enterprise DLP, AI Access Security, SaaS Security and Prisma Access: prerequisites, bundles and integrations"
collection: products
summary: "This document covers how Palo Alto Networks' data-security and GenAI-control products are licensed: as add-ons to Prisma Access or NGFW, as CASB bundles, via Software NGFW credits, or as token-metered Prisma AIRS. It lists what must be in place before activation (Customer Support Portal account, tenant service group, Strata Logging Service, Strata Cloud Manager or Panorama, Cloud Identity Engine) and the documented integration points (Microsoft Purview labels, Entra ID, Cortex XSOAR/XSIAM, ServiceNow). It ends with an activation sequence derived from the docs."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Your Prisma Access License", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/activation-and-onboarding/your-prisma-access-license", date: "2026-11-29 (retrieved)"}
  - {id: S2, title: "All Available Apps and Services (Prisma Access)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/your-prisma-access-license/all-available-apps-and-services", date: "2026-11-29 (retrieved)"}
  - {id: S3, title: "Activate the Enterprise DLP License", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/activation-and-onboarding/activate-the-enterprise-dlp-license", date: "2026-11-29 (retrieved)"}
  - {id: S4, title: "AI Access Security Setup Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/activation-and-onboarding/ai-access-security-setup-prerequisites", date: "2026-11-29 (retrieved)"}
  - {id: S5, title: "Strata Cloud Manager Licenses: Essentials and Pro", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/strata-cloud-manager/activation-and-onboarding/strata-cloud-manager-licenses-and-support/strata-cloud-manager-essentials-and-pro", date: "2026-11-29 (retrieved)"}
  - {id: S6, title: "Software NGFW Credits", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/vm-series/activation-and-onboarding/software-ngfw", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S7, title: "Prisma AIRS Licenses", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-airs/activation-and-onboarding/prisma-airs-licenses", date: "2026-11-29 (retrieved)"}
  - {id: S8, title: "Microsoft Labeling for Office 365 (SaaS Security Data Security)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/saas-security/data-security/microsoft-labeling-for-office-365", date: "2026-11-29 (retrieved)"}
  - {id: S9, title: "Palo Alto Networks Enterprise DLP integration (Cortex XSOAR / XSIAM)", publisher: "Palo Alto Networks (xsoar.pan.dev)", url: "https://xsoar.pan.dev/docs/reference/integrations/palo-alto-networks-enterprise-dlp", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S10, title: "Security Incident Response Integration with Cortex XSIAM by Palo Alto Networks", publisher: "ServiceNow documentation", url: "https://www.servicenow.com/docs/r/aWI6yzr0o7OSh9MJT0Yyxw/sCTT5cVEVV9~tjcqZbo7PQ", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S11, title: "Configure Microsoft Entra ID User Group Mapping in Prisma Access", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/integration/microsoft-integrations-with-prisma-access/configure-azure-ad-user-group-mapping-in-prisma-access", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S12, title: "Prisma Access Overview", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-overview", date: "2026-11-29 (retrieved)"}
  - {id: S13, title: "Form 10-K for the fiscal year ended July 31, 2026", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S14, title: "Configure Prisma Access Browser Data Controls", publisher: "Palo Alto Networks TechDocs", url: "https://origin-docs.paloaltonetworks.com/prisma-access-browser/administration/manage-prisma-access-browser-policy-profiles/configure-prisma-access-browser-data-controls", date: "2026-11-29 (retrieved)"}
  - {id: S15, title: "Prisma Access and Associated Services Processing Locations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/prisma-access/administration/prisma-access-overview/list-of-prisma-access-locations/prisma-access-and-associated-services-processing-locations", date: "2026-11-29 (retrieved)"}
---

# Deployment, licensing and integration

## How Palo Alto Networks sells these products (general terms)

The FY2026 10-K describes the commercial model [S13]:

- **Revenue mix.** Subscriptions and support made up 80% of total revenue in FY2026. Contracts typically run one to five years, and subscriptions usually renew for one-year or longer terms.
- **Channel.** Most sales go through a two-tier indirect channel: distributors sell to resellers, which sell to end customers.
- **Consumption pricing.** A growing share of revenue, including AI-related offerings, is usage-based.
- **Support tiers.** Standard, Premium and Platinum. Cloud offerings include a standard support level.

The 10-K does not describe a named "Flex" licensing program. Software NGFW credits, below, are the documented flexible-consumption mechanism [S6].

## License vehicles at a glance

| Product | How it is licensed | Enforcement points | Source |
|---|---|---|---|
| Prisma Access | Editions (SWG, ZTNA, Enterprise) built on Prisma Access Core/Pro/Platinum; units = users (mobile) or Mbps (remote networks) | Cloud | [S1] |
| Enterprise DLP | Standalone subscription for NGFW; add-on for Prisma Access ("Enterprise DLP with Prisma Access"); selectable in a VM-Series credit deployment profile; included in CASB-X and CASB-PA | NGFW, VM-Series, Prisma Access; also SaaS Security inline, Data Security, Prisma AIRS and Prisma Browser | [S1][S3] |
| AI Access Security | Add-on; also satisfied by CASB-PA, CASB-X, or Prisma Core/Pro; included with a Prisma Browser standalone license | NGFW, Prisma Access (Panorama- or SCM-managed) | [S1][S4] |
| SaaS Security | SaaS Security Inline (add-on); Data Security = Enterprise DLP + SaaS Security API; SSPM; all bundled in the CASB / CASB-X bundles | Inline via Prisma Access/NGFW; API to SaaS tenants | [S1][S2] |
| Endpoint DLP, Email DLP | Separate add-ons | Endpoint agent; email | [S1] |
| Prisma Browser | Core (included in Prisma Access Enterprise) or Pro add-on; or standalone | Browser / extension / mobile app | [S1][S14] |
| Strata Cloud Manager | Essentials free with NGFW and Prisma Access; Pro paid | Management | [S5] |
| Prisma AIRS | BYOL funded by Software NGFW credits; API intercept metered in monthly tokens (1 token = 4 characters) | App/API, AIRS firewall, AI gateway | [S7] |

**Bundles.** The **CASB** bundle for Prisma Access includes SaaS Security Inline, Enterprise DLP Inline, SaaS Security API, DLP API and SSPM. **Next-Generation CASB-X** is a standalone license with the same components [S2]. For a customer that wants GenAI DLP, one of these bundles plus AI Access Security covers inline GenAI prompt and upload inspection, sanctioned-SaaS scanning and posture.

**Edition-level GenAI control.** The Prisma Access SWG and Enterprise editions already list "GenAI Vis/Control" [S1]. That is app-level visibility and control. Content inspection needs the DLP-capable licenses above.

## Prerequisites before activation

| Prerequisite | Applies to | Detail | Source |
|---|---|---|---|
| Customer Support Portal (CSP) account | All | The activating admin's email must match the email that received the activation "magic link" | [S3] |
| Tenant service group (TSG) | Enterprise DLP, AI Access, SD-WAN integration | Panorama and enforcement points must belong to the same TSG; each magic link activates one tenant (pick the child tenant in multi-tenant TSGs) | [S3] |
| Strata Logging Service | Prisma Access, AI Access Security | Required; activate before Prisma Access, in the same region | [S1][S4] |
| SCM Essentials or Pro | Enterprise DLP, AI Access Security, SCM-managed Prisma Access | Enterprise DLP needs SCM Essentials **or** a Panorama support/device-management license; AI Access lists SCM Essentials or Pro for both management modes | [S3][S4][S5] |
| Panorama + plugins | Panorama-managed deployments | Valid support license and Cloud Services plugin for Prisma Access; Enterprise DLP plugin for DLP (5.0.4+ for AI Access); Cloud Services plugin 5.1 for AI Access | [S1][S3][S4] |
| Cloud Identity Engine (CIE) | Identity-based policy | Free, no license needed to start; read-only access to Active Directory | [S1] |
| Infrastructure subnet | Prisma Access | Customer-supplied subnet for the service infrastructure | [S12] |
| PAN-OS minimums | AI Access Security | PAN-OS 11.2.2-h1 with the AI Access Security license; with CASB-PA/CASB-X, PAN-OS 10.2.3 with Prisma Access 5.0, 11.1.0 with 5.1 Preferred, or 11.2.2-h1 with 5.1 Innovation | [S4] |

**Activation caveats** [S3]:

- **Trial licenses.** A trial or EVAL Enterprise DLP license means a new production DLP tenant must be created.
- **Non-TSG-aware accounts.** These cannot associate an enforcement point that already has an active DLP license.
- **Region.** The DLP region defaults to Global for non-FedRAMP accounts. FedRAMP Moderate and High accounts use "United States - Government".

## Activation paths for Enterprise DLP

1. **NGFW (standalone).** Activate from the magic link, choose tenant and region, associate Panorama/NGFW with the TSG, associate Enterprise DLP under Device Associations, and install the Panorama plugin if Panorama-managed [S3].
2. **Prisma Access add-on.** Activate Prisma Access first. The DLP add-on is on by default for Panorama-managed tenants and must be enabled manually for SCM-managed tenants [S3].
3. **VM-Series on credits.** Tick DLP under "Customize Subscription" in the deployment profile, then complete activation as for NGFW [S3].
4. **CASB-X / CASB-PA.** DLP is included; just associate it with the enforcement points [S3].

## Software NGFW credits

- **Scope.** Credits fund VM-Series and CN-Series firewalls and their CDSS subscriptions [S6].
- **Term.** Credits are term-based, from 1 to 5 years, and unallocated credits expire with the term [S6].
- **Deployment profiles.** Admins build profiles in the CSP. Each profile yields an auth code, and credits are deducted only when a firewall is deployed [S6].
- **Prisma AIRS.** AIRS uses the same credit mechanism [S7].

## Integration points (documented)

### Identity

- **Cloud Identity Engine.** CIE supplies user and group attributes to Prisma Access and NGFW policy [S1].
- **Microsoft Entra ID.** Prisma Access documents Entra ID user-group mapping through CIE, so DLP and AI-access rules can target groups [S11].
- **Okta and other IdPs.** Explicit-proxy authentication supports any SAML 2.0 IdP or CIE (see `products-prisma-access-sase`). No Palo Alto Networks page specific to Okta group sync was reviewed.

### Microsoft Purview / MIP sensitivity labels

SaaS Security Data Security can **read** Microsoft Purview sensitivity labels and **apply** them to files in Office 365 [S8].

- **Requirements.** A Data Security license (or CASB-X/CASB-PA) plus SCM. Labels must already be published in Purview, and the Office 365 connector must be authorized. Labels sync every 24 hours [S8].
- **Supported file types.** Office formats and PDF [S8].
- **Constraints** [S8]:
  - labels with encryption settings cannot be applied through the API;
  - a policy cannot both quarantine and label a file;
  - labeling runs asynchronously through Microsoft Graph.
- **Quotas.** 25,000 labels per day for recent files and 5,000 per day for older files [S8].

This is an API-side (data-at-rest) integration. This review found no documentation that inline Enterprise DLP on Prisma Access reads MIP labels on uploads (see Open questions).

### SOC tooling (Cortex XSOAR / XSIAM, ServiceNow)

- **Cortex XSOAR / XSIAM.** A Palo Alto Networks Enterprise DLP content pack for Cortex XSOAR and XSIAM fetches DLP incidents as a long-running integration and can push end-user feedback back to incidents. A "DLP Channels" parameter narrows the fetch to specific control points. From pack version 2.4.0 it uses the Enterprise DLP v4 incident API [S9].
- **ServiceNow and XSIAM.** ServiceNow documents a Security Incident Response integration with Cortex XSIAM. It ingests XSIAM alerts and incidents with bi-directional status and work-note sync [S10]. So DLP incidents can reach ServiceNow through XSIAM.
- **ServiceNow and SCM.** SCM Essentials includes a ServiceNow integration for operational incidents [S5].
- **No direct connector found.** No direct Enterprise DLP-to-ServiceNow connector was found.

### Logging and residency

- **Logging.** All Prisma Access logs go to Strata Logging Service [S12].
- **Processing locations.** The SLS region determines where several associated services process data [S15].
- **DLP data.** For Enterprise DLP, data "resides based on where the enforcement point is located" unless Panorama uses a region-specific Public Cloud Server [S3].

## Typical activation sequence (derived from the docs, not an official methodology)

The order below follows the prerequisites in [S1][S3][S4][S5]. Palo Alto Networks does not publish it as a formal deployment-phase plan.

1. **Tenant foundation.** Set up the CSP account and TSG/tenant. Activate Strata Logging Service in the target region (e.g., India or an EU region for residency needs). Activate SCM Essentials or Pro.
2. **Identity.** Connect Cloud Identity Engine to AD or Entra ID. Configure SAML authentication.
3. **Enforcement point.** Activate Prisma Access: supply the infrastructure subnet, onboard mobile users (GlobalProtect or explicit proxy) and remote networks, and add service connections or ZTNA connectors for private apps. Alternatively, associate existing NGFWs.
4. **Decryption.** Configure SSL decryption so inline inspection can see prompt and upload content. This is implied by the inspection model and by the explicit-proxy decryption guidance; it is not a single named prerequisite.
5. **Data security.** Activate Enterprise DLP, or the CASB bundle, and AI Access Security. Associate them with the enforcement points. Install or upgrade Panorama plugins if Panorama-managed.
6. **Policy.** Build data profiles and rules, file and non-file, for GenAI apps. Start in alert mode and move to block or coaching. Optionally add Prisma Browser for unmanaged devices.
7. **Operations.** Wire DLP incidents into Cortex XSOAR/XSIAM, and on to ServiceNow, for triage.

## Open questions / not verified

- No public price list or SKU-level price was found for any of these licenses.
- Differences between Prisma Access Core, Pro and Platinum, and between Prisma Browser Core and Pro, are not spelled out in the docs reviewed. The docs point to a separate "Prisma Access Licensing Guide," which was not read.
- Whether "Flex" is still a current Palo Alto Networks licensing brand was not confirmed. Only "Software NGFW credits" is documented.
- No documentation was found that inline Enterprise DLP on Prisma Access or NGFW reads MIP/Purview labels inside uploaded files. This should be asked of the vendor or checked in `products-enterprise-dlp`.
- No native Enterprise DLP-to-ServiceNow connector was found. The XSIAM route is documented by ServiceNow, not Palo Alto Networks.
- No Okta-specific Palo Alto Networks integration page was reviewed.
- The CASB-PA bundle's exact contents were not found on a standalone page. It is described only as including Enterprise DLP and satisfying AI Access Security.
