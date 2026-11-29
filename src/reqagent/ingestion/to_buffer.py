"""To-buffer (ingestion-layer-spec.md §4 "LLM format of a part", §5, §8.4): turns an adapter result into a file record.
It orders the blocks, splits long text on natural boundaries, gives every part a stable ID, renders each part's
`llm_content` with the current template, and checks coverage. It never rewords content and never calls a model."""
import re

from pydantic import TypeAdapter

from reqagent.ingestion.schemas import (AdapterResult, ChatLocator, Coverage, DocLocator, EmailLocator, Extraction, FileRecord,
                                        FrameLocator, Gap, ImageLocator, Locator, Media, Part, Speaker, TextLocator, TimeLocator,
                                        WorkItem)

ALLOWED_GAPS = {"text": {"blank_lines"}, "audio": {"silence", "music"}, "video": {"silence"}}  # §5
QUARANTINE = {"injection_suspected", "malicious_payload"}
_locator = TypeAdapter(Locator)


def seconds(t: str) -> float:
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def at(loc) -> str:
    """The `at` attribute: where the part sits in the original (§4)."""
    if isinstance(loc, TextLocator):
        lines = f"lines {loc.line_start}-{loc.line_end}"
        return f"{' > '.join(loc.heading_path)}, {lines}" if loc.heading_path else lines
    if isinstance(loc, DocLocator):
        where = f"p.{loc.page}" if loc.page else f"sheet {loc.sheet}" if loc.sheet else f"slide {loc.slide}" if loc.slide else ""
        head = " ".join(x for x in (where, f"§{loc.section}" if loc.section else "") if x)
        if loc.line_start is not None:
            head += f", lines {loc.line_start}-{loc.line_end}"
        if loc.region:
            head += " region " + ",".join(str(round(v)) for v in loc.region)
        return head
    if isinstance(loc, EmailLocator):
        return f"{loc.message_id} {loc.part}"
    if isinstance(loc, ChatLocator):
        return f"{loc.channel}/{loc.message_id}"
    if isinstance(loc, TimeLocator):
        return f"{loc.start}-{loc.end}"
    if isinstance(loc, FrameLocator):
        return f"frame {loc.frame_at}"
    if isinstance(loc, ImageLocator):
        return "whole image" if loc.region == "whole" else "region " + ",".join(str(round(v)) for v in loc.region)
    raise TypeError(type(loc))


def _attr(v: str) -> str:
    return str(v).replace('"', "&quot;")


def _get(obj, key):
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key)


def render(part: dict, source: str, *, image_ok: bool = True) -> list[dict]:
    """A part in the exact form an LLM receives: one text item in a <part> tag, plus the image item for an image part
    when `image_ok` (To-buffer: yes; the Guardrails Service: only if the vision check passed)."""
    loc = part["locator"] if not isinstance(part["locator"], dict) else _locator.validate_python(part["locator"])
    kind, flags, media = part["kind"], set(part.get("flags") or []), part.get("media")
    attrs = [("id", part["part_id"]), ("kind", kind), ("source", source), ("at", at(loc))]
    if sp := part.get("speaker"):
        label = _get(sp, "label")
        who = [x for x in (_get(sp, "proposed_participant"), _get(sp, "org"), _get(sp, "side"), _get(sp, "role")) if x]
        attrs.append(("speaker", f"{label} (proposed: {', '.join(who)})" if _get(sp, "proposed_participant") else label))
    if part.get("visibility", "visible") != "visible":
        attrs.append(("visibility", part["visibility"]))
    if part.get("derived"):
        attrs.append(("derived", "true"))
    if "low_confidence" in flags:
        attrs.append(("low_confidence", "true"))
    quarantined = bool(flags & QUARANTINE)
    if quarantined:
        body = "[quarantined: content withheld from agents]"
    elif kind == "unparsed":
        # The spec's stub names TYPE and SIZE, but a part has no size field (spec conflict): the size is not shown.
        body = f"[embedded object not parsed: {_get(media, 'mime') if media else 'unknown type'}, size not recorded]"
    else:
        text = part.get("text") or ""
        if kind == "image":
            text = f"OCR: {text}" if text else "OCR: (no text found)"
        body = re.sub(r"<(/?)part", r"&lt;\1part", text, flags=re.I)
    tag = " ".join(f'{k}="{_attr(v)}"' for k, v in attrs)
    items = [{"type": "text", "text": f"<part {tag}>\n{body}\n</part>"}]
    if kind == "image" and media and image_ok and not quarantined:
        items.append({"type": "image", "ref": _get(media, "ref"), "mime": _get(media, "mime")})
    return items


