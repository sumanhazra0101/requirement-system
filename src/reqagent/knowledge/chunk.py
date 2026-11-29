"""Chunking (plan Task K.4) with langchain-text-splitters' RecursiveCharacterTextSplitter. Size and overlap come from
the collection. Each part is split on its own, so a chunk never spans two parts and carries that part's locator."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

from reqagent.ingestion.schemas import Part
from reqagent.knowledge.schemas import Chunk, Chunking, SourceDocument


def chunk(doc: SourceDocument, parts: list[Part], settings: Chunking) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=settings.size, chunk_overlap=settings.overlap)
    out: list[Chunk] = []
    for part in parts:
        for piece in splitter.split_text(part.text or ""):
            out.append(Chunk(chunk_id=f"{doc.doc_id}-v{doc.version}-{len(out) + 1:04d}", doc_id=doc.doc_id, text=piece,
                             locator=part.locator, token_count=len(piece) // 4 + 1))  # about 4 characters a token
    return out
