"""Publishing and archive schemas (plan Task 11.0; architecture-overview.md §4.9, §4.11).

The repository's record and its versions are `DocumentRecord` and `DocumentVersion` in reqagent.core.messages (plan
Task O.0); they are not defined again here."""
from datetime import datetime
from typing import Literal

from reqagent.core.envelope import Strict
from reqagent.core.messages import DocumentRecord, Output
from reqagent.core.schema_registry import spec_schema

# The master's archive.write `include` list (§4.9 step 16): what a case archive holds.
ARCHIVE_SECTIONS = ("all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots",
                    "run_records", "case_record")
Section = Literal["all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots",
                  "run_records", "case_record"]


class ArchivedFile(Strict):
    key: str  # in the archive
    source: str  # where it was copied from
    sha256: str


@spec_schema("reqagent.archive.manifest/1.0", "architecture-overview.md §4.9 steps 16-17 (archive contents); plan Task 11.1")
class ArchiveManifest(Strict):
    """What the case archive holds: the archive.write and archive.written fields, the repository's record of each
    document (every version, with its hash), and the files copied per section of `include`. A section the archive cannot
    copy is listed in `missing` with the reason."""
    case_id: str
    final_status: Literal["done", "closed"]
    classification: str
    archive_key: str
    written_at: datetime
    final_outputs: list[Output]
    documents: list[DocumentRecord]
    files: dict[Section | Literal["published"], list[ArchivedFile]]
    missing: dict[Section, str]
