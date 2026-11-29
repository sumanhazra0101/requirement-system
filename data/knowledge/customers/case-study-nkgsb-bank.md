---
doc_id: customers-case-study-nkgsb-bank
title: "Case study: NKGSB Co-operative Bank (India) — NGFW, Panorama and Cortex XDR for faster incident response"
collection: customers
summary: "NKGSB Co-operative Bank, a Mumbai-based co-operative bank founded in 1917, replaced signature-based antivirus and integrated endpoint and network detection using Next-Generation Firewalls, Panorama and Cortex XDR. The vendor story reports qualitative gains (unified investigation, reduced alert fatigue, support for regulatory compliance) but publishes no quantified outcomes."
as_of: 2023-07-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Faster incident response and reduced alert fatigue at NKGSB Bank", publisher: "Palo Alto Networks", url: "https://www.paloaltonetworks.com/customers/faster-incident-response-and-reduced-alert-fatigue-at-nkgsb-bank", date: "2023-07"}
---

# Case study: NKGSB Co-operative Bank

## At a glance

| Field | Detail |
|---|---|
| Customer | NKGSB Co-operative Bank Ltd. [S1] |
| Industry | Financial services (personal and corporate banking; co-operative bank) [S1] |
| Region | Mumbai, India (APAC); operations in Maharashtra, Karnataka, Goa, Gujarat, Madhya Pradesh and the union territories of Daman, Diu, Dadra and Nagar Haveli [S1] |
| Founded | 1917 [S1] |
| Size band | 1,001–5,000 employees [S1] |
| Products | Next-Generation Firewalls (hardware), Panorama, Cortex XDR, WildFire [S1] |
| Headline outcomes | Qualitative only: unified incident investigation across endpoint and network; reduced alert fatigue; support for regulatory compliance [S1] |
| Published | July 2023 [S1] |

## Problem

The bank reported [S1]:

- limited, non-holistic network visibility;
- legacy signature-based antivirus that could not reliably catch zero-day or unknown threats;
- alert fatigue, false positives and incomplete detection;
- slow, manual incident investigation and no proactive threat hunting;
- a need to meet regulatory requirements.

Its stated requirements were EDR, behavioural analytics, threat intelligence management, automated threat hunting and investigation, SOAR integration and cross-platform coverage [S1].

## Products and deployment approach

After what the story calls an "exhaustive competitive analysis," the bank selected NGFWs, Panorama and Cortex XDR [S1]. Key integration points described [S1]:

- Cortex XDR correlates NGFW alerts with endpoint process information, giving one investigation flow across endpoint and network.
- Threats identified by the Cortex XDR endpoint agent feed WildFire, which automatically creates network signatures, so endpoint detections extend to network-level protection.
- Alert consolidation and prioritisation to cut alert fatigue, plus automated response actions to contain threats.

No deployment timeline or dates are published.

## Stated outcomes

No quantified outcomes are published [S1]. Claimed benefits: automated intelligence sharing between endpoints and firewalls; a single unified investigation flow; reduced dependence on multiple vendors; reduced alert fatigue; real-time automated containment; long-run cost savings (unquantified) [S1]. The CISO is quoted saying the vendor "empowered us to strengthen our security posture and maintain regulatory compliance" [S1].

## Open questions / not verified

- No outcome metrics, user counts or endpoint counts are published.
- Specific regulatory regimes referenced by "regulatory requirements" are not named.
- Current status of the deployment (2026) is unknown.
