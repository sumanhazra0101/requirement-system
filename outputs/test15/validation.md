# Input and output checks for test15

43 checked, 0 with problems. Messages are checked as logged: the orchestrator empties content fields before logging (agent_task, agent_tasks, close_reason, comment, detail, evidence, inputs, llm_content, more_evidence, policies, reason), so only those may be empty.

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
| agent.completed (#15) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#16) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#17) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#18) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#19) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#20) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#21) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#22) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#23) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#24) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.run (#25) | `reqagent.orch.agent_run/1.0` | ok |
| agent.completed (#26) | `reqagent.agent.agent_completed/1.0` | ok |
| agent.completed (#27) | `reqagent.agent.agent_completed/1.0` | ok |
| consolidation.run (#28) | `reqagent.orch.consolidation_run/1.0` | ok |
| consolidation.completed (#29) | `reqagent.consolidation.consolidation_completed/1.0` | ok |
| publish.request (#30) | `reqagent.orch.publish_request/1.0` | ok |
| publish.completed (#31) | `reqagent.publisher.publish_completed/1.0` | ok |
| review.request (#32) | `reqagent.orch.review_request/1.0` | ok |
| review.decided (#33) | `reqagent.review.review_decided/1.0` | ok |
| context.update (#34) | `reqagent.orch.context_update/1.0` | ok |
| context.updated (#35) | `reqagent.context.context_updated/1.0` | ok |
| publish.request (#36) | `reqagent.orch.publish_request/1.0` | ok |
| publish.completed (#37) | `reqagent.publisher.publish_completed/1.0` | ok |
| archive.write (#38) | `reqagent.orch.archive_write/1.0` | ok |
| archive.written (#39) | `reqagent.archive.archive_written/1.0` | ok |
| brd-v1.json | `reqagent.brd/1.0` | ok |
| brd-v2.json | `reqagent.brd/1.0` | ok |
| erd-v1.json | `reqagent.erd/1.0` | ok |
| erd-v2.json | `reqagent.erd/1.0` | ok |
