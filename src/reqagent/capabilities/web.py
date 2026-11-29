"""Web research W1-W7: search allow-listed public sources and fetch pages, checked for safety
(multi-agent-layer-spec.md §4.6; plan Task 8.6).

public_sources.search: W1 search_request (one request per query), W2 search through the tool gateway (a local index of
the fixture site; SearXNG could stand in), W3 allow_list_filter (the domain allow-list in configuration).
public_sources.fetch: W4 fetcher (httpx through the tool gateway; HTML and PDF only, 2 MB a page), W5 content_extractor
(trafilatura, after dropping hidden elements; pdfplumber for a PDF), W6 page_check (the Guardrails Service on every block; a
block that fails is dropped, a page with no block left is dropped), W7 page_store (the page and its blocks, for this task,
written once under the task's own key). A page that fails W4 (status, type, size) or the fetch is dropped and named in the
search record's note; it never fails the other pages."""
import io
import re
from urllib.parse import urlparse

import httpx
import pdfplumber
import trafilatura
from lxml import etree, html as lxml_html

from reqagent.capabilities.base import Capability, CapabilityFailed, Ctx
from reqagent.capabilities.live_system import failed_checks
from reqagent.capabilities.schemas import (AllowedResults, Block, ExtractedContent, FetchedPage, FetchInput, FetchOutput,
                                           PageCheck, SearchResults, WebSearchInput, WebSearchOutput)
from reqagent.core import ids
from reqagent.core.enums import ReasonCode
from reqagent.gateways.tool_gateway import GatewayError

HIDDEN = "//*[@hidden or @aria-hidden='true' or contains(translate(@style,' ',''),'display:none') or " \
         "contains(translate(@style,' ',''),'visibility:hidden')]"


def _gateway(ctx: Ctx, tool: str, args: dict, component: str):
    if ctx.services.tools is None:
        raise CapabilityFailed(ReasonCode.tool_unavailable, "no tool gateway")
    try:
        return ctx.services.tools.call(tool, args, grant_id=ctx.grant.grant_id, component=component, case_id=ctx.case_id)
    except GatewayError as e:
        raise CapabilityFailed(e.reason, e.detail) from None


def allow_list_filter(results: SearchResults, domains: set[str]) -> AllowedResults:
    allowed, dropped = [], []
    for r in results.results:
        (allowed.append(r.url) if (urlparse(r.url).hostname or "") in domains else
         dropped.append({"url": r.url, "reason": "not_allow_listed"}))
    return AllowedResults(allowed=allowed, dropped=dropped, search_record={"tool": "public_sources.search", "query": results.query,
                                                                           "results": len(results.results), "allowed": len(allowed)})


def content_extractor(url: str, body: bytes, content_type: str = "text/html") -> ExtractedContent:
    """Text blocks with a locator; navigation, scripts and hidden elements are dropped. A PDF gives a block per paragraph
    of each page."""
    if content_type == "application/pdf":
        return _pdf_blocks(url, body)
    doc = lxml_html.fromstring(body)
    for el in doc.xpath(HIDDEN):
        el.getparent().remove(el)
    cleaned = lxml_html.tostring(doc, encoding="unicode")
    xml = trafilatura.extract(cleaned, output_format="xml", include_comments=False, favor_recall=True) or "<doc/>"
    blocks, n = [], {"head": 0, "p": 0, "item": 0}
    for el in etree.fromstring(xml.encode()).iter("head", "p", "item"):
        text = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
        if text:
            n[el.tag] += 1
            locator = {"head": "heading", "p": "paragraph", "item": "list item"}[el.tag]
            blocks.append(Block(block_id=f"b{len(blocks) + 1}", locator=f"{locator} {n[el.tag]}", text=text))
    return ExtractedContent(url=url, blocks=blocks)


def _pdf_blocks(url: str, body: bytes) -> ExtractedContent:
    blocks = []
    with pdfplumber.open(io.BytesIO(body)) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            paragraphs = [re.sub(r"\s+", " ", t).strip() for t in re.split(r"\n\s*\n", page.extract_text() or "")]
            for m, text in enumerate((t for t in paragraphs if t), 1):
                blocks.append(Block(block_id=f"b{len(blocks) + 1}", locator=f"page {n} paragraph {m}", text=text))
    return ExtractedContent(url=url, blocks=blocks)


