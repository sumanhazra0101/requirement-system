# PRD v1: GenAI DLP phase 1 for Globex Technology & Operations India (Pune)

Author: Leo Martins, Northwind Cyber. Customer: Globex Technology & Operations India Pvt Ltd (crm-acc-00412). Date: 21 July 2026.

## Scope

Phase 1 gives visibility of GenAI use and a baseline for email and USB. It does not block GenAI traffic.

## Requirements

1. AI Access Security discovery in monitor (log) mode on the Pune NGFWs, with a monthly report to the site leader.
2. Email DLP for outbound Exchange Online: block card numbers (PAN) and Aadhaar numbers.
3. Endpoint DLP: block copying to USB storage on developer laptops; allow encrypted company USB drives.
4. Internal developer tools (DevAssist): prompts are logged, not blocked, until the coding-assistant evaluation is done.

## Out of scope

Blocking GenAI traffic; other Globex entities.
