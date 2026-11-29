"""Loading (plan Task K.2). Each file is parsed by the ingestion adapters and turned into parts by the ingestion
layer's own buffer builder, exactly as a case file is, so every part keeps its locator. The file goes to the object
store (bucket reqagent-knowledge) under its SHA-256, so loading it again writes nothing new.

Markdown front matter becomes the document's metadata, never a part. Consecutive visible blocks under the same heading
become one part, so a heading is a part boundary (the corpus treats each heading as a chunk boundary) and the chunker
never joins two sections. A file already indexed with the same bytes is skipped; a changed one gets the next version."""
import hashlib
import json
import mimetypes
from pathlib import Path

import yaml

from reqagent.config.loader import load_config
from reqagent.ingestion import adapters
from reqagent.ingestion.gateway import ROOT, detect, load_settings
from reqagent.ingestion.schemas import Block, FileRecord, FileRejection, TextLocator, WorkItem
from reqagent.ingestion.to_buffer import build
from reqagent.knowledge.schemas import Collection, SourceDocument
from reqagent.stores.objects import ObjectStore

BUCKET = "reqagent-knowledge"


class LoadError(ValueError):
    def __init__(self, file: str, reason: str, detail: str):
        super().__init__(f"{file}: {reason}: {detail}")
        self.file, self.reason, self.detail = file, reason, detail


class KnowledgeObjects(ObjectStore):
    """The object store, with the knowledge bucket that stores.objects does not list."""

    @staticmethod
    def split(key: str) -> tuple[str, str]:
        prefix = f"s3://{BUCKET}/"
        return (BUCKET, key[len(prefix):]) if key.startswith(prefix) and key != prefix else ObjectStore.split(key)


def object_key(collection: str, sha256: str, file_name: str) -> str:
    return f"s3://{BUCKET}/{collection}/{sha256}/{file_name}"


def settings() -> dict:
    """The ingestion settings, with no limit on a part's length: the chunker splits sections, not the buffer builder."""
    s = load_settings()
    return s | {"thresholds": load_config(ROOT / "config").limits.thresholds.model_dump(), "depth": 0,
                "part_max_chars": s["max_chars"]}


def files_in(folder_or_files) -> list[Path]:
    if isinstance(folder_or_files, (str, Path)) and Path(folder_or_files).is_dir():
        return sorted(p for p in Path(folder_or_files).rglob("*") if p.is_file() and not p.name.startswith("."))
    return [Path(p) for p in ([folder_or_files] if isinstance(folder_or_files, (str, Path)) else folder_or_files)]


def _front_matter(blocks: list[Block]) -> tuple[dict, list[Block]]:
    first = blocks[0] if blocks else None
    if first and first.visibility == "metadata" and isinstance(first.locator, TextLocator) and first.locator.line_start == 1 \
            and (first.text or "").startswith("---"):
        front = yaml.safe_load("\n".join(first.text.splitlines()[1:-1])) or {}
        return json.loads(json.dumps(front, default=str)), blocks[1:]  # dates as ISO strings
    return {}, blocks


def _joinable(a: Block, b: Block) -> bool:
    return all(isinstance(x.locator, TextLocator) and x.visibility == "visible" and x.text for x in (a, b)) \
        and a.locator.heading_path == b.locator.heading_path


def sections(blocks: list[Block]) -> list[Block]:
    """Consecutive visible text blocks under the same heading, as one block."""
    out: list[Block] = []
    for b in blocks:
        if out and _joinable(out[-1], b):
            a = out[-1]
            out[-1] = a.model_copy(update={"kind": "text", "text": f"{a.text}\n\n{b.text}",
                                           "locator": a.locator.model_copy(update={"line_end": b.locator.line_end})})
        else:
            out.append(b)
    return out


def load(folder_or_files, collection: Collection, *, known: dict[str, tuple[str, int]] | None = None, objects=None,
         s: dict | None = None) -> list[tuple[SourceDocument, FileRecord]]:
    """Each new or changed file as its document and its parts. `known` is doc_id -> (sha256, version) already indexed.
    A file the adapters reject raises LoadError."""
    known = known or {}
    indexed = {sha for sha, _ in known.values()}
    s = s or settings()
    out = []
    for path in files_in(folder_or_files):
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if sha in indexed:
            continue
        mime = detect(data, mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        adapter = adapters.for_type(mime)
        if adapter is None:
            raise LoadError(path.name, "unsupported_type", mime)
        key = object_key(collection.name, sha, path.name)
        item = WorkItem(artifact_id=f"sha256:{sha}", file_name=path.name, detected_type=mime, adapter=adapter, staging_key=key,
                        classification=collection.classification, model_policy="local_only")
        result = adapters.run(data, item, s)
        if isinstance(result, FileRejection):
            raise LoadError(path.name, result.reason, result.detail)
        front, blocks = _front_matter(result.blocks)
        record = build(result.model_copy(update={"blocks": sections(blocks)}), item, s)
        doc_id = str(front.get("doc_id") or path.stem)
        headings = [p.locator.heading_path[0] for p in record.parts if isinstance(p.locator, TextLocator) and p.locator.heading_path]
        if objects is not None:
            objects.put(key, data, write_once=True, content_type=mime)
        out.append((SourceDocument(doc_id=doc_id, collection=collection.name, source_uri=key, sha256=sha,
                                   version=known.get(doc_id, ("", 0))[1] + 1,
                                   title=str(front.get("title") or (headings[0] if headings else path.name)),
                                   metadata={"classification": collection.classification} |
                                   {k: v for k, v in front.items() if k not in ("doc_id", "title")}), record))
    return out
