# Globex follow-up call: GenAI data protection after the pilot start

Date: 24 November 2026, 15:00 to 15:40 IST (Teams)
Globex: Priya Nair (CISO), Arjun Mehta (site leader, Pune)
Northwind Cyber: Leo Martins (Solutions Engineer), Daniel Ortiz (Director of Product)
Notes by Leo Martins. Not a verbatim transcript.

## Opening

Catch-up on the pilot. It has run since 9 November with 200 developers, half in Frankfurt and half in Pune, all on Prisma Browser. Arjun joined ten minutes late from a change-freeze meeting.

## Pilot so far

Priya: The pilot has been quiet, which is what I wanted. My understanding is that source-code upload blocking is now live for everyone at Globex, not only for the pilot group. Is that right?

Leo: I'll confirm the status and come back.

Arjun: Pune has about 9,000 staff on our managed Windows laptops, and 4,100 contractors, most of them on the vendors' own laptops. Whatever goes on our laptops must not slow the browser down. If people complain about speed, it gets switched off. That is how it went with the last tool.

## What Globex wants next

Priya: The next thing is pastes. People paste customer card numbers into ChatGPT and Gemini. I want pastes of card numbers into public GenAI chat tools blocked for everyone, not only in the pilot, and before the board review.

Arjun: For Pune, DevAssist stays on logging only until the end of March. That is our local exception, and Marco's team in Pune relies on it.

Daniel: What about the coding assistants?

Priya: The Codeloom Workspace plugin has been blocked since October, and that was the right call. Now Marco's payments team wants it back for a three-month trial, under a contract the vendor has offered us. Can you allow it for that one team and keep it blocked for everyone else?

Daniel: We'll check what that takes on our side. You'd also need it sanctioned on yours.

## Reporting

Arjun: Block events need to go into our SIEM so the SOC sees them. We are moving SIEMs next year, so I can't tell you which one yet.

Priya: I want a weekly summary for me: which GenAI tools people use, how many blocks, and the top ten users by blocks in each department. One page is enough.

## Dates

Priya: The board review is on 31 March 2027. Paste blocking has to be live before that. Everything else can follow.

## Actions

- Leo: confirm whether source-code upload blocking is live outside the pilot.
- Leo: what allowing the Codeloom Workspace plugin for one team would take.
- Arjun: tell us which SIEM, once decided.
- Daniel: send a short plan for paste blocking before the board review.
