"""One package through every real layer behind the real orchestrator, with the mock model, then the outputs folder."""
import json

import pytest

from reqagent.core.settings import Settings
from reqagent.stores import records as rec
from tests.conftest import TEST_DB
from tests.ingestion import files as f
from tests.ingestion.conftest import ring  # noqa: F401 - a fake Keychain holding a vault key

pytestmark = [pytest.mark.docker, pytest.mark.timeout(600)]
REVIEWS = "tests/review/reviews/RC-2026-0142/approve-round-1.json"


@pytest.fixture
def package(tmp_path):
    files = {"prd_v0.3.md": f.md(), "slack_export.json": f.slack(), "email_thread.eml": f.eml(), "mockup.png": f.png()}
    sub, files = f.submission(files)
    folder = tmp_path / "package"
    folder.mkdir()
    (folder / "package.json").write_text(json.dumps(sub))
    for name, data in files.items():
        (folder / name).write_bytes(data)
    return folder


def test_package_runs_end_to_end_and_every_output_is_valid(pg, ring, package, tmp_path):
    from reqagent import system as sysmod
    from reqagent.outputs import write_outputs

    system = sysmod.build_system(Settings(_env_file=None, database_url=TEST_DB, mock_model=True, embeddings="hash"), pool=pg)
    try:
        case_id = sysmod.run_package(system, package, reviews=REVIEWS)
        out = write_outputs(system, case_id, tmp_path / "outputs")
    finally:
        system.close()
    assert rec.get_case(pg, case_id)["state"] == "done", rec.failures(pg, case_id)
    assert {p.name for p in (out / "documents").iterdir()} >= {"brd-v1.json", "brd-v2.json", "erd-v2.pdf"}
    assert "## context.organise_topics" in (out / "run" / "reasoning.md").read_text()  # the checked reasoning is exported
    report = (out / "validation.md").read_text()
    assert ", 0 with problems." in report, report
