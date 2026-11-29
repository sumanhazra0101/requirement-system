"""IDs and object keys, in the formats the specs use. Every key is built here and nowhere else."""
import hashlib
import secrets
from datetime import date, datetime

PACKAGES = "s3://reqagent-packages"
STAGING = "s3://reqagent-staging"
AGENT_SHORT = {"live_system_verifier": "live", "external_research": "research", "precedent": "past"}
DOC_KINDS = ("brd", "erd")


# --- IDs ---------------------------------------------------------------------
def case_id(year: int, seq: int) -> str:
    return f"RC-{year}-{seq:04d}"


def package_id(day: date, seq: int) -> str:
    return f"pkg-{day.isoformat()}-{seq:04d}"


def run_id(case: str, n: int) -> str:
    return f"run-{case}-{n:02d}"


def task_id(case: str, agent: str, n: int) -> str:
    return f"task-{case}-{AGENT_SHORT[agent]}-{n:04d}"


def policy_task_id(case: str, round_: int) -> str:
    """The Policy Agent's task is scoped to a case and a review round (plan decision D19)."""
    return f"policy-{case}-r{round_}"


def part_id(artifact_sha256: str, extraction_version: str, n: int) -> str:
    return f"part_{artifact_sha256[:8]}_{extraction_version}_{n:04d}"


def message_id() -> str:
    return f"msg-{secrets.token_hex(4)}"


def trace_id() -> str:
    """Set once per case by the Gateway and reused for every later package of the case."""
    return f"tr-{secrets.token_hex(4)}"


def otel_trace_id(trace: str) -> int:
    """The 128-bit OpenTelemetry trace ID for a case's trace_id, so one case is one trace."""
    return int.from_bytes(hashlib.sha256(trace.encode()).digest()[:16], "big")


def doc_id(kind: str, case: str) -> str:
    if kind not in DOC_KINDS:
        raise ValueError(f"unknown document kind {kind!r}")
    return f"{kind}-{case}"


# --- Keys --------------------------------------------------------------------
def _artifact(artifact_id: str) -> str:
    return artifact_id.replace("sha256:", "sha256-")


def manifest_key(case: str, package: str) -> str:
    return f"{PACKAGES}/{case}/{package}/manifest.json"


def original_key(case: str, package: str, artifact_id: str, ext: str) -> str:
    return f"{PACKAGES}/{case}/{package}/originals/{_artifact(artifact_id)}.{ext}"


def derived_key(case: str, package: str, part: str, ext: str) -> str:
    return f"{PACKAGES}/{case}/{package}/derived/{part}.{ext}"


def record_key(artifact_id: str) -> str:
    """Relative to the package prefix, as in the manifest."""
    return f"parts/{_artifact(artifact_id)}.json"


def staging_key(package: str, artifact_id: str) -> str:
    return f"{STAGING}/{package}/{_artifact(artifact_id)}"


def result_key(case: str, task: str) -> str:
    return f"case/{case}/results/{task}.json"


def checkpoint_key(case: str, task: str, attempt: int, step: str) -> str:
    return f"case/{case}/checkpoints/{task}/{attempt}-{step}.json"


def snapshot_key(case: str, entity: str, at: datetime) -> str:
    return f"case/{case}/snapshots/{entity}-{at.strftime('%Y-%m-%dT%H-%M-%SZ')}.json"


def page_key(case: str, source: str) -> str:
    return f"case/{case}/pages/{source}.json"


def draft_requirements_key(case: str, round_: int) -> str:
    return f"case/{case}/work/draft_requirements_r{round_}.json"


def output_key(case: str, kind: str, version: int | str, fmt: str) -> str:
    tag = version if version == "final" else f"v{version}"
    return f"case/{case}/outputs/{kind}_{tag}.{fmt}"


def review_pack_key(case: str, version: int | str) -> str:
    return output_key(case, "review_pack", version, "json")


def provenance_key(case: str, version: int | str) -> str:
    return output_key(case, "provenance", version, "json")


def archive_key(case: str) -> str:
    return f"archive/{case}/"
