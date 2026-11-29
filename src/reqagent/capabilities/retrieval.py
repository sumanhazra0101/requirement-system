"""Retrieval pipeline R1-R7: case search and RAG over past data (multi-agent-layer-spec.md §4.4; plan Task 8.4).

R1 query_builder: content words for the keyword query, the text as given for the semantic query; no model rewrites it.
R2 keyword_search: Postgres full-text search (stores.indexes), any of the words.
R3 vector_search: pgvector, the query embedded by the index's own embedder.
R4 merge: reciprocal rank fusion, k = 60.
R5 filter: the always-on filters and the caller's, each dropped item recorded with its reason.
R6 rerank: a cross-encoder when enabled in configuration; otherwise skipped, fused order kept.
R7 pack: the top k with their exact text and IDs, within the result and size limits; the search record.
Every stage's candidates and scores go to the step records, for the RAG explorer.

knowledge.search(collection, query) runs the same pipeline over a knowledge collection's chunks (plan Task K.8,
decision D33): the agent must be one of the collection's readers and hold the grant; a hit carries its locator."""
import re
from datetime import date, datetime

from reqagent.capabilities.base import Capability, CapabilityFailed, Ctx
from reqagent.capabilities.schemas import (Candidates, Filtered, Hit, Merged, Packed, Queries, Ranked, RetrievalSearchRecord,
                                           SearchRequest)
from reqagent.core.enums import ReasonCode
from reqagent.knowledge.schemas import KnowledgeSearchRequest

RRF_K = 60
CLASSIFICATION_RANK = {"public": 0, "internal": 1, "restricted": 2}
KNOWLEDGE_FIELDS = ("collection", "title", "as_of", "locator", "sources")
QUARANTINE_FLAGS = ["injection_suspected", "malicious_payload"]
STOP = set("""a an the as we us our you your they them their i me my is are was were be been being am to of in on for at by
with from and or not no nor it its this that these those there here so do does did done can could would should will shall
may might must also only just very all any some fine last next quarter month year week day today yesterday tomorrow ago
about into over than then when what which who whom how why if but because while like such per via""".split())


def query_builder(req: SearchRequest, case_id: str, call: str, classification: str = "internal") -> Queries:
    words = [w for w in re.findall(r"[A-Za-z0-9][\w-]*", req.query_text) if w.lower() not in STOP and len(w) > 1]
    filters = dict(req.filters)
    if call == "case.search":
        filters = {"case_id": case_id, **{k: v for k, v in filters.items() if k in ("file", "kind")}, "exclude_flags": QUARANTINE_FLAGS}
    elif call == "knowledge.search":  # always one collection, and only what the caller's classification allows
        filters = {"collection": req.collection, "classification": classification}
    else:  # always on, after the caller's own: approved records only, and what the caller's classification allows
        filters = {**filters, "approved": True, "classification": classification}
    return Queries(keyword_query=list(dict.fromkeys(w.lower() for w in words)), semantic_query=req.query_text, filters=filters,
                   k=req.k, candidates_per_retriever=20)


def _row(r: dict, case_id: str, call: str) -> dict:
    """An index row as an index record: doc_id, source_kind, text, ref and fields."""
    if call == "case.search":
        pid = r["part_id"]
        return {"doc_id": pid, "source_kind": "part", "text": r["text"], "ref": f"case:{r.get('case_id', case_id)}/parts/{pid}",
                "fields": {"case_id": r.get("case_id", case_id), "file": r.get("source"), "kind": r.get("kind"),
                           "flags": r.get("flags", []), "quarantined": r.get("quarantined", False)}}
    if call == "knowledge.search":
        cid = r["chunk_id"]
        return {"doc_id": cid, "source_kind": "chunk", "text": r["text"], "ref": f"knowledge:{r['collection']}/{r['doc_id']}/chunks/{cid}",
                "fields": {k: r.get(k) for k in (*KNOWLEDGE_FIELDS, "classification")}}
    rid = r["record_id"]
    fields = {k: r.get(k) for k in ("case_id", "account_id", "product_area")} | \
        {"decided_at": str(r.get("decided_at") or r.get("approved_at") or "")[:10] or None,
         "approved": r.get("approved", True), "kind": r.get("kind"), "classification": r.get("classification")}
    return {"doc_id": rid, "source_kind": r.get("kind", "decision"), "text": r["text"],
            "ref": f"past_data:{r.get('case_id')}/{r.get('kind', 'record')}s/{rid}", "fields": fields}


def merge(keyword: Candidates, vector: Candidates) -> Merged:
    """Reciprocal rank fusion: a candidate high in both lists comes first; ties go to the better keyword rank."""
    fused: dict[str, float] = {}
    best: dict[str, int] = {}
    for n, c in enumerate(keyword.candidates, 1):
        fused[c.doc_id] = fused.get(c.doc_id, 0) + 1 / (RRF_K + n)
        best[c.doc_id] = n
    for n, c in enumerate(vector.candidates, 1):
        fused[c.doc_id] = fused.get(c.doc_id, 0) + 1 / (RRF_K + n)
        best.setdefault(c.doc_id, 1000 + n)
    order = sorted(fused, key=lambda d: (-round(fused[d], 4), best[d]))
    return Merged(merged=[{"doc_id": d, "fused": round(fused[d], 4)} for d in order])