class PublicSourcesSearch(Capability):
    """public_sources.search: W1-W3."""
    call_name = "public_sources.search"
    capability = "web_research"
    input_model = WebSearchInput
    output_model = WebSearchOutput
    spend = "tool_call"
    binding = {"search_request": None, "search": ("call", "public_sources"), "allow_list_filter": ("read", "agent_directory")}

    def units(self, inputs):
        return len(inputs.queries)  # one search call per query

    def run(self, inputs: WebSearchInput, ctx: Ctx):
        per = ctx.services.settings.get("web", {}).get("max_results", 5)
        requests = ctx.run_component("web_research.search_request",
                                     lambda: [{"query": q, "max_results": per} for q in inputs.queries], inputs)
        domains = set(ctx.services.config.allow_lists.get("web_domains", []))
        allowed, dropped, record = [], [], []
        for req in requests:
            found = ctx.run_component("web_research.search", lambda: SearchResults(
                query=req["query"], results=_gateway(ctx, "public_sources.search", req, "search")), req)

            def keep():
                ctx.require("read", "agent_directory", "allow_list_filter", target="public source allow-list")
                return allow_list_filter(found, domains)

            out = ctx.run_component("web_research.allow_list_filter", keep, found)
            allowed += [u for u in out.allowed if u not in allowed]
            dropped += [d.model_dump() for d in out.dropped if d.url not in {x["url"] for x in dropped}]
            record.append(out.search_record.model_dump())
        return {"allowed": allowed, "dropped": dropped, "search_record": record}


class PublicSourcesFetch(Capability):
    """public_sources.fetch: W4-W7, one fetch call per page."""
    call_name = "public_sources.fetch"
    capability = "web_research"
    input_model = FetchInput
    output_model = FetchOutput
    spend = "tool_call"
    binding = {"fetcher": ("call", "public_sources"), "content_extractor": None, "page_check": ("call", "guardrails"),
               "page_store": ("write", "pages")}

    def units(self, inputs):
        return max(1, len(inputs.urls))  # counted per page (§4.6 W4)

    def run(self, inputs: FetchInput, ctx: Ctx):
        cfg = ctx.services.settings.get("web", {})
        types, limit = cfg.get("content_types", ["text/html", "application/pdf"]), cfg.get("max_page_bytes", 2_000_000)
        pages, failed_check, bad = [], 0, []
        for n, url in enumerate(inputs.urls, 1):
            source_id = f"src-{n}"

            def fetch():
                status, ctype, body = _gateway(ctx, "public_sources.fetch", {"url": url}, "fetcher")
                ctype = (ctype or "").split(";")[0].strip()
                if status != 200 or ctype not in types or len(body) > limit:
                    raise CapabilityFailed(ReasonCode.tool_error, f"{url}: status {status}, {ctype}, {len(body)} bytes")
                return FetchedPage(url=url, status=status, content_type=ctype, bytes=len(body), fetched_at=ctx.now), body

            try:
                page, body = ctx.run_component("web_research.fetcher", fetch, {"url": url})
            except CapabilityFailed as e:
                if e.reason != ReasonCode.tool_error:
                    raise  # the gateway is down or refused: no page can be fetched
                bad.append(url)  # this page only: dropped, and named in the search record
                continue
            content = ctx.run_component("web_research.content_extractor", lambda: content_extractor(url, body, page.content_type), page)

            def check():
                ctx.require("call", "guardrails", "page_check", target=url)
                bad = [b.block_id for b in content.blocks if failed_checks(ctx.services.guardrails, b.text)]
                return PageCheck(verdict="fail" if bad else "pass", dropped_blocks=bad)

            verdict = ctx.run_component("web_research.page_check", check, content)
            blocks = [b for b in content.blocks if b.block_id not in verdict.dropped_blocks]
            if not blocks:
                failed_check += 1  # a page with no block left is dropped
                continue
            key = ctx.new_key(ids.page_key(ctx.case_id, f"{ctx.task_id}/{source_id}"))  # this task's own page (P.13, D20)
            stored = {"source_id": source_id, "url": url, "page_key": key, "fetched_at": page.fetched_at,
                      "blocks": [b.model_dump() for b in blocks], "page_check": verdict.verdict}
            ctx.run_component("web_research.page_store", lambda: ctx.put(key, stored | {"task_id": ctx.task_id}, "page_store"),
                              {"url": url})
            pages.append(stored)
        return {"pages": pages, "search_record": {"tool": self.call_name, "pages": len(pages), "dropped_by_page_check": failed_check,
                                                  "note": f"not fetched: {', '.join(bad)}" if bad else None}}


class FixtureSearch:
    """The search behind public_sources.search: a local index of fixture pages (url, title, text), ranked by shared words."""

    def __init__(self, entries: list[dict]):
        self.entries = entries

    def __call__(self, query: str, max_results: int = 5, timeout: float = 20) -> list[dict]:
        words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
        scored = sorted(((len(words & set(re.findall(r"\w+", (e["title"] + " " + e["text"]).lower()))), e) for e in self.entries),
                        key=lambda x: -x[0])
        return [{"url": e["url"], "title": e["title"], "snippet": e["text"][:120]} for s, e in scored if s][:max_results]


def http_fetch(url: str, timeout: float = 20) -> tuple[int, str, bytes]:
    """The fetch behind public_sources.fetch."""
    r = httpx.get(url, timeout=timeout, follow_redirects=False)
    return r.status_code, r.headers.get("content-type", ""), r.content
