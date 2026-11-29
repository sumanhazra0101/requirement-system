# Internal note: Globex follow-up (Northwind Cyber only)

Author: Leo Martins, Solutions Engineer
Date: 25 November 2026

Context for whoever writes the requirements:

- Globex is an existing customer (account crm-acc-00731). RC-2026-0142 was approved on 29 October 2026 and set the group scope. The earlier case, RC-2026-0098, set the scope for the Pune entity only.
- Priya thinks source-code upload blocking is live for everyone. The engineering ticket is DLP-482; the pilot browsers run the release candidate. Check the ticket before we confirm anything.
- Paste control with data profiles is ticket DLP-544. Engineering has not started it.
- The Codeloom Workspace plugin is the DLP-517 case, closed in October. Allowing it for one team means a new rule, and Globex would have to sanction it on their side first.
- Arjun's "logging only until the end of March" is the Pune exception from RC-2026-0098. The approved group requirement for internal tools says Restricted data is blocked. Someone needs to say which one applies to DevAssist in Pune.
- The weekly summary Priya asked for ranks users. Check that against what her DPO agreed for monitoring before we build it.
- Arjun was firm about browser speed. Any requirement that adds latency to the browser will be pushed back.
- Teams desktop is new in the email of 26 November. It was not in the call.
