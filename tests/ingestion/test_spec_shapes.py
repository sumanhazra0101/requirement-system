"""What the layer really produces uses only the spec's fields: every key of every hop's output appears in that hop's
worked example (ingestion-layer-spec.md §7). Free-form values (locator variants, quality) are checked by the schemas."""
import pytest

from reqagent.core import schema_registry as reg
from reqagent.ingestion import adapters
from tests.ingestion import files as f
from tests.ingestion.test_package_store import worked_example

pytestmark = pytest.mark.docker
LEAVES = {"locator", "quality", "speaker_proposal"}  # their variants are the schemas' job
SPEC_CONFLICTS = {"cross_checks"}  # adapter_result: the spec's record has extraction.cross_checks, its adapter_result example none


def _spec(heading, n=None):
    found = [e.data for e in reg.spec_examples(["ingestion-layer-spec.md"]) if e.heading.startswith(heading) and (n is None or e.n == n)]
    return found


def _merge(examples):
    """One shape holding every key any of the examples has."""
    if all(isinstance(x, dict) for x in examples):
        keys = {k for x in examples for k in x}
        return {k: _merge([x[k] for x in examples if k in x and x[k] is not None]) for k in keys}
    if all(isinstance(x, list) for x in examples):
        return [_merge([i for x in examples for i in x])] if any(examples) else []
    return None


def _extra(ours, spec, path=""):
    if isinstance(ours, dict) and isinstance(spec, dict):
        out = [f"{path}.{k}" for k in ours if k not in spec and k not in SPEC_CONFLICTS]
        return out + [e for k, v in ours.items() if k in spec and k not in LEAVES for e in _extra(v, spec[k], f"{path}.{k}")]
    if isinstance(ours, list) and isinstance(spec, list) and spec:
        return [e for i in ours for e in _extra(i, spec[0], f"{path}[]")]
    return []


def test_every_hop_uses_only_spec_fields(layer, case_id):
    res = layer.ingest(*f.submission(worked_example() | {"call_note.txt": b"Note for priya.n@globex.example\n"}, case_id=case_id))
    dump = lambda x: x.model_dump(mode="json", by_alias=True)  # noqa: E731
    store = layer.store
    records = [store.get(res.manifest.storage + x.record_key) for x in res.manifest.files if x.record_key]
    from reqagent.ingestion.schemas import FileRecord

    records = [FileRecord.model_validate_json(r) for r in records]
    work = [w for w in [*layer.gateway.register(*f.submission({"x.md": b"x\n"}, case_id=case_id, package_id=None)).work]]
    item = work[0]
    result = adapters.run(f.md(), item.model_copy(update={"artifact_id": "sha256:" + "0" * 64}), layer.settings)
    checks = {
        "registered_package": (dump(res.registered), _merge(_spec("Hop 2", 1))),
        "work_item": (dump(item), _merge([e["body"] for e in _spec("Hop 2", 2)])),
        "adapter_result": (dump(result), _merge(_spec("Hop 3a", 1) + _spec("Hop 3a", 2) + [{"blocks": _spec("Hop 3a", 3)}])),
        "file_record": ([dump(r) for r in records], [_merge(_spec("Hop 4") + _spec("Hop 5", 1) + _spec("Hop 5", 2) + _spec("Hop 5", 3))]),
        "manifest": (dump(res.manifest), _merge(_spec("Hop 6"))),
        "package.ingested": (res.event.body, _merge(_spec("Hop 7"))),
        "rejection_report": (dump(res.report), _merge(_spec("Hop 8", 1))),
        "file_rejection": ([dump(r) for r in res.rejections], [_merge(_spec("Hop 3b"))]),
        "audit_entry": ([dump(a) for a in layer.packages.audit(case_id)], [_merge(_spec("Hop 8", 2))]),
    }
    extra = {hop: _extra(ours, spec) for hop, (ours, spec) in checks.items()}
    assert extra == {hop: [] for hop in checks}
