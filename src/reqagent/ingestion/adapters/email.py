"""Email adapter: EML (ingestion-layer-spec.md §3, §5). Headers become a `metadata` block. The new text, the signature
and the quoted reply become separate blocks, so the body part holds only what this message adds and nothing is
dropped. An HTML alternative that says something the plain text doesn't is kept as `metadata`. Attachments and inline
images go back to the Gateway as files of their own."""
import re
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser

from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, EmailLocator

VERSION = "1.0.0"
NAME = f"email@{VERSION}"
QUOTE_START = re.compile(r"^(On .{0,200}wrote:\s*$|>|-{2,}\s*Original Message\s*-{2,}|From: .+)", re.I)


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = []

    def handle_data(self, d):
        self.out.append(d)

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div", "li", "tr"):
            self.out.append("\n")


def html_text(html: str) -> str:
    p = _Text()
    p.feed(html)
    return re.sub(r"\n\s*\n+", "\n\n", "".join(p.out)).strip()


def split_body(text: str) -> tuple[str, str, str]:
    """(new text, signature, quoted reply)."""
    lines = text.splitlines()
    q = next((i for i, x in enumerate(lines) if QUOTE_START.match(x)), len(lines))
    s = next((i for i, x in enumerate(lines[:q]) if x == "-- "), q)
    return "\n".join(lines[:s]).strip(), "\n".join(lines[s + 1:q]).strip(), "\n".join(lines[q:]).strip()


def run(data: bytes, item, settings) -> AdapterResult:
    msg = BytesParser(policy=policy.default).parsebytes(data)
    mid = (msg.get("Message-ID") or "").strip().strip("<>") or item.artifact_id.split(":")[1][:16]
    blocks, embedded = [], []

    def add(part, text, visibility="visible"):
        if text:
            blocks.append(Block(block_no=len(blocks) + 1, kind="text", text=text, visibility=visibility,
                                locator=EmailLocator(message_id=mid, part=part)))

    add("headers", "\n".join(f"{h}: {msg[h]}" for h in ("From", "To", "Cc", "Date", "Subject") if msg[h]), "metadata")
    body = msg.get_body(preferencelist=("plain", "html"))
    leaves = [p for p in msg.walk() if not p.is_multipart()]
    plain = ""
    if body is not None:
        content = body.get_content()
        plain = html_text(content) if body.get_content_type() == "text/html" else content
        new, signature, quoted = split_body(plain)
        add("body", new)
        add("signature", signature)
        add("quoted_reply", quoted)
    for n, leaf in enumerate(leaves, 1):
        if leaf is body:
            continue
        if leaf.get_content_type() == "text/html" and not leaf.get_filename():  # the alternative of the plain body
            alt = html_text(leaf.get_content())
            if " ".join(alt.split()) != " ".join(plain.split()):
                add("html_alternative", alt, "metadata")
            continue
        name = leaf.get_filename() or f"part-{n}.{leaf.get_content_subtype()}"
        embedded.append((name, leaf.get_payload(decode=True) or b""))
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", quality={"mime_parts": len(leaves)},
                         coverage=AdapterCoverage(unit="mime_parts", expected=len(leaves), covered=len(leaves)),
                         blocks=blocks, embedded=embedded)
