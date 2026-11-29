"""Text helpers shared by the mock answers: reading the tagged inputs back, sentences, and word overlap. Every piece of
text these return is an exact substring of the input, so a quote built from it passes the word-for-word checks."""
import re

STOP = {"this", "that", "with", "from", "have", "your", "about", "also", "they", "them", "what", "when", "does", "will",
        "into", "there", "their", "which", "were", "been", "than", "then", "some", "such", "more", "most", "just", "like",
        "over", "each", "other", "very", "only", "could", "would", "should", "said", "says", "here"}
WORD = re.compile(r"[A-Za-z][A-Za-z0-9'-]*")
ATTRS = r'((?:[^>"]|"[^"]*")*)'  # attributes, where a quoted value may hold ">" (at="Scope > Enforcement")
PART = re.compile(rf'<part {ATTRS}>\n(.*?)\n</part>( \(context only\))?', re.S)
ATTR = re.compile(r'(\w+)="([^"]*)"')


def words(text: str) -> set[str]:
    """The significant words of a text, lower-cased."""
    return {w.lower() for w in WORD.findall(text or "") if len(w) > 3 and w.lower() not in STOP}


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s]


def best_sentence(text: str, wanted: set[str]) -> tuple[str, int]:
    """The sentence of `text` sharing the most significant words with `wanted` (the first on a tie), and how many."""
    scored = [(len(words(s) & wanted), s) for s in sentences(text)] or [(0, "")]
    n, s = max(scored, key=lambda x: x[0])
    return s, n


def is_question(text: str) -> bool:
    return text.rstrip().endswith("?")


def _unescape(body: str) -> str:
    return re.sub(r"&lt;(/?)part", r"<\1part", body, flags=re.I)  # ingestion escapes <part inside a part's text


def parts(rendered: str) -> list[dict]:
    """Parts as the prompt shows them (<part id=..>text</part>, maybe "(context only)"): id, kind, text, context."""
    out = []
    for attrs, body, ctx in PART.findall(rendered or ""):
        a = dict(ATTR.findall(attrs))
        out.append({"part_id": a.get("id"), "kind": a.get("kind"), "text": _unescape(body), "context": bool(ctx)})
    return out


def tagged(tag: str, rendered: str) -> list[dict]:
    """Every <tag a="..">body</tag> of a rendered input, as its attributes plus `body`."""
    return [dict(ATTR.findall(attrs)) | {"body": body}
            for attrs, body in re.findall(rf"<{tag} {ATTRS}>\n?(.*?)\n?</{tag}>", rendered or "", re.S)]
