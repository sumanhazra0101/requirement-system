"""Text adapter: Markdown and plain text (ingestion-layer-spec.md §3, §5). Counts lines; blank lines are an allowed gap.
Front matter and HTML comments are kept as `metadata` blocks."""
import re

from reqagent.ingestion.adapters import reject
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, Gap, TextLocator

VERSION = "1.0.0"
NAME = f"text@{VERSION}"
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def run(data: bytes, item, settings) -> AdapterResult:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        return reject(item, "unsafe_content", f"not valid UTF-8 at byte {e.start}", NAME)
    lines = text.splitlines()
    md = item.detected_type == "text/markdown"
    blocks: list[Block] = []
    path: list[tuple[int, str]] = []  # heading stack: (level, title)
    cur: list[int] = []  # line numbers (1-based) of the block being collected
    kind = "text"

    def flush(visibility="visible"):
        nonlocal cur, kind
        if cur:
            blocks.append(Block(block_no=len(blocks) + 1, kind=kind, text="\n".join(lines[n - 1] for n in cur),
                                locator=TextLocator(heading_path=[t for _, t in path], line_start=cur[0], line_end=cur[-1]),
                                visibility=visibility))
        cur, kind = [], "text"

    def only_headings() -> bool:
        return bool(cur) and all(HEADING.match(lines[n - 1]) for n in cur)

    i = 1
    if md and lines and lines[0].strip() == "---":  # front matter
        end = next((n for n in range(2, len(lines) + 1) if lines[n - 1].strip() == "---"), None)
        if end:
            cur = list(range(1, end + 1))
            flush("metadata")
            i = end + 1
    while i <= len(lines):
        line = lines[i - 1]
        if md and line.lstrip().startswith("<!--"):  # an HTML comment: hidden from readers, so kept as metadata
            flush()
            end = next((n for n in range(i, len(lines) + 1) if "-->" in lines[n - 1]), len(lines))
            cur = list(range(i, end + 1))
            flush("metadata")
            i = end + 1
            continue
        heading = HEADING.match(line) if md else None
        if not line.strip():
            if not only_headings():  # a heading stays with what follows it
                flush()
        elif heading:
            flush()
            level = len(heading.group(1))
            path = [p for p in path if p[0] < level] + [(level, heading.group(2))]
            cur = [i]
        elif md and line.lstrip().startswith("|"):
            if kind != "table":
                flush()
                kind = "table"
            cur.append(i)
        else:
            if kind == "table":
                flush()
            cur.append(i)
        i += 1
    flush()

    blank = [n for n in range(1, len(lines) + 1) if not lines[n - 1].strip()]
    gaps, start = [], None
    for n in blank:
        if start is None or n != prev + 1:
            if start is not None:
                gaps.append(Gap(from_=start, to=prev, reason="blank_lines"))
            start = n
        prev = n
    if start is not None:
        gaps.append(Gap(from_=start, to=prev, reason="blank_lines"))
    covered = sum(b.locator.line_end - b.locator.line_start + 1 for b in blocks) - sum(
        1 for b in blocks for n in range(b.locator.line_start, b.locator.line_end + 1) if not lines[n - 1].strip())
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", quality={"lines": len(lines)},
                         coverage=AdapterCoverage(unit="lines", expected=len(lines), covered=covered, gaps=gaps), blocks=blocks)
