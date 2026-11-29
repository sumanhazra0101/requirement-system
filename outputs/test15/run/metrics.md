```
case test15  trace tr-8a80c8ca

run run-test15-01  round 1  state tasks_closed
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
context.run               -                               ok         17:32:03    164.16       0   1    3     0   0        -        -       n/a       n/a  -
agent.run                 task-test15-live-0001           answered   17:34:47      0.74       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-test15-past-0001           answered   17:34:47     33.16       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-test15-past-0002           not_found  17:34:47     28.15       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-test15-research-0001       answered   17:34:47     30.25       0   1    2     4   0        -        -       n/a       n/a  -
agent.run                 task-test15-research-0002       answered   17:34:48     39.19       0   1    2     5   0        -        -       n/a       n/a  -
agent.run                 task-test15-live-0003           answered   17:34:48      0.77       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-test15-live-0004           answered   17:34:48      0.83       0   1    0     1   0        -        -       n/a       n/a  -
agent.run                 task-test15-past-0003           not_found  17:34:48     32.79       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-test15-past-0004           not_found  17:34:48     31.71       0   1    1     5   0        -        -       n/a       n/a  -
agent.run                 task-test15-research-0003       not_found  17:34:48     20.70       0   1    1     1   0        -        -       n/a       n/a  -
agent.run                 task-test15-research-0004       answered   17:34:48     32.52       0   1    2     4   0        -        -       n/a       n/a  -
agent.run                 task-test15-live-0002           answered   17:35:21      0.14       0   1    0     1   0        -        -       n/a       n/a  -
consolidation.run         -                               ok         17:35:27    366.55       0   1   16     1   0        -        -       n/a       n/a  -
review.request            -                               approved   17:41:33    220.50     221   1    0     0   0        -        -       n/a       n/a  -
context.update            -                               ok         17:45:14      0.30       0   1    0     0   0        -        -       n/a       n/a  -
run total                                                                         791.1     221       30    39   0        -        -       n/a       n/a  0 failures; working 570.6s, waiting on people 221s

run (case-level: no run)  round -  state -
step                      task                            status     start        dur s  wait s att  llm tools rep   tok in  tok out      cost      list  failures
publish.request           -                               ok         17:41:33      0.08       0   1    0     0   0        -        -       n/a       n/a  -
publish.request           -                               ok         17:45:14      0.10       0   1    0     0   0        -        -       n/a       n/a  -
archive.write             -                               ok         17:45:14      0.40       0   1    0     0   0        -        -       n/a       n/a  -
run total                                                                         221.5       0        0     0   0        -        -       n/a       n/a  0 failures; working 221.5s, waiting on people 0s

case total: 30 model calls, 39 tool calls, 0 repairs, tokens - in / - out, cost n/a (list price n/a), 0 failures
tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)
```
