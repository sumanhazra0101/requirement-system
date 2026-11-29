# Flow of test15 against the master sequence diagram

| # | From | To | Message | Logged |
| --- | --- | --- | --- | --- |
| 1 | Ingestion layer | Orchestrator | package.ingested | yes |
| 2 | Orchestrator | Context layer (Brain) | context.run | yes |
| 3 | Context layer (Brain) | Orchestrator | context.completed | yes |
| 4 | Orchestrator | Multi-agent layer | agent.run | yes |
| 5 | Orchestrator | Multi-agent layer | agent.run | yes |
| 6 | Orchestrator | Multi-agent layer | agent.run | yes |
| 7 | Multi-agent layer | Orchestrator | agent.completed | yes |
| 8 | Orchestrator | Multi-agent layer | agent.run | yes |
| 9 | Orchestrator | Consolidation layer | consolidation.run | yes |
| 10 | Consolidation layer | Orchestrator | consolidation.held | - |
| 11 | Orchestrator | Class owner<br/>(privacy, security) | guardrail.review.request | - |
| 12 | Class owner<br/>(privacy, security) | Orchestrator | guardrail.review.decided | - |
| 13 | Orchestrator | Consolidation layer | consolidation.resume | - |
| 14 | Consolidation layer | Orchestrator | consolidation.completed | yes |
| 15 | Orchestrator | Publisher +<br/>document repository | publish.request | yes |
| 16 | Publisher +<br/>document repository | Orchestrator | publish.completed | yes |
| 17 | Orchestrator | Human review<br/>(Slack, email, others) | review.request | yes |
| 18 | Human review<br/>(Slack, email, others) | Orchestrator | review.decided | yes |
| 19 | Orchestrator | Human review<br/>(Slack, email, others) | revision.plan | - |
| 20 | Orchestrator | Multi-agent layer | agent.run | yes |
| 21 | Orchestrator | Context layer (Brain) | context.revise | - |
| 22 | Context layer (Brain) | Orchestrator | context.completed | yes |
| 23 | Orchestrator | Context layer (Brain) | context.update | yes |
| 24 | Context layer (Brain) | Orchestrator | context.updated | yes |
| 25 | Orchestrator | Publisher +<br/>document repository | publish.request | yes |
| 26 | Publisher +<br/>document repository | Orchestrator | publish.completed | yes |
| 27 | Orchestrator | Consolidation layer | consolidation.finalize | - |
| 28 | Consolidation layer | Orchestrator | consolidation.completed | yes |
| 29 | Orchestrator | Publisher +<br/>document repository | publish.request | yes |
| 30 | Publisher +<br/>document repository | Orchestrator | publish.completed | yes |
| 31 | Orchestrator | Case archive | archive.write | yes |
| 32 | Case archive | Orchestrator | archive.written | yes |

Messages not in the master diagram: none
