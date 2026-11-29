```
case RC-2026-0002  trace tr-9f9a7bef

run run-RC-2026-0002-01  round 1  state tasks_closed
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
context.run               -                               ok         22:32:56     57.34       0   1    2     0   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0002-past-0001     not_found  22:33:54     40.88       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0002-past-0002     not_found  22:33:54     23.29       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0002-past-0003     not_found  22:33:54     23.28       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0002-live-0001     failed     22:33:54     57.25       0   3    6     3   0        -        -       n/a       n/a  invalid_reply,invalid_reply,invalid_reply
agent.run                 task-RC-2026-0002-live-0002     answered   22:33:54      1.82       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0002-research-0001 failed     22:33:54     31.05       0   3   12    21   0        -        -       n/a       n/a  invalid_reply,invalid_reply,invalid_reply
agent.run                 task-RC-2026-0002-past-0004     not_found  22:33:54     25.58       0   1    1     5   0        -        -       n/a       n/a  -
consolidation.run         -                               ok         22:34:51    110.43       0   1    8     1   0        -        -       n/a       n/a  -
review.request            -                               open       22:36:41         -       -   1    0     0   0        -        -       n/a       n/a  -
run total                                                                         225.3       0       33    46   0        -        -       n/a       n/a  6 failures; working 225.3s, waiting on people 0s

run (case-level: no run)  round -  state -
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
publish.request           -                               ok         22:36:41      0.08       0   1    0     0   0        -        -       n/a       n/a  -
run total                                                                           0.1       0        0     0   0        -        -       n/a       n/a  0 failures; working 0.1s, waiting on people 0s

case total: 33 model calls, 46 tool calls, 0 repairs, tokens - in / - out, cost n/a (list price n/a), 6 failures
tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)
```
