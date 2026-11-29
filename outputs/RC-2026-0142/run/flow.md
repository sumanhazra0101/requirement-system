# Flow of RC-2026-0142 against the master sequence diagram

| # | From | To | Message | Logged |
| --- | --- | --- | --- | --- |
| 1 | Ingestion layer | Orchestrator | package.ingested | yes |
| 2 | Orchestrator | Context layer (Brain) | context.run | yes |
| 3 | Context layer (Brain) | Orchestrator | context.completed | - |
| 4 | Orchestrator | Multi-agent layer | agent.run | - |
| 5 | Orchestrator | Multi-agent layer | agent.run | - |
| 6 | Orchestrator | Multi-agent layer | agent.run | - |
| 7 | Multi-agent layer | Orchestrator | agent.completed | - |
| 8 | Orchestrator | Multi-agent layer | agent.run | - |
| 9 | Orchestrator | Consolidation layer | consolidation.run | - |
| 10 | Consolidation layer | Orchestrator | consolidation.held | - |
| 11 | Orchestrator | Class owner<br/>(privacy, security) | guardrail.review.request | - |
| 12 | Class owner<br/>(privacy, security) | Orchestrator | guardrail.review.decided | - |
| 13 | Orchestrator | Consolidation layer | consolidation.resume | - |
| 14 | Consolidation layer | Orchestrator | consolidation.completed | - |
| 15 | Orchestrator | Publisher +<br/>document repository | publish.request | - |
| 16 | Publisher +<br/>document repository | Orchestrator | publish.completed | - |
| 17 | Orchestrator | Human review<br/>(Slack, email, others) | review.request | - |
| 18 | Human review<br/>(Slack, email, others) | Orchestrator | review.decided | - |
| 19 | Orchestrator | Human review<br/>(Slack, email, others) | revision.plan | - |
| 20 | Orchestrator | Multi-agent layer | agent.run | - |
| 21 | Orchestrator | Context layer (Brain) | context.revise | - |
| 22 | Context layer (Brain) | Orchestrator | context.completed | - |
| 23 | Orchestrator | Context layer (Brain) | context.update | - |
| 24 | Context layer (Brain) | Orchestrator | context.updated | - |
| 25 | Orchestrator | Publisher +<br/>document repository | publish.request | - |
| 26 | Publisher +<br/>document repository | Orchestrator | publish.completed | - |
| 27 | Orchestrator | Consolidation layer | consolidation.finalize | - |
| 28 | Consolidation layer | Orchestrator | consolidation.completed | - |
| 29 | Orchestrator | Publisher +<br/>document repository | publish.request | - |
| 30 | Publisher +<br/>document repository | Orchestrator | publish.completed | - |
| 31 | Orchestrator | Case archive | archive.write | - |
| 32 | Case archive | Orchestrator | archive.written | - |

Messages not in the master diagram: context.failed
