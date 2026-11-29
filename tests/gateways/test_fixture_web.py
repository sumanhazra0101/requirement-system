"""The stand-in for the public web: the dataset's fixture pages, under the spec's own URLs (no network)."""
from reqagent.gateways.fixture_web import fixture_web


def test_search_finds_pages_and_fetch_returns_them_by_their_spec_url():
    web = fixture_web()
    hits = web["search"]("workspace plugin", 5)
    assert "https://docs.vendor.example/workspace-plugin" in [h["url"] for h in hits]
    status, ctype, body = web["fetch"]("https://docs.vendor.example/workspace-plugin", 5)
    assert status == 200 and ctype.startswith("text/html") and b"Workspace" in body
    assert web["fetch"]("https://elsewhere.example/x", 5)[0] == 404


def test_the_specs_hosts_are_allow_listed():
    from pathlib import Path

    import yaml

    domains = yaml.safe_load(Path("config/allow_lists.yaml").read_text())["web_domains"]
    assert {"docs.vendor.example", "blog.vendor.example"} <= set(domains) and "forum.random.example" not in domains