def _date(v) -> date | None:
    if not v:
        return None
    return v if isinstance(v, date) and not isinstance(v, datetime) else date.fromisoformat(str(v)[:10])


def _above(record_classification, caller_classification) -> bool:
    """A record the caller's classification doesn't allow; an unknown classification counts as restricted."""
    return CLASSIFICATION_RANK.get(record_classification, 2) > CLASSIFICATION_RANK.get(caller_classification, 0)


def filter_(merged: Merged, records: dict[str, dict], q: Queries, call: str) -> Filtered:
    """R5: what the caller may not see is dropped, with the reason."""
    allowed, dropped = [], []
    f = q.filters
    for c in merged.merged:
        rec = records[c.doc_id]["fields"]
        reason = None
        if call == "case.search":
            if rec.get("quarantined") or set(rec.get("flags") or []) & set(QUARANTINE_FLAGS):
                reason = "quarantined"
            elif rec.get("case_id") != f["case_id"]:
                reason = "other_case"
            elif any(f.get(k) and rec.get(k) != f[k] for k in ("file", "kind")):
                reason = "filtered_out"
        elif call == "knowledge.search":
            if rec.get("collection") != f["collection"]:
                reason = "other_collection"
            elif _above(rec.get("classification"), f["classification"]):
                reason = "above_classification"
        else:
            d = _date(rec.get("decided_at"))
            if not rec.get("approved", True):
                reason = "not_approved"
            elif _above(rec.get("classification"), f["classification"]):
                reason = "above_classification"
            elif f.get("account_id") and rec.get("account_id") != f["account_id"]:
                reason = "other_account"
            elif f.get("product_area") and rec.get("product_area") != f["product_area"]:
                reason = "other_product_area"
            elif (f.get("decided_from") and (d is None or d < _date(f["decided_from"]))) or \
                    (f.get("decided_to") and (d is None or d > _date(f["decided_to"]))):
                reason = "out_of_date_range"
        if reason:
            dropped.append({"doc_id": c.doc_id, "reason": reason})
        else:
            allowed.append(c.doc_id)
    return Filtered(allowed=allowed, dropped=dropped)


def pack(ranked: Ranked, records: dict[str, dict], q: Queries, req: SearchRequest, call: str, filtered: Filtered,
         max_results: int, max_tokens: int) -> Packed:
    """R7: exact text, never a summary, within k, the result limit and the size limit (about 4 characters a token)."""
    results, tokens = [], 0
    keep = ("case_id", "decided_at", "decided_by_role") + (KNOWLEDGE_FIELDS if call == "knowledge.search" else ())
    for item in ranked.ranked[:min(q.k, max_results)]:
        rec = records[item.doc_id]
        cost = len(rec["text"]) // 4 + 1
        if tokens + cost > max_tokens:
            break
        tokens += cost
        results.append(Hit(doc_id=item.doc_id, source_kind=rec["source_kind"], text=rec["text"], ref=rec["ref"],
                           relevance=item.relevance, fields={k: v for k, v in rec["fields"].items() if k in keep} or None))
    counts: dict[str, int] = {}
    for d in filtered.dropped:
        counts[d.reason] = counts.get(d.reason, 0) + 1
    return Packed(results=results, search_record=RetrievalSearchRecord(tool=call, query=req.query_text, filters=req.filters,
                                                                       results=len(results), dropped=counts))


