import hashlib

from reqagent.ingestion import adapters
from reqagent.ingestion.gateway import detect, load_settings
from reqagent.ingestion.schemas import AdapterResult, FileRejection, WorkItem
from tests.ingestion.files import TYPES


def settings(**thresholds) -> dict:
    from reqagent.config.loader import load_config
    from reqagent.ingestion.gateway import ROOT

    s = load_settings()
    s["thresholds"] = load_config(ROOT / "config").limits.thresholds.model_dump() | thresholds
    return s


def run(name: str, data: bytes, *, depth: int = 0, policy: str = "local_only", s: dict | None = None, hints=None):
    declared = TYPES.get(name.rsplit(".", 1)[-1], "application/octet-stream")
    mime = detect(data, declared)
    item = WorkItem(artifact_id="sha256:" + hashlib.sha256(data).hexdigest(), file_name=name, detected_type=mime,
                    adapter=adapters.for_type(mime), staging_key="s3://reqagent-staging/p/x", classification="internal",
                    model_policy=policy, hints=hints)
    return adapters.run(data, item, (s or settings()) | {"depth": depth}), item


def ok(result) -> AdapterResult:
    assert isinstance(result, AdapterResult), result
    return result


def rejected(result, reason: str) -> FileRejection:
    assert isinstance(result, FileRejection) and result.reason == reason, result
    return result