def split(text: str, limit: int, seps=("\n\n", "\n", ". ", " ")) -> list[str]:
    """Pieces of at most `limit` characters, cut at the largest natural boundary that fits."""
    if len(text) <= limit:
        return [text]
    if not seps:
        return [text[i:i + limit] for i in range(0, len(text), limit)]
    sep, units = seps[0], text.split(seps[0])
    out, cur = [], ""
    for u in units:
        cand = f"{cur}{sep}{u}" if cur else u
        if len(cand) <= limit:
            cur = cand
            continue
        if cur:
            out.append(cur)
        if len(u) > limit:
            out.extend(split(u, limit, seps[1:]))
            cur = ""
        else:
            cur = u
    if cur:
        out.append(cur)
    return [p.strip() for p in out if p.strip()]


def _gap_size(g: Gap) -> float:
    if isinstance(g.from_, str) and ":" in g.from_:
        return seconds(str(g.to)) - seconds(g.from_)
    return int(g.to) - int(g.from_) + 1


def _recount(result: AdapterResult) -> int | None:
    """Units the blocks themselves show, for the units that can be counted from locators."""
    if result.coverage.unit == "pages":
        found = {b.locator.page for b in result.blocks if isinstance(b.locator, DocLocator) and b.locator.page}
    elif result.coverage.unit == "messages":
        found = {b.locator.message_id for b in result.blocks if isinstance(b.locator, ChatLocator)}
    else:
        return None
    return len(found) + int(result.quality.get("empty_units", 0))


def coverage(result: AdapterResult, adapter: str, parts: list[Part]) -> Coverage:
    """§5: complete when covered equals expected or every gap has an allowed reason; otherwise the gap is listed."""
    c = result.coverage
    allowed = ALLOWED_GAPS.get(adapter, set())
    gaps = list(c.gaps)
    explained = sum(_gap_size(g) for g in gaps if g.reason in allowed)
    unexplained = sum(1 for g in gaps if g.reason not in allowed)
    recount = _recount(result)
    if recount is not None and recount != c.covered:
        gaps.append(Gap(from_=recount, to=c.covered, reason=f"cross-check: blocks cover {recount} {c.unit}, the adapter counted {c.covered}"))
        unexplained += 1
    if c.expected is not None and c.covered + explained < c.expected and not unexplained:
        gaps.append(Gap(from_=c.covered, to=c.expected, reason="unexplained"))
        unexplained += 1
    complete = c.expected is not None and unexplained == 0 and c.covered + explained >= c.expected
    return Coverage(unit=c.unit, expected=c.expected, covered=c.covered, gaps=gaps, unexplained_gaps=unexplained,
                    unparsed_parts=sum(1 for p in parts if p.kind == "unparsed"), complete=complete)


def _order(b) -> tuple:
    loc = b.locator
    if isinstance(loc, TimeLocator):
        return (seconds(loc.start), b.block_no)
    if isinstance(loc, FrameLocator):
        return (seconds(loc.frame_at), b.block_no)
    if isinstance(loc, DocLocator) and loc.page:
        return (loc.page, b.block_no)
    return (0, b.block_no)


def build(result: AdapterResult, item: WorkItem, settings: dict) -> FileRecord:
    hexid = item.artifact_id.split(":", 1)[1][:8]
    ev, limit = settings["extraction_version"], settings["part_max_chars"]
    low = settings["thresholds"]["low_confidence"]
    people = {p.participant_id: p for p in (item.hints.participants if item.hints else [])}
    parts, n = [], 0
    for b in sorted(result.blocks, key=_order):
        pieces = split(b.text, limit) if b.kind in ("text", "table") and b.text else [b.text]
        speaker = None
        if b.speaker_label:
            prop = b.speaker_proposal
            who = people.get(prop.participant_id) if prop else None
            speaker = Speaker(label=b.speaker_label, proposed_participant=prop.participant_id if prop else None,
                              org=who.org if who else None, side=who.side if who else None, role=who.role if who else None,
                              confidence=prop.confidence if prop else None)
        flags = (["not_parsed"] if b.kind == "unparsed" else []) + (["low_confidence"] if b.confidence is not None and b.confidence < low else [])
        media = b.media
        if media is None and b.kind in ("audio_clip", "video_clip"):  # a clip is a time range in the original (§4)
            media = Media(ref=f"artifact:{item.artifact_id}", mime=item.detected_type)
        for piece in pieces:
            n = max(n + 1, b.block_no)  # a block's own number when nothing before it was split, so IDs stay stable
            part = {"part_id": f"part_{hexid}_{ev}_{n:04d}", "kind": b.kind, "text": piece, "media": media, "locator": b.locator,
                    "speaker": speaker, "visibility": b.visibility, "derived": False, "flags": flags}  # derived: only AI descriptions, which are off
            parts.append(Part.model_validate(part | {"llm_content": render(part, item.file_name)}))
    return FileRecord(artifact_id=item.artifact_id, file_name=item.file_name, detected_type=item.detected_type, status="accepted",
                      extraction=Extraction(method=result.method, adapter=result.adapter, model=result.model, extraction_version=ev,
                                            quality=result.quality, cross_checks=result.cross_checks),
                      coverage=coverage(result, item.adapter, parts), original_key=None, record_key=None,
                      render_version=settings["render_version"], guardrails=None, parts=parts)
