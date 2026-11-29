"""Email, chat, image and zip adapters (plan Task 6.4, ingestion-layer-spec.md §3, §5)."""
import json
import zipfile

import pytest

from tests.ingestion import files as f
from tests.ingestion.adapters.helpers import ok, rejected, run, settings


@pytest.mark.spec("ingestion-layer-spec.md §5 Email")
def test_email_quoted_reply_removed():
    r = ok(run("mail.eml", f.eml(attachment=b"# notes\n"))[0])
    body = next(b for b in r.blocks if b.locator.part == "body")
    assert "We will block pasted prompts" in body.text and "Logging is not enough" not in body.text and "Director" not in body.text
    quoted = next(b for b in r.blocks if b.locator.part == "quoted_reply")
    assert "> Logging is not enough for us." in quoted.text  # kept, as its own part: nothing is dropped
    assert "Director of Product" in next(b for b in r.blocks if b.locator.part == "signature").text
    headers = next(b for b in r.blocks if b.locator.part == "headers")
    assert headers.visibility == "metadata" and "Subject: Pilot scope" in headers.text
    assert all(b.locator.message_id == "m-001@northwind.example" for b in r.blocks)
    assert r.embedded == [("notes.md", b"# notes\n")]
    assert r.coverage.unit == "mime_parts" and r.coverage.expected == r.coverage.covered == 2


@pytest.mark.spec("ingestion-layer-spec.md §4 chat export locator")
def test_chat_one_part_per_message_with_locator():
    r = ok(run("slack.json", f.slack())[0])
    texts = [b for b in r.blocks if b.kind == "text"]
    assert len(texts) == 5 and r.coverage.expected == r.coverage.covered == 5 and r.coverage.unit == "messages"
    inj = next(b for b in texts if b.text == f.INJECTION)
    loc = inj.locator
    assert (loc.channel, loc.message_id, loc.thread_id, loc.author) == ("C04PROJGENAI", "1697356800.004200", None, "Marco Bianchi")
    assert loc.sent_at.isoformat() == "2023-10-15T08:00:00.004200+00:00"
    reply = next(b for b in texts if b.text.startswith("Agreed"))
    assert reply.locator.thread_id == "1697356700.000100"
    assert any(b.text == "[message deleted]" for b in texts)
    shared, = [b for b in r.blocks if b.kind == "unparsed"]
    assert shared.media.mime == "application/pdf" and shared.media.ref == "shared:spec.pdf"
    assert r.quality["reactions"] == 2  # counted, not turned into parts


def test_chat_teams_export():
    teams = {"channel": "General", "messages": [{"id": "m1", "createdDateTime": "2026-10-15T08:00:00Z",
                                                 "from": {"user": {"displayName": "Priya Nair"}}, "body": {"content": "<p>Block it</p>"}}]}
    r = ok(run("teams.json", json.dumps(teams).encode())[0])
    assert r.blocks[0].text == "Block it" and r.blocks[0].locator.author == "Priya Nair"


def test_json_that_is_not_an_export_rejected():
    rejected(run("data.json", b'{"rows": [1, 2]}')[0], "unsafe_content")


@pytest.mark.spec("ingestion-layer-spec.md §8.3 Image")
def test_image_ocr_text_present():
    r, item = run("mockup.png", f.png())
    r = ok(r)
    b, = r.blocks
    assert b.kind == "image" and "Policy editor" in b.text and b.locator.region == "whole"
    assert b.media.ref == f"artifact:{item.artifact_id}" and b.media.mime == "image/png"
    assert r.method == "ocr" and r.coverage.unit == "text_regions" and r.coverage.expected == r.coverage.covered >= 1


def test_image_bomb_rejected():
    rejected(run("bomb.png", f.huge_png(41))[0], "unsafe_content")


@pytest.mark.parametrize("name", ["../evil.md", "/etc/evil.md", "a/../../evil.md", "C:/evil.md", "a\\..\\evil.md"])
@pytest.mark.spec("ingestion-layer-spec.md §3 zip unsafe paths")
def test_zip_path_traversal_rejected(name):
    assert "unsafe path" in rejected(run("pkg.zip", f.zip_of({"ok.md": b"ok", name: b"x"}))[0], "unsafe_content").detail


def test_zip_symlink_rejected():
    import io

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        info = zipfile.ZipInfo("link")
        info.external_attr = 0o120777 << 16
        z.writestr(info, "/etc/passwd")
    rejected(run("pkg.zip", buf.getvalue())[0], "unsafe_content")


@pytest.mark.spec("ingestion-layer-spec.md §3 zip bomb")
def test_zip_ratio_rejected():
    rej = rejected(run("bomb.zip", f.zip_of({"zeros.txt": b"\x00" * 5_000_000}))[0], "unsafe_content")
    assert "ratio" in rej.detail


def test_zip_ratio_from_config():
    data = f.zip_of({"zeros.txt": b"0" * 200_000})
    ok(run("z.zip", data, s=settings(zip_ratio=10_000))[0])
    rejected(run("z.zip", data, s=settings(zip_ratio=5))[0], "unsafe_content")


def test_zip_limits():
    s = settings()
    s["adapters"]["zip"]["max_files"] = 2
    rejected(run("many.zip", f.zip_of({f"{i}.md": b"x" for i in range(3)}), s=s)[0], "too_large")


def test_zip_nested_too_deep_rejected():
    inner = f.zip_of({"a.md": b"a"})
    ok(run("outer.zip", f.zip_of({"inner.zip": inner}))[0])  # one level: the entry goes back to the Gateway
    assert "nested" in rejected(run("inner.zip", inner, depth=1)[0], "unsafe_content").detail


def test_zip_entries_go_back_to_the_gateway():
    r = ok(run("pkg.zip", f.zip_of({"docs/a.md": b"# a\n", "b.png": f.png()}))[0])
    assert r.blocks == [] and sorted(n for n, _ in r.embedded) == ["b.png", "docs/a.md"]
    assert r.coverage.unit == "entries" and r.coverage.expected == r.coverage.covered == 2


def test_encrypted_zip_unreadable():
    data = bytearray(f.zip_of({"a.md": b"a"}, compression=zipfile.ZIP_STORED))
    data[6] |= 0x1  # the local header's "encrypted" bit
    cd = data.rfind(b"PK\x01\x02")
    data[cd + 8] |= 0x1  # and the central directory's
    rejected(run("enc.zip", bytes(data))[0], "unreadable")
