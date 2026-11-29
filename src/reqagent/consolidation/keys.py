"""Object keys of the consolidation layer's own work files. Keys shared with other layers (outputs, results, the
review pack, the provenance index, the draft) are built in reqagent.core.ids; these are the layer's own. The spec writes
them with its box labels (`reasoning/K2-T4.json`, `checkpoints/K7.json`); the prototype uses plain names."""


def work(case_id: str, round_: int, kind: str, name: str) -> str:
    return f"case/{case_id}/consolidation/round-{round_}/{kind}/{name}.json"


def reasoning(case_id: str, round_: int, name: str) -> str:
    return work(case_id, round_, "reasoning", name)


def checkpoint(case_id: str, round_: int, name: str) -> str:
    return work(case_id, round_, "checkpoints", name)
