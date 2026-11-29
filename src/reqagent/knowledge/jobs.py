"""Index jobs (plan Tasks K.3, K.7). A job indexes one folder into one collection, file by file, each file through
the steps load -> Guardrails -> chunk -> embed -> store. Every step writes a step record and a span. A file stored
with the same bytes is skipped, so a job can be re-run safely; a job whose process stopped is still `running`, and the
next run for the same folder resumes it under the same job ID. The job record keeps counts and errors.

`reqagent knowledge index <collection> <folder> [--fake-embedder]`, `reqagent knowledge list`,
`reqagent knowledge delete <doc_id>`."""
import hashlib
import sys
import uuid
from pathlib import Path

from reqagent.ingestion.schemas import FileRecord, Part
from reqagent.ingestion.to_buffer import QUARANTINE
from reqagent.knowledge.chunk import chunk
from reqagent.knowledge.collections import BUILT_IN
from reqagent.knowledge.embed import EmbedderUnavailable, embed, text_sha
from reqagent.knowledge.load import LoadError, files_in, load, settings
from reqagent.knowledge.schemas import Collection, IndexJob, JobCounts, JobError
from reqagent.knowledge.store import KnowledgeStore
from reqagent.observability import tracing
from reqagent.stores import records


def screen(guardrails, collection: Collection, record: FileRecord, size_bytes: int) -> tuple[list[Part], int]:
    """K.3: every part goes through the Guardrails buffer check. Personal data comes back tokenised; injected,
    hidden or other non-visible parts are quarantined and never indexed. Returns the parts to index and how many
    were held back."""
    checked = guardrails.check_buffer(record, case_id=f"knowledge:{collection.name}", classification=collection.classification,
                                      size_bytes=size_bytes, adapter=record.extraction.adapter.split("@")[0])
    if checked.status == "rejected":
        raise LoadError(record.file_name, "invalid_content", "the Guardrails buffer check rejected the file")
    keep = [p for p in checked.parts if p.visibility == "visible" and not set(p.flags) & QUARANTINE and p.text]
    return keep, len([p for p in checked.parts if p.text]) - len(keep)


class IndexJobs:
    def __init__(self, pool, *, objects, guardrails, embedder, collections: dict[str, Collection]):
        self.pool, self.objects, self.guardrails, self.embedder = pool, objects, guardrails, embedder
        self.collections = collections
        self.store = KnowledgeStore(pool)

    def _step(self, job: IndexJob, name: str, fn, input_: dict, output):
        """One step: its span and its step record (IDs and counts, not content)."""
        component = f"knowledge.{name}"
        with tracing.span(component, run_id=job.job_id) as sp:
            try:
                out = fn()
            except Exception as e:
                records.record_step(self.pool, f"knowledge:{job.collection}", job.job_id, None, component, input_=input_,
                                    output={"error": type(e).__name__, "detail": str(e)[:300]}, status="failed")
                raise
            summary = output(out)
            sp.set(count=next((v for v in summary.values() if isinstance(v, int)), None))
            records.record_step(self.pool, f"knowledge:{job.collection}", job.job_id, None, component, input_=input_,
                                output=summary, status="ok")
            return out

    def _file(self, job: IndexJob, col: Collection, path: Path, mine: dict[str, int], s: dict) -> None:
        c = job.counts
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        loaded = self._step(job, "load", lambda: load([path], col, known=self.store.known(col.name), objects=self.objects, s=s),
                            {"file": path.name, "sha256": sha},
                            lambda r: {"documents": len(r), **({"doc_id": r[0][0].doc_id, "version": r[0][0].version,
                                                                "parts": len(r[0][1].parts)} if r else {})})
        if not loaded:  # the same bytes are indexed already: by this job before it stopped, or by an earlier one
            if sha in mine:  # ponytail: its quarantined count from before the stop is not kept; store it per document if needed
                c.indexed, c.chunks = c.indexed + 1, c.chunks + mine[sha]
            else:
                c.skipped += 1
            return
        [(doc, record)] = loaded
        parts, held = self._step(job, "guardrails", lambda: screen(self.guardrails, col, record, path.stat().st_size),
                                 {"doc_id": doc.doc_id, "parts": len(record.parts)}, lambda r: {"kept": len(r[0]), "quarantined": r[1]})
        chunks = self._step(job, "chunk", lambda: chunk(doc, parts, col.chunking), {"doc_id": doc.doc_id, "parts": len(parts),
                            **col.chunking.model_dump()}, lambda r: {"chunks": len(r), "chunk_ids": [x.chunk_id for x in r]})
        model = getattr(self.embedder, "model", "unknown")
        cache = self.store.cached(model, [text_sha(x.text) for x in chunks])
        vectors = self._step(job, "embed", lambda: embed(chunks, self.embedder, cache), {"chunks": len(chunks), "model": model},
                             lambda r: {"vectors": len(r), "from_cache": sum(text_sha(x.text) in cache for x in chunks)})
        self._step(job, "store", lambda: self.store.replace(doc, chunks, vectors, model=model, job_id=job.job_id),
                   {"doc_id": doc.doc_id, "version": doc.version}, lambda r: {"chunks": len(chunks)})
        c.indexed, c.quarantined, c.chunks = c.indexed + 1, c.quarantined + held, c.chunks + len(chunks)

    def run(self, collection: str, folder) -> IndexJob:
        col = self.collections.get(collection)
        if col is None:
            raise ValueError(f"unknown collection {collection}")
        if collection in BUILT_IN:
            raise ValueError(f"{collection} is filled by its own layer and searched with case.search or past_data.search")
        where = str(Path(folder).resolve())
        files = files_in(folder)
        # ponytail: two jobs on the same folder at once would both run; add a lock if jobs ever run in parallel
        resumed = self.store.running_job(collection, where)
        job = IndexJob(job_id=resumed.job_id if resumed else f"kjob-{uuid.uuid4().hex[:8]}", collection=collection,
                       status="running", counts=JobCounts(files=len(files)))
        mine = self.store.stored_by(job.job_id)
        self.store.save_job(job, where)
        s = settings()
        for path in files:
            try:
                self._file(job, col, path, mine, s)
            except LoadError as e:
                job.counts.failed += 1
                job.errors.append(JobError(file=path.name, reason=e.reason, detail=e.detail))
            except EmbedderUnavailable as e:
                job.errors.append(JobError(file=path.name, reason="embedder_unavailable", detail=str(e)))
                job.status = "failed"
                break
            self.store.save_job(job, where)
        else:
            job.status = "done"
        job = IndexJob.model_validate(job.model_dump())  # the counts must add up
        self.store.save_job(job, where)
        return job


