"""Flow check: run the conformance scenarios with every layer configuration built so far, and show, arrow by arrow
against the master sequence diagram (docs/img/architecture-orchestrator.mmd), what each configuration exercised.

`reqagent conformance --report` runs it. Each conformance test's flow is recorded from the event log and the case
record (tests/conftest.py), so no layer's own tests need to know about this report."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path

CONFIG_OF = {"test_stitch_s1": "real ingestion", "test_stitch_s2": "real context", "test_stitch_s3": "real agents",
             "test_stitch_s4": "real consolidation", "test_stitch_s5": "real publishing and review"}
ORDER = ["all fakes", *CONFIG_OF.values()]
NOT_BUILT = {10: "O.6 Guardrails hold", 11: "O.6 Guardrails hold", 12: "O.6 Guardrails hold", 13: "O.6 Guardrails hold",
             19: "O.9 revision rounds", 20: "O.9 revision rounds", 21: "O.9 revision rounds", 22: "O.9 revision rounds"}


def config_of(nodeid: str) -> str:
    return CONFIG_OF.get(Path(nodeid.split("::")[0]).stem, "all fakes")


def snapshot(pool) -> list[dict]:
    """Every case in the test database: its end state, the messages it logged in order, and its state changes."""
    with pool.connection() as conn:
        cases = conn.execute("SELECT case_id, state FROM app.cases ORDER BY case_id").fetchall()
        out = []
        for case_id, state in cases:
            msgs = [r[0] for r in conn.execute("SELECT type FROM app.events WHERE case_id = %s ORDER BY seq", (case_id,))]
            moves = conn.execute("SELECT from_state, to_state FROM app.transitions WHERE entity_id = %s ORDER BY transition_id",
                                 (case_id,)).fetchall()
            out.append({"case_id": case_id, "state": state, "messages": msgs, "transitions": [list(t) for t in moves]})
    return out


def render(rows: list[dict], arrows) -> str:
    configs = [c for c in ORDER if any(r["config"] == c for r in rows)]
    seen = defaultdict(dict)  # message -> config -> "ok" | "FAILED"
    extra = set()
    known = {a.message for a in arrows}
    for r in rows:
        for case in r["cases"]:
            for msg in case["messages"]:
                if msg not in known:
                    extra.add(msg)
                mark = {"passed": "ok", "xfailed": "xfail"}.get(r["outcome"], "FAILED")
                rank = {"ok": 3, "xfail": 2, "FAILED": 1}  # ok if any passing test exercised it
                if rank[mark] > rank.get(seen[msg].get(r["config"]), 0):
                    seen[msg][r["config"]] = mark
    lines = [f"# Flow check, {datetime.now():%Y-%m-%d %H:%M}", "",
             "Each column is one layer configuration: every layer fake, or one layer real with the others fake.",
             "`ok`: logged in a passing test. `xfail`: only in a test marked as waiting on something not built yet.",
             "`FAILED`: seen only in failing tests. `.`: not seen.", "",
             "## Tests per configuration", "", "| Configuration | Passed | End states |", "| --- | --- | --- |"]
    for c in configs:
        mine = [r for r in rows if r["config"] == c]
        states = defaultdict(int)
        for r in mine:
            for case in r["cases"]:
                states[case["state"]] += 1
        lines.append(f"| {c} | {sum(r['outcome'] == 'passed' for r in mine)}/{len(mine)} | "
                     f"{', '.join(f'{k} {v}' for k, v in sorted(states.items())) or '-'} |")
    lines += ["", "## Master arrows", "", "| # | From | To | Message | " + " | ".join(configs) + " |",
              "| --- | --- | --- | --- | " + " | ".join("---" for _ in configs) + " |"]
    for a in arrows:
        cells = [seen.get(a.message, {}).get(c, ".") for c in configs]
        lines.append(f"| {a.n} | {a.frm} | {a.to} | {a.message} | " + " | ".join(cells) + " |")
    unseen = [a for a in arrows if a.message not in seen]
    lines += ["", "## Not built yet", ""] + ([f"- {a.n} {a.message} ({NOT_BUILT.get(a.n, 'not exercised by any test')})"
                                              for a in unseen] or ["- none"])
    lines += ["", "## Messages not in the master diagram", ""] + ([f"- {x}" for x in sorted(extra)] or ["- none"])
    failed = [r["test"] for r in rows if r["outcome"] not in ("passed", "xfailed")]
    waiting = [r["test"] for r in rows if r["outcome"] == "xfailed"]
    lines += ["", "## Waiting on something not built (expected failures)", ""] + ([f"- {t}" for t in waiting] or ["- none"])
    lines += ["", "## Failing tests", ""] + ([f"- {t}" for t in failed] or ["- none"])
    return "\n".join(lines) + "\n"
