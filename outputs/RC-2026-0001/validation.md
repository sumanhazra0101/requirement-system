# Input and output checks for RC-2026-0001

44 checked, 0 with problems. Messages are checked as logged: the orchestrator empties content fields before logging (agent_task, agent_tasks, close_reason, comment, detail, evidence, inputs, llm_content, more_evidence, policies, reason), so only those may be empty.

| What | Schema | Result |
| --- | --- | --- |
| package.ingested (#1) | `reqagent.ingest.package_ingested/1.0` | ok |
| context.run (#2) | `reqagent.orch.context_run/1.0` | ok |
| context.completed (#3) | `reqagent.context.context_completed/1.0` | ok |
| agent.run (#4) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#5) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#6) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#7) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#8) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#9) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#10) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#11) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#12) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#13) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#14) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#15) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#16) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#17) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#18) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#19) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#20) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#21) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#22) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#23) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#24) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#25) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#26) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#27) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#28) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#29) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#30) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#31) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#32) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#33) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#34) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#35) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#36) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#37) | `reqagent.agent.agent_completed/1.0` | ok |
| consolidation.run (#38) | `reqagent.orch.consolidation_run/1.0` | ok |
| consolidation.completed (#39) | `reqagent.consolidation.consolidation_completed/1.0` | ok |
| publish.request (#40) | `reqagent.orch.publish_request/1.0` | ok |
| publish.completed (#41) | `reqagent.publisher.publish_completed/1.0` | ok |
| review.request (#42) | `reqagent.orch.review_request/1.0` | ok |
| brd-v1.json | `reqagent.brd/1.0` | ok |
| erd-v1.json | `reqagent.erd/1.0` | ok |