class _Search(Capability):
    input_model = SearchRequest
    output_model = Packed
    spend = "tool_call"
    index: str
    resource: str

    @property
    def binding(self):
        return {"query_builder": None, "keyword_search": ("read", self.resource), "vector_search": ("read", self.resource),
                "merge": None, "filter": ("read", "agent_directory"), "rerank": ("call", "model_gateway"), "pack": None}

    def run(self, req: SearchRequest, ctx: Ctx):
        settings = ctx.services.settings.get("retrieval", {})
        index = ctx.services.indexes.get(self.index)
        if index is None:
            raise CapabilityFailed(ReasonCode.tool_unavailable, f"no {self.index} index")
        call = self.call_name
        q = ctx.run_component("retrieval.query_builder", lambda: query_builder(req, ctx.case_id, call, ctx.classification), req)
        scope = {"case_id": ctx.case_id} if call == "case.search" else {"collection": req.collection} \
            if call == "knowledge.search" else {}
        records: dict[str, dict] = {}

        def retrieve(kind: str) -> Candidates:
            ctx.require("read", self.resource, f"{kind}_search", case_id=ctx.case_id if call == "case.search" else None)
            text = " or ".join(q.keyword_query) if kind == "keyword" else q.semantic_query
            if kind == "keyword" and not q.keyword_query:
                return Candidates(candidates=[], total=0)
            try:
                rows = getattr(index, kind)(text, scope, q.candidates_per_retriever)
            except Exception as e:  # noqa: BLE001 - a store or embedder that is down
                raise CapabilityFailed(ReasonCode.tool_unavailable, f"{self.index} {kind} search: {type(e).__name__}") from None
            for r in rows:
                rec = _row(r, ctx.case_id, call)
                records.setdefault(rec["doc_id"], rec)
            return Candidates(candidates=[{"doc_id": _row(r, ctx.case_id, call)["doc_id"], "score": float(r["score"])} for r in rows],
                              total=len(rows))

        keyword = ctx.run_component("retrieval.keyword_search", lambda: retrieve("keyword"), q, count=None)
        vector = ctx.run_component("retrieval.vector_search", lambda: retrieve("vector"), q)
        merged = ctx.run_component("retrieval.merge", lambda: merge(keyword, vector), {"keyword": keyword, "vector": vector})

        def do_filter():
            ctx.require("read", "agent_directory", "filter", target="access rules")
            return filter_(merged, records, q, call)

        filtered = ctx.run_component("retrieval.filter", do_filter, merged)

        def rerank() -> Ranked:
            fused = {c.doc_id: c.fused for c in merged.merged}
            reranker = getattr(ctx.services, "reranker", None)
            if not settings.get("rerank") or reranker is None:
                return None
            ctx.require("call", "model_gateway", "rerank")  # counted in this tool call, not against llm_calls (§4.4)
            scores = reranker.score(q.semantic_query, [records[d]["text"] for d in filtered.allowed])
            return Ranked(ranked=sorted(({"doc_id": d, "relevance": round(s, 4)} for d, s in zip(filtered.allowed, scores)),
                                        key=lambda x: -x["relevance"]))

        with ctx.span("retrieval.rerank") as sp:
            ranked = rerank()
            if ranked is None:  # off: the fused order is kept, and the step is recorded as skipped
                sp.status("skipped")
                fused = {c.doc_id: c.fused for c in merged.merged}
                ranked = Ranked(ranked=[{"doc_id": d, "relevance": fused[d]} for d in filtered.allowed])
                ctx.record("retrieval.rerank", filtered, ranked, status="skipped")
            else:
                ctx.record("retrieval.rerank", filtered, ranked)
        th = ctx.services.config.limits.thresholds
        return ctx.run_component("retrieval.pack", lambda: pack(ranked, records, q, req, call, filtered,
                                                                settings.get("max_results", th.search_max_results),
                                                                settings.get("max_tokens", th.search_max_tokens)), ranked)


class CaseSearch(_Search):
    """case.search: this case's parts, never quarantined ones."""
    call_name, capability, index, resource = "case.search", "case_search", "case", "case_index"


class PastDataSearch(_Search):
    """past_data.search: approved results of earlier cases."""
    call_name, capability, index, resource = "past_data.search", "rag_past_data", "past_data", "past_data_index"


class KnowledgeSearch(_Search):
    """knowledge.search: one knowledge collection's chunks, for the agents its `readers` list (plan Task K.8)."""
    call_name, capability, index, resource = "knowledge.search", "knowledge_search", "knowledge", "knowledge_index"
    input_model = KnowledgeSearchRequest

    def run(self, req: KnowledgeSearchRequest, ctx: Ctx):
        collections = getattr(ctx.services.indexes.get(self.index), "collections", {})
        if req.collection in ("case", "past_data"):
            raise CapabilityFailed(ReasonCode.internal_error, f"{req.collection} is searched with {req.collection}.search")
        if req.collection not in collections:
            raise CapabilityFailed(ReasonCode.tool_unavailable, f"no knowledge collection {req.collection}")
        if ctx.agent_id not in collections[req.collection].readers:
            raise CapabilityFailed(ReasonCode.internal_error, f"refused: not_a_reader ({ctx.agent_id} may not read {req.collection})")
        packed = super().run(req, ctx)

        def content_check() -> Packed:
            """Chunks were screened when indexed; each is checked again on its way to the agent, as a live record is.
            A chunk with text aimed at the AI, a jailbreak or a malicious payload is dropped and counted."""
            from reqagent.capabilities.live_system import failed_checks

            keep = [h for h in packed.results if not failed_checks(ctx.services.guardrails, h.text)]
            dropped = packed.search_record.dropped | ({"guardrails": len(packed.results) - len(keep)} if len(keep) < len(packed.results) else {})
            return Packed(results=keep, search_record=packed.search_record.model_copy(update={"results": len(keep), "dropped": dropped}))

        return ctx.run_component("retrieval.content_check", content_check, packed)


class PastIndex:
    """The past data index, with each hit's approval date from past data, so the filter can apply a date range, and the
    classification of the case it came from (`classification_of(case_id)`, from case memory), so it can apply the caller's."""

    def __init__(self, index, past_data, classification_of=lambda case_id: None):
        self.index, self.past_data, self.classification_of = index, past_data, classification_of

    def _dated(self, rows):
        for r in rows:
            rec = self.past_data.get(r["record_id"])
            r["approved_at"] = getattr(rec, "approved_at", None)
            r["classification"] = self.classification_of(r["case_id"])
        return rows

    def keyword(self, query, filters, k):
        return self._dated(self.index.keyword(query, filters, k))

    def vector(self, query, filters, k):
        return self._dated(self.index.vector(query, filters, k))