USAGE = "usage: reqagent knowledge index <collection> <folder> [--fake-embedder] | list | delete <doc_id>"


def cli(argv: list[str]) -> int:
    from reqagent.core.settings import Settings
    from reqagent.stores import db

    if not argv or argv[0] not in ("index", "list", "delete") or (argv[0] == "index" and len(argv) < 3) \
            or (argv[0] == "delete" and len(argv) != 2):
        print(USAGE, file=sys.stderr)
        return 2
    pool = db.open_pool(Settings().database_url)
    try:
        store = KnowledgeStore(pool)
        if argv[0] == "list":
            for r in store.report():
                print(f"{r.collection}: {len(r.documents)} documents, {sum(d.chunks for d in r.documents)} chunks")
                for d in r.documents:
                    print(f"  {d.doc_id} v{d.version}: {d.chunks} chunks")
            return 0
        if argv[0] == "delete":
            found = store.delete(argv[1])
            print(f"deleted {argv[1]}" if found else f"{argv[1]}: not found", file=sys.stdout if found else sys.stderr)
            return 0 if found else 1
        return _index(pool, argv[1], argv[2], fake="--fake-embedder" in argv)
    finally:
        pool.close()


def _index(pool, collection: str, folder: str, *, fake: bool) -> int:
    from reqagent.guardrails.service import Guardrails
    from reqagent.knowledge.collections import load_collections
    from reqagent.knowledge.embed import BagOfWordsEmbedder
    from reqagent.knowledge.load import KnowledgeObjects
    from reqagent.stores.embeddings import Embedder
    from reqagent.stores.vault import Vault

    collections = load_collections()
    if collection not in collections:
        print(f"unknown collection {collection}", file=sys.stderr)
        return 2
    from reqagent.core.settings import Settings

    fake = fake or Settings().embeddings == "hash"  # REQAGENT_EMBEDDINGS=hash: the local stand-in while Ollama is down
    embedder = BagOfWordsEmbedder() if fake else Embedder(model=collections[collection].embedding_model)
    jobs = IndexJobs(pool, objects=KnowledgeObjects(pool), guardrails=Guardrails(Vault(pool)), embedder=embedder,
                     collections=collections)
    job = jobs.run(collection, folder)
    print(job.model_dump_json(indent=2))
    return 0 if job.status == "done" else 1
