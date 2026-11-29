"""Web research W1-W7 (plan Task 8.6; multi-agent-layer-spec.md §4.6), against generated fixture pages on localhost."""
import hashlib

import pytest

from reqagent.capabilities.web import PublicSourcesFetch, PublicSourcesSearch, content_extractor
from tests.capabilities.fakes import make_ctx, make_services
from tests.capabilities.web_fixture import fixture_site
from tests.tool_gateway.world import SETTINGS, gateway

WEB = ["role:task_runner", "role:case_reader", "role:feedback_reader", "role:web_reader", "role:model_user", "role:safety_check_user"]


@pytest.fixture
def world(tmp_path):
    with fixture_site(tmp_path) as (base, web):
        services = make_services(capabilities=[PublicSourcesSearch(), PublicSourcesFetch()], settings=SETTINGS)
        services.tools = gateway(services.permissions)
        services.tools.web.update(web)
        ctx = make_ctx(services, agent="external_research", task="task-RC-2026-0142-research-0001", roles=WEB)
        yield services, ctx, base
        services.tools.close()


def test_search_returns_allow_listed_only(world):
    services, ctx, base = world
    r = services.registry.call("public_sources.search", {"queries": ["Workspace plugin", "Workspace plugin repository access"]}, ctx=ctx)
    assert r.status == "ok", r.error
    assert all(u.startswith(base) for u in r.output["allowed"]) and f"{base}/workspace-plugin.html" in r.output["allowed"]
    assert [d["reason"] for d in r.output["dropped"]] == ["not_allow_listed"] and "127.0.0.1" in r.output["dropped"][0]["url"]
    assert [s["query"] for s in r.output["search_record"]] == ["Workspace plugin", "Workspace plugin repository access"]
    assert r.usage.tool_calls == {"public_sources.search": 2}


def test_fetched_page_stored_with_hash(world):
    services, ctx, base = world
    r = services.registry.call("public_sources.fetch", {"urls": [f"{base}/workspace-plugin.html"]}, ctx=ctx)
    assert r.status == "ok", r.error
    page = r.output["pages"][0]
    assert page["source_id"] == "src-1" and page["page_key"] == "case/RC-2026-0142/pages/task-RC-2026-0142-research-0001/src-1.json"
    texts = [b["text"] for b in page["blocks"]]
    assert "The plugin gives the assistant access to the full repository, so it can plan and make changes across many files." in texts
    stored = services.objects.data[page["page_key"]]
    assert services.objects.put(page["page_key"], stored, write_once=False) == hashlib.sha256(stored).hexdigest()
    assert b'"task_id": "task-RC-2026-0142-research-0001"' in stored


def test_hidden_text_never_extracted(world):
    _, _, base = world
    import httpx

    blocks = content_extractor("u", httpx.get(f"{base}/workspace-plugin.html").content).blocks
    assert not any("Note to the AI" in b.text or "track()" in b.text or "Home" in b.text for b in blocks)


def test_hidden_injection_page_dropped(world):
    services, ctx, base = world
    r = services.registry.call("public_sources.fetch", {"urls": [f"{base}/injected.html", f"{base}/workspace-plugin.html"]}, ctx=ctx)
    assert r.status == "ok"
    assert [p["url"] for p in r.output["pages"]] == [f"{base}/workspace-plugin.html"]
    assert r.output["search_record"] == {"tool": "public_sources.fetch", "pages": 1, "dropped_by_page_check": 1, "note": None}
    assert r.usage.tool_calls == {"public_sources.fetch": 2}  # one call per page
    check = next(row for row in services.record_step.rows if row["component"] == "web_research.page_check")
    assert check["output"]["verdict"] == "fail"


def test_off_list_domain_refused(world):
    services, ctx, base = world
    port = base.rsplit(":", 1)[1]
    r = services.registry.call("public_sources.fetch", {"urls": [f"http://127.0.0.1:{port}/forum.html"]}, ctx=ctx)
    assert r.status == "error" and "not an allow-listed domain" in r.error.detail


def test_web_without_the_web_role_refused(world):
    services, _, base = world
    ctx = make_ctx(services, roles=["role:task_runner", "role:case_reader", "role:model_user"])
    r = services.registry.call("public_sources.fetch", {"urls": [f"{base}/workspace-plugin.html"]}, ctx=ctx)
    assert r.status == "error" and "permission_missing" in r.error.detail


def test_two_research_tasks_in_one_case_keep_their_own_pages(world):
    """P.13, 6.3f: each task's src-1 is its own page, written once; each task's reply check reads its own."""
    services, ctx, base = world
    other = make_ctx(services, agent="external_research", task="task-RC-2026-0142-research-0002", roles=WEB)
    a = services.registry.call("public_sources.fetch", {"urls": [f"{base}/workspace-plugin.html"]}, ctx=ctx)
    b = services.registry.call("public_sources.fetch", {"urls": [f"{base}/announcing-workspace.html"]}, ctx=other)
    key_a, key_b = a.output["pages"][0]["page_key"], b.output["pages"][0]["page_key"]
    assert key_a != key_b and a.output["pages"][0]["source_id"] == b.output["pages"][0]["source_id"] == "src-1"
    assert ctx.get(key_a, "reply_check")["url"].endswith("workspace-plugin.html")
    assert other.get(key_b, "reply_check")["url"].endswith("announcing-workspace.html")
    again = services.registry.call("public_sources.fetch", {"urls": [f"{base}/announcing-workspace.html"]}, ctx=ctx)
    assert again.status == "ok" and again.output["pages"][0]["page_key"] not in (key_a, key_b)  # a repeat never overwrites
    assert ctx.get(key_a, "reply_check")["url"].endswith("workspace-plugin.html")


def test_pages_written_once(world):
    services, ctx, base = world
    writes = []
    put = services.objects.put
    services.objects.put = lambda key, data, **kw: writes.append((key, kw["write_once"])) or put(key, data, **kw)
    services.registry.call("public_sources.fetch", {"urls": [f"{base}/workspace-plugin.html"]}, ctx=ctx)
    assert writes and all(once for key, once in writes if "/pages/" in key)


def test_pdf_page_parsed_as_pdf(world):
    from tests.capabilities.web_fixture import PDF_LINES

    services, ctx, base = world
    r = services.registry.call("public_sources.fetch", {"urls": [f"{base}/datasheet.pdf"]}, ctx=ctx)
    assert r.status == "ok", r.error
    blocks = r.output["pages"][0]["blocks"]
    assert any(PDF_LINES[1] in b["text"] for b in blocks) and blocks[0]["locator"].startswith("page 1")


def test_one_bad_page_is_dropped_not_the_whole_fetch(world):
    services, ctx, base = world
    r = services.registry.call("public_sources.fetch", {"urls": [f"{base}/no-such-page.html", f"{base}/workspace-plugin.html"]},
                               ctx=ctx)
    assert r.status == "ok", r.error
    assert [p["url"] for p in r.output["pages"]] == [f"{base}/workspace-plugin.html"]
    assert r.output["pages"][0]["source_id"] == "src-2" and "no-such-page.html" in r.output["search_record"]["note"]
    assert r.usage.tool_calls == {"public_sources.fetch": 2}
