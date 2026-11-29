```
case RC-2026-0003  trace tr-edf076cb

run run-RC-2026-0003-01  round 1  state tasks_closed
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
context.run               -                               ok         23:37:18     54.82       0   1    2     0   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-past-0001     not_found  23:38:13      4.97       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-past-0002     not_found  23:38:13      4.91       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-past-0003     not_found  23:38:13      4.87       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-past-0004     not_found  23:38:13      4.83       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-live-0001     failed     23:38:13      3.58       0   3    6     3   0        -        -       n/a       n/a  invalid_reply,invalid_reply,invalid_reply
agent.run                 task-RC-2026-0003-live-0002     answered   23:38:13      1.75       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0003-past-0005     not_found  23:38:13      4.75       0   1    2     5   0        -        -       n/a       n/a  -
consolidation.run         -                               ok         23:38:18    105.33       0   1    6     1   0        -        -       n/a       n/a  -
review.request            -                               open       23:40:03         -       -   1    0     0   0        -        -       n/a       n/a  -
run total                                                                         165.8       0       24    30   0        -        -       n/a       n/a  3 failures; working 165.8s, waiting on people 0s

run (case-level: no run)  round -  state -
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
publish.request           -                               ok         23:40:03      0.21       0   1    0     0   0        -        -       n/a       n/a  -
run total                                                                           0.2       0        0     0   0        -        -       n/a       n/a  0 failures; working 0.2s, waiting on people 0s

case total: 24 model calls, 30 tool calls, 0 repairs, tokens - in / - out, cost n/a (list price n/a), 3 failures
tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)
```
