# Input and output checks for RC-2026-0003

28 checked, 0 with problems. Messages are checked as logged: the orchestrator empties content fields before logging (agent_task, agent_tasks, close_reason, comment, detail, evidence, inputs, llm_content, more_evidence, policies, reason), so only those may be empty.

| What | Schema | Result |
| --- | --- | --- |
| package.ingested (#73) | `reqagent.ingest.package_ingested/1.0` | ok |
| context.run (#74) | `reqagent.orch.context_run/1.0` | ok |
| context.completed (#75) | `reqagent.context.context_completed/1.0` | ok |
| agent.run (#76) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#77) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#78) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#79) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#80) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#81) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#82) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#83) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#84) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#85) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#86) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#87) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#88) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#89) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#90) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#91) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#92) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#93) | `reqagent.agent.agent_completed/1.0` | ok |
| consolidation.run (#94) | `reqagent.orch.consolidation_run/1.0` | ok |
| consolidation.completed (#95) | `reqagent.consolidation.consolidation_completed/1.0` | ok |
| publish.request (#96) | `reqagent.orch.publish_request/1.0` | ok |
| publish.completed (#97) | `reqagent.publisher.publish_completed/1.0` | ok |
| review.request (#98) | `reqagent.orch.review_request/1.0` | ok |
| brd-v1.json | `reqagent.brd/1.0` | ok |
| erd-v1.json | `reqagent.erd/1.0` | ok |
