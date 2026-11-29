```
case RC-2026-0142  trace tr-a048c9e2

run run-RC-2026-0142-01  round 1  state failed
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
context.run               -                               failed     14:03:39     31.86       0   3   16     0   0        -        -       n/a       n/a  tool_unavailable,tool_unavailable,tool_unavailable
run total                                                                          31.9       0       16     0   0        -        -       n/a       n/a  3 failures; working 31.9s, waiting on people 0s

case total: 16 model calls, 0 tool calls, 0 repairs, tokens - in / - out, cost n/a (list price n/a), 3 failures
tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)
```
