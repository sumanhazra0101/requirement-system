"""Zip adapter (ingestion-layer-spec.md §3, §5): checks the archive, then sends every entry back to the Gateway as a
file of its own; it produces no parts itself. Rejects unsafe paths and links, zip bombs, too many files, too much
unpacked data, and a zip nested deeper than the limit."""
import io
import re
import zipfile

from reqagent.ingestion.adapters import reject, zip_bomb
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult

VERSION = "1.0.0"
NAME = f"zip@{VERSION}"
MB = 1024 * 1024


def _unsafe_path(name: str) -> bool:
    parts = name.replace("\\", "/").split("/")
    return name.startswith(("/", "\\")) or "\\" in name or ".." in parts or bool(re.match(r"^[A-Za-z]:", name))


def run(data: bytes, item, settings) -> AdapterResult:
    limits, depth = settings["adapters"]["zip"], settings.get("depth", 0)  # depth: containers this zip came out of
    if depth >= limits["max_depth"]:
        return reject(item, "unsafe_content", f"zip nested {depth + 1} deep; the limit is {limits['max_depth']} level", NAME)
    z = zipfile.ZipFile(io.BytesIO(data))
    infos = [i for i in z.infolist() if not i.is_dir()]
    for i in infos:
        if _unsafe_path(i.filename):
            return reject(item, "unsafe_content", f"unsafe path {i.filename!r}", NAME)
        if (i.external_attr >> 16) & 0o170000 == 0o120000:
            return reject(item, "unsafe_content", f"symbolic link {i.filename!r}", NAME)
    if len(infos) > limits["max_files"]:
        return reject(item, "too_large", f"{len(infos)} files; the limit is {limits['max_files']}", NAME)
    unpacked = sum(i.file_size for i in infos)
    if unpacked > limits["max_unpacked_mb"] * MB:
        return reject(item, "too_large", f"{unpacked} bytes unpacked; the limit is {limits['max_unpacked_mb']} MB", NAME)
    if why := zip_bomb(z, settings):
        return reject(item, "unsafe_content", why, NAME)
    if any(i.flag_bits & 0x1 for i in infos):
        return reject(item, "unreadable", "encrypted entries", NAME)
    entries = []
    for i in infos:
        with z.open(i) as fh:
            body = fh.read(i.file_size + 1)
        if len(body) > i.file_size:  # the header lied about the size
            return reject(item, "unsafe_content", f"{i.filename!r} is larger than its header says", NAME)
        entries.append((i.filename, body))
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", quality={"entries": len(infos)},
                         coverage=AdapterCoverage(unit="entries", expected=len(infos), covered=len(infos)), blocks=[], embedded=entries)
