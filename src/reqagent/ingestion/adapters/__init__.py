"""Adapter registry (ingestion-layer-spec.md §8.3). One module per format; each has VERSION and
`run(data, item, settings) -> AdapterResult | FileRejection`. Adding a format means a module and a line in TYPES."""
import importlib

from reqagent.ingestion.schemas import FileRejection, WorkItem

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
XLSM = "application/vnd.ms-excel.sheet.macroEnabled.12"
DOCM = "application/vnd.ms-word.document.macroEnabled.12"
PPTM = "application/vnd.ms-powerpoint.presentation.macroEnabled.12"

TYPES = {  # adapter -> the detected types it handles (§3)
    "text": ["text/markdown", "text/plain"],
    "pdf": ["application/pdf"],
    "office": [DOCX, XLSX, PPTX, XLSM, DOCM, PPTM],  # macro-enabled variants are routed here and rejected
    "email": ["message/rfc822"],
    "chat_export": ["application/json"],
    "audio": ["audio/mpeg", "audio/wav", "audio/mp4"],
    "video": ["video/mp4", "video/quicktime"],
    "image": ["image/png", "image/jpeg"],
    "zip": ["application/zip"],
}
MODULE = {"chat_export": "chat"}  # adapter name -> module, where they differ


def for_type(mime: str) -> str | None:
    return next((name for name, types in TYPES.items() if mime in types), None)


def module(name: str):
    return importlib.import_module(f"{__name__}.{MODULE.get(name, name)}")


def reject(item: WorkItem, reason: str, detail: str, raised_by: str) -> FileRejection:
    return FileRejection(artifact_id=item.artifact_id, file_name=item.file_name, reason=reason, detail=detail, raised_by=raised_by)


def run(data: bytes, item: WorkItem, settings: dict):
    """Run the file's adapter. A parser that fails outright makes the file `unreadable` (§8.3)."""
    mod = module(item.adapter)
    try:
        return mod.run(data, item, settings)
    except Exception as e:  # noqa: BLE001 - any parser failure is the file's, not the pipeline's
        return reject(item, "unreadable", f"{type(e).__name__}: {e}"[:300], f"{item.adapter}@{mod.VERSION}")


def md_table(rows: list[list[str]]) -> str:
    """A table as Markdown; the first row is the header."""
    cell = lambda v: (v or "").replace("|", "\\|").replace("\n", " ").strip()  # noqa: E731
    width = max(len(r) for r in rows)
    rows = [[cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * width]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows[1:]])


def zip_bomb(z, settings: dict) -> str | None:
    """Why a zip container (a zip, or an Office file) is unsafe to unpack, or None."""
    infos = z.infolist()
    unpacked = sum(i.file_size for i in infos)
    packed = sum(i.compress_size for i in infos) or 1
    ratio, limit = unpacked / packed, settings["thresholds"]["zip_ratio"]
    if ratio > limit:
        return f"compression ratio {ratio:.0f}:1 is above the {limit}:1 limit (zip bomb)"
    return None
