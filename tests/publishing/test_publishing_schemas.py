"""Publishing, review and channel schemas (plan Task 11.0; architecture-overview.md §4.9, §4.11; B6, GAP-005)."""
import pytest
from pydantic import ValidationError

from reqagent.core.schema_registry import spec_examples
from reqagent.publishing.schemas import ARCHIVE_SECTIONS, ArchiveManifest
from reqagent.review.schemas import ChannelMessage, InboxItem

pytestmark = pytest.mark.spec("architecture-overview.md §4.9, §4.11; B6")
TEXT_FIELDS = {"text", "body", "content", "comment", "statement", "document", "summary", "message"}


def test_channel_message_has_no_document_text_field():
    for model in (ChannelMessage, InboxItem):
        assert not TEXT_FIELDS & set(model.model_fields), model.__name__
    msg = ChannelMessage(channel="slack", to="#proj-genai-dlp", kind="review_request", case_id="RC-2026-0142",
                         ref_id="rev-RC-2026-0142-r1", links=["/reviews/rev-RC-2026-0142-r1"], sent_at="2026-10-16T14:02:40Z")
    with pytest.raises(ValidationError):
        ChannelMessage.model_validate(msg.model_dump() | {"text": "FR-07 Internal tools must block restricted data"})
    with pytest.raises(ValidationError):  # a link, not text dressed up as one
        ChannelMessage.model_validate(msg.model_dump() | {"links": ["Internal tools must block restricted data"]})


def test_archive_manifest_lists_master_contents():
    """The archive's sections are the master's archive.write `include` list, and the manifest refuses any other."""
    [example] = [e.data for e in spec_examples(["architecture-overview.md"]) if isinstance(e.data, dict)
                 and e.data.get("command") == "archive.write"]
    assert list(ARCHIVE_SECTIONS) == example["include"]
    base = {"case_id": "RC-2026-0142", "final_status": "closed", "classification": "internal", "archive_key": "archive/RC-2026-0142/",
            "written_at": "2026-10-19T10:07:00Z", "final_outputs": example["final_outputs"], "documents": []}
    ArchiveManifest.model_validate(base | {"files": {"reviews": []}, "missing": {"run_records": "the orchestrator's record"}})
    with pytest.raises(ValidationError):
        ArchiveManifest.model_validate(base | {"files": {"chat_logs": []}, "missing": {}})
