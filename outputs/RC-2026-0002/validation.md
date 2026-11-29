# Input and output checks for RC-2026-0002

32 checked, 0 with problems. Messages are checked as logged: the orchestrator empties content fields before logging (agent_task, agent_tasks, close_reason, comment, detail, evidence, inputs, llm_content, more_evidence, policies, reason), so only those may be empty.

| What | Schema | Result |
| --- | --- | --- |
| package.ingested (#43) | `reqagent.ingest.package_ingested/1.0` | ok |
| context.run (#44) | `reqagent.orch.context_run/1.0` | ok |
| context.completed (#45) | `reqagent.context.context_completed/1.0` | ok |
| agent.run (#46) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#47) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#48) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#49) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#50) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#51) | `reqagent.orch.agent_run/1.0` | ok |
| agent.run (#52) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#53) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#54) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#55) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#56) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#57) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#58) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#59) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#60) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#61) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#62) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#63) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#64) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#65) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#66) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#67) | `reqagent.agent.agent_completed/1.0` | ok |
| consolidation.run (#68) | `reqagent.orch.consolidation_run/1.0` | ok |
| consolidation.completed (#69) | `reqagent.consolidation.consolidation_completed/1.0` | ok |
| publish.request (#70) | `reqagent.orch.publish_request/1.0` | ok |
| publish.completed (#71) | `reqagent.publisher.publish_completed/1.0` | ok |
| review.request (#72) | `reqagent.orch.review_request/1.0` | ok |
| brd-v1.json | `reqagent.brd/1.0` | ok |
| erd-v1.json | `reqagent.erd/1.0` | ok |
