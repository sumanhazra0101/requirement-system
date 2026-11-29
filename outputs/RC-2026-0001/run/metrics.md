```
case RC-2026-0001  trace tr-4904d75c

run run-RC-2026-0001-01  round 1  state tasks_closed
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
context.run               -                               ok         20:32:11    140.70       0   1    4     0   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-live-0001     answered   20:34:32      0.59       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-live-0002     failed     20:34:32     91.88       0   3    6     3   0        -        -       n/a       n/a  invalid_reply,invalid_reply,invalid_reply
agent.run                 task-RC-2026-0001-research-0001 answered   20:34:32     32.72       0   1    2     4   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0001     not_found  20:34:32     36.99       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-live-0003     answered   20:34:32      1.55       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-live-0004     answered   20:34:32      0.64       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0002     not_found  20:34:32     33.75       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0003     not_found  20:34:32     30.91       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0004     not_found  20:34:32     32.07       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0005     answered   20:34:32     31.98       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-live-0005     answered   20:34:32      0.69       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-research-0002 answered   20:34:32     27.99       0   1    2     4   0        -        -       n/a       n/a  -
agent.run                 task-RC-2026-0001-past-0006     failed     20:35:00     47.47       0   3   12    15   0        -        -       n/a       n/a  invalid_reply,limit_reached,limit_reached
consolidation.run         -                               ok         20:36:04    188.42       0   1   10     1   0        -        -       n/a       n/a  -
review.request            -                               open       20:39:12         -       -   1    0     0   0        -        -       n/a       n/a  -
run total                                                                         421.2       0       41    56   0        -        -       n/a       n/a  6 failures; working 421.2s, waiting on people 0s

run (case-level: no run)  round -  state -
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
publish.request           -                               ok         20:39:12      0.06       0   1    0     0   0        -        -       n/a       n/a  -
run total                                                                           0.1       0        0     0   0        -        -       n/a       n/a  0 failures; working 0.1s, waiting on people 0s

case total: 41 model calls, 56 tool calls, 0 repairs, tokens - in / - out, cost n/a (list price n/a), 6 failures
tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)
```
