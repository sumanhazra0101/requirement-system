---
doc_id: products-strata-cloud-manager-ngfw
title: "Strata Cloud Manager, Panorama and PAN-OS NGFWs: management plane, form factors, cloud-delivered security services and DLP enforcement"
collection: products
summary: "This document describes Palo Alto Networks' Next-Generation Firewall family (PA-Series hardware, VM-Series, CN-Series, Cloud NGFW) running PAN-OS, and the cloud-delivered security services that attach to it, including Enterprise DLP and AI Access Security. It also covers the two management planes, Strata Cloud Manager (Essentials/Pro) and Panorama. It explains how Enterprise DLP is enforced on the firewall (file and non-file inspection) and lists documented limits."
as_of: 2026-11-29
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Form 10-K for the fiscal year ended July 31, 2026", publisher: "Palo Alto Networks / U.S. SEC", url: "https://www.sec.gov/Archives/edgar/data/1327567/000132756726000023/panw-20260731.htm", date: "2026-09-10"}
  - {id: S2, title: "Next-Generation Firewall product page", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/network-security/next-generation-firewall", date: "2026-11-29 (retrieved)"}
  - {id: S3, title: "Strata Cloud Manager product page", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/network-security/strata-cloud-manager", date: "2026-11-29 (retrieved)"}
  - {id: S4, title: "Strata Cloud Manager Licenses: Essentials and Pro", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/strata-cloud-manager/activation-and-onboarding/strata-cloud-manager-licenses-and-support/strata-cloud-manager-essentials-and-pro", date: "2026-11-29 (retrieved)"}
  - {id: S5, title: "Palo Alto Networks Leads the Way with Quantum and Multicloud Security (PAN-OS 12.1 Orion)", publisher: "Palo Alto Networks blog", url: "https://www.paloaltonetworks.com/blog/2025/08/paves-way-for-quantum-ready-security/", date: "2025-08"}
  - {id: S6, title: "Enterprise DLP: Non-File Based Traffic", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/whats-supported-with-enterprise-data-loss-prevention/support-for-nonfile-based-traffic", date: "2026-11-29 (retrieved)"}
  - {id: S7, title: "Create a Data Filtering Profile on Panorama / Create a Granular Data Profile on Panorama", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/administration/configure-enterprise-dlp/create-an-enterprise-dlp-data-profile/create-a-granular-data-profile/create-a-granular-data-profile-on-panorama", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S8, title: "Enterprise DLP Limitations", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/content/techdocs/en_US/enterprise-dlp/release-notes/limitations.html", date: "2026-11-29 (retrieved)"}
  - {id: S9, title: "Activate the Enterprise DLP License", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/activation-and-onboarding/activate-the-enterprise-dlp-license", date: "2026-11-29 (retrieved)"}
  - {id: S10, title: "Software NGFW Credits", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/vm-series/activation-and-onboarding/software-ngfw", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S11, title: "AI Access Security Setup Prerequisites", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/ai-access-security/activation-and-onboarding/ai-access-security-setup-prerequisites", date: "2026-11-29 (retrieved)"}
  - {id: S13, title: "Strata Cloud Manager Support (What's Supported)", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/strata-cloud-manager/getting-started/overview/whats-supported", date: "2026-11-29 (retrieved, search excerpt)"}
  - {id: S12, title: "Edit the Enterprise DLP Data Filtering Settings", publisher: "Palo Alto Networks TechDocs", url: "https://docs.paloaltonetworks.com/enterprise-dlp/getting-started/edit-the-enterprise-dlp-data-filtering-settings", date: "2026-11-29 (retrieved, search excerpt)"}
---

# Strata Cloud Manager, Panorama and PAN-OS NGFWs

## Where these sit in the portfolio

In the FY2026 10-K, firewalls, cloud-delivered security services (CDSS), Strata Cloud Manager (SCM) and Panorama sit in the "Network & AI Security" group, alongside SASE and Prisma AIRS [S1]. For a GenAI-DLP requirement, the NGFW matters for two reasons:

- It is an enforcement point for Enterprise DLP and AI Access Security, as an alternative or complement to Prisma Access, for users on the corporate network.
- Many customers already own it, which shapes how DLP is activated and managed.

## NGFW form factors

| Form factor | Description | Source |
|---|---|---|
| PA-Series hardware | Appliances from PA-400 (distributed enterprise) and PA-1400 (large branch) to PA-5450 (data center / large campus) | [S2] |
| VM-Series | Virtual firewalls for public and private clouds and virtualized environments | [S1][S2] |
| CN-Series | Containerized firewall for Kubernetes workloads | [S1][S2] |
| Cloud NGFW | Managed firewall service for AWS and Azure, sold via cloud marketplaces | [S1][S2] |

**Licensing notes.** VM-Series and CN-Series can be funded with **Software NGFW credits**: a term-based pool (1–5 years) that also funds CDSS subscriptions. Credits are consumed when a firewall is deployed from a deployment profile [S10]. CN-Series deployments require Panorama for management [S10]. The 10-K notes that VM-Series and Cloud NGFW are also sold through AWS, Azure, Google Cloud and Oracle marketplaces under usage-based models [S1].

**Analyst claims.** The NGFW page claims Leader status in the 2026 Gartner Magic Quadrant for Hybrid Mesh Firewall and in The Forrester Wave: Enterprise Firewall Solutions, Q4 2024 [S2]. These are vendor-cited; see the `market` collection.

## PAN-OS 12.1 "Orion"

PAN-OS 12.1, branded Orion, was released in August 2025 [S5]. Palo Alto Networks said it:

- adds quantum-readiness features: visibility into cryptographic risk and post-quantum encryption;
- adds new Precision AI detections;
- adds SCM tools for migrating from Panorama, plus compliance enforcement and AI-powered health monitoring;
- bundles up to 30 compatible Panorama plugins in the PAN-OS image.

These points come from the vendor's launch blog and secondary coverage [S5]. PAN-OS 12.1 also matters for DLP: granular data profiles on Panorama require PAN-OS 12.1 or later with Enterprise DLP plugin 6.0 or later [S7].

## Cloud-delivered security services (CDSS)

The 10-K lists these CDSS [S1]:

- Advanced Threat Prevention
- Advanced WildFire (malware analysis)
- Advanced URL Filtering
- Advanced DNS Security
- Device Security (IoT)
- SaaS Security (API and inline)
- GlobalProtect
- Prisma Access Agent
- **Enterprise DLP**
- **AI Access Security**

The NGFW product page lists the same core set. It also says the NGFW can decrypt SSL/TLS traffic to inspect for threats and to prevent data loss [S2].

## Management plane 1: Strata Cloud Manager

**What it is.** The 10-K calls SCM "our AI-powered unified network security management and operations solution" for NGFW and SASE deployments [S1]. The product page says it merges Cloud Manager, AIOps and ADEM into one tool and supports a shared security policy across NGFWs and Prisma Access [S3]. Its capabilities include [S3]:

- **AIOps.** Outage forecasts "up to 90 days in advance".
- **Strata Copilot.** A natural-language assistant.
- **Posture.** Real-time best-practice checks.
- **Compliance reporting.** Against NIST CSF, NIST 800-53, PCI-DSS and CIS.

**Tiers** [S4]:

| | Essentials | Pro |
|---|---|---|
| Price model | Free with NGFW and Prisma Access purchases | Paid upgrade |
| Logging | Strata Logging Service is an optional add-on | Includes Strata Logging Service, 1-year retention |
| Products | NGFW, VM-Series (credits), Prisma Access, standalone SD-WAN | Adds Cloud NGFW (AWS/Azure) |
| Operations | Hardware/software/license incidents, ServiceNow integration, API access | Adds deployment-specific incidents, forecasting/anomaly detection, root-cause analysis, capacity analyzer, upgrade recommendations |
| Posture | Best Practices in Zero Trust Posture Center | Adds Compliance Center, Policy Analyzer/Optimizer, custom posture checks, inline best practices |
| Experience | — | AI-Powered ADEM, AI Canvas |

**Activation constraints.** Customer Support Portal accounts that already hold sized Strata Logging Service, AIOps for NGFW, or Prisma Access cannot yet activate the new Essentials/Pro tiers. Legacy licenses continue or migrate at no cost on the same terms [S4].

## Management plane 2: Panorama

Panorama is the long-standing management server for PAN-OS firewalls.

- **Enterprise DLP on Panorama-managed firewalls.** DLP is configured through the **Enterprise DLP plugin** on Panorama [S9]. Enterprise DLP configuration cannot be managed directly on an individual NGFW or VM-Series [S9].
- **Panorama-managed Prisma Access.** These deployments must continue to be managed with Panorama, though SCM can still provide monitoring and visibility [S13].
- **AI Access Security on Panorama.** Requires the Cloud Services plugin 5.1 and Enterprise DLP plugin 5.0.4 or later [S11].

## How Enterprise DLP is enforced on the NGFW

### Activation flow (NGFW)

1. Activate the Enterprise DLP subscription from the "magic link" and choose the tenant and region [S9].
2. Associate Panorama and the firewalls with the same tenant service group (TSG) [S9].
3. Associate Enterprise DLP with the devices [S9].
4. For Panorama-managed firewalls, install the Enterprise DLP plugin [S9].

Prerequisites: an SCM Essentials license or a Panorama support and device-management license [S9]. CASB-X and CASB-PA bundles include Enterprise DLP, so no separate activation is needed [S9]. On VM-Series funded by credits, DLP is selected under "Customize Subscription" in the deployment profile [S9].

### Data residency on the NGFW path

The DLP region defaults to Global for non-FedRAMP accounts. Per the docs, data "resides based on where the enforcement point is located" unless Panorama is configured with a region-specific Public Cloud Server [S9].

### Inspection model

- **Data filtering profile.** DLP attaches to Security policy through a data filtering profile that can inspect **file-based** traffic, **non-file** traffic, or both [S6][S7].
- **Profile types.** Classic profiles hold data patterns only. Granular profiles (PAN-OS 12.1+, plugin 6.0+) let the admin choose File, Non-File or Both [S7].
- **Non-file traffic.** Covers clipboard paste, form submissions and chat messages, which is the channel through which users paste text into GenAI chat interfaces [S6].
  - With non-file inspection on, every PUT and POST web request is forwarded for inspection. WebSocket streams can also be inspected in real time [S6].
  - Pre-filtering automatically skips URLs that cannot carry user-entered data, such as telemetry. It applies to supported GenAI and non-GenAI apps on the web-browsing App-ID [S6].
  - Without pre-filtering, background PUT/POST traffic can cause false-positive incidents [S6].
  - Minimum requirements: Panorama on PAN-OS 10.2.1+, Enterprise DLP plugin 3.0.1+, and content release 8552-7333+ [S6].
  - On SCM, non-file inspection must first be enabled in data-filtering settings [S6].
- **Unsupported file types.** Palo Alto Networks recommends a File Blocking profile so sensitive data cannot leave in file types Enterprise DLP does not support [S7].
- **Size limits.**
  - Files: maximum configurable size up to 100 MB; files above 100 MB are skipped [S12].
  - Non-file payloads: 1–500 KB [S12].
  - Max latency: up to 240 seconds for files and up to 30 seconds for non-file data [S12].
  - Password-protected or encrypted files cannot be inspected [S12].

### Documented NGFW-side limits

- **Unsupported models.** PA-410, PA-415 and PA-415-5G do not support Enterprise DLP [S8].
- **Block pages.** Custom block pages are not supported for NGFW or Prisma Access, whether managed by SCM or Panorama. Panorama uses the default File Blocking page [S8].
- **OCR.** Floating-image detection is not supported when OCR is enabled [S8].
- **Panorama plugin quirks** [S8]:
  - only the first 50 data patterns are displayed;
  - loading or reverting a firewall configuration can break data patterns and profiles until a plugin reset;
  - concurrent edits in Panorama and the DLP app can cause commit failures.
- **Detection gaps.** Data split by manual line breaks or across cells, or embedded in images inside PDFs, can be missed [S8].
- **Large uploads.** Blocked Box uploads over 20 MB create multiple sessions [S8].
- **Paused downloads.** Inspection ends if a download is paused [S8].
- **Older PAN-OS.** On PAN-OS 10.2.2 and earlier, a decryption profile and rule that strips the ALPN extension are needed, otherwise HTTP/2 apps such as SharePoint and OneDrive may fail [S9].

## AI Access Security on the NGFW

AI Access Security can be enforced on NGFWs managed by Panorama or SCM [S11]. It requires:

- Strata Logging Service;
- one of the AI Access Security, CASB-PA, CASB-X, or Prisma Core/Pro licenses;
- SCM Essentials or Pro.

With the AI Access Security license alone, the minimum is PAN-OS 11.2.2-h1 [S11]. Enterprise DLP, which provides data filtering, comes included with the AI Access Security, CASB-PA and CASB-X licenses [S11]. Details are in `products-ai-access-security`.

## Open questions / not verified

- Whether Enterprise DLP has a documented requirement for SSL Forward Proxy decryption on NGFW was not found on a DLP-specific page. It is implied by the NGFW decryption statement [S2] but not confirmed.
- The file-size range differs across doc versions: older 10.2 help gives 1–20 MB (default 20), newer pages give up to 100 MB [S12].
- Whether SCM can fully replace Panorama for every firewall feature (e.g., CN-Series, which docs say needs Panorama) was not fully mapped.
- "2x Leader" (SCM page) and "Leader in 2026 Gartner MQ for Hybrid Mesh Firewall" (NGFW page) are vendor statements. The report dates and counts were not verified here.
- PAN-OS 12.1 details come from a vendor blog and search excerpts. The release notes were not read in full.
- Current hardware model list beyond the three named models was not captured.
