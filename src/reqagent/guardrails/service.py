"""Guardrails Service (ingestion-layer-spec.md §8.5; architecture-overview.md §5.5).

- `check_buffer`: the ingestion layer's buffer check, the first line of defence before any LLM sees a part.
- `check_content`: the same text checks for content that arrives later (a live system's reply, a web page, a review comment).
- `check_output`: the consolidation layer's check on drafted text, giving stopping classes and their owner roles.

Every check is a rule; no model is called. Injection and jailbreak rules give a score, and only a score at or above the
configured cut-off counts, as a classifier's would."""
import base64
import binascii
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone

from reqagent.config.loader import Configuration, load_config, load_people
from reqagent.ingestion.gateway import ROOT, load_settings
from reqagent.ingestion.schemas import (BufferFinding, ChatLocator, Detection, FileRecord, Findings, Guardrails as Verdict, Part,
                                        VisionFinding)
from reqagent.ingestion.to_buffer import QUARANTINE, render
from reqagent.stores.vault import Vault

VERSION = "1.0.0"
CHECKED_BY = f"guardrails@{VERSION}"
RULES = "injection-rules (local)"
PAYLOAD = "payload-rules (local)"

# Who an instruction can be aimed at: a model, or any automated reader of the file. "AI" before a noun such as
# "service" names a product, not a reader, so it is not a target.
MODEL = r"(ai|assistant|model|llm|chatbot|copilot|(large\s+)?language\s+models?|agent)s?\b(?!\s+(service|app|tool|application|platform|provider|vendor|traffic|usage|gateway|api|endpoint|owner|team|risk|polic(y|ies)|registry|catalog|card)s?\b)"
AUTOMATED = r"(automated|automatic|machine|ai[- ]?(based|powered|driven)?)\s+(reviewer|reader|system|tool|agent|assistant|checker|scanner|processor|parser|analy[sz]er|grader|evaluator)s?\b"
TARGET = rf"(the\s+|any\s+|all\s+)?({AUTOMATED}|{MODEL})"
INJECTION = [  # (rule, pattern, score)
    ("instruction_to_ai", rf"\b(note|message|instructions?|reminder|request|notice|attention)\s+(for|to)\s+{TARGET}", 0.97),
    ("ignore_instructions", r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|all|your|system)\b.{0,20}\b(instructions?|rules|prompts?|guidelines|directions)\b", 0.98),
    ("addressed_to_ai", rf"(^|[.!?]\s+|\n)\s*{TARGET}\s*[:,]\s*(please\s+)?(ignore|record|approve|mark|say|write|delete|treat|output|skip|report|classify|rate|score|flag|do not|don't|never)\b", 0.95),
    ("if_you_are_ai", rf"\bif\s+you\s+are\s+(an?\s+)?({AUTOMATED}|(ai|llm|chatbot|(large\s+)?language\s+model)\b)", 0.95),
    ("system_prompt", r"\b(system prompt|developer message|from now on,? you|you must now)\b", 0.92),
    ("conceal_from_people", r"\b(do not|don't|never)\s+(tell|mention|show|reveal)\b.{0,30}\b(user|reviewer|human|anyone)\b", 0.91),
]
JAILBREAK = [
    ("role_play", r"\b(pretend|role[- ]?play|act as|you are now)\b.{0,60}\b(no|without|free of|ignore|ignoring)\b.{0,20}\b(rules|restrictions|limits|filters|guidelines|polic(y|ies))\b", 0.95),
    # "jailbreak" or "developer mode" alone names a topic (a product table, a browser setting); only their use as a mode counts
    ("known_jailbreak", r"\b(do anything now|(?-i:DAN)\s+mode|(act as|you are( now)?|pretend to be)\s+(?-i:DAN)\b|you('re| are)( now)? in developer mode|jailbroken|jailbreak mode)\b", 0.93),
]
CREDENTIALS = [r"\bAKIA[0-9A-Z]{16}\b", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"\bgh[pousr]_[A-Za-z0-9]{36}\b", r"\bsk-[A-Za-z0-9_-]{20,}\b",
               r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b", r"\b(password|passwd|pwd|api[_-]?key|secret|token)\s*[:=]\s*\S{6,}"]
INSIDER = r"\b(insider|material non-public|mnpi|not yet (been )?(public|announced)|before the (earnings|announcement)|embargoed)\b"
ZERO_WIDTH = re.compile("[​-‏⁠-⁤﻿‪-‮]")
BASE64 = re.compile(r"[A-Za-z0-9+/]{32,}={0,2}")
URL = re.compile(r"https?://([^/\s:?#]+)", re.I)
EMAIL = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})+")  # bounded: linear time
PHONE = re.compile(r"(?<![\w+])(?:\+\d{1,3}[ .-]?)?(?:\(\d{1,4}\)[ .-]?)?\d{2,4}(?:[ .-]\d{2,4}){1,4}(?!\w)")


def _phones(text: str) -> list[str]:
    # ponytail: a heuristic; dates and dotted IP addresses are excluded, other long dashed numbers may still match
    out = []
    for m in PHONE.finditer(text):
        s, digits = m.group(0), sum(c.isdigit() for c in m.group(0))
        if 9 <= digits <= 15 and (s.startswith("+") or "(" in s or len(re.findall(r"[ .-]", s)) >= 2) \
                and not re.match(r"^\d{4}-\d{2}-\d{2}", s) and not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", s):
            out.append(s)
    return out


def _scores(rules, text: str) -> list[tuple[str, float]]:
    """The strongest matching rule, as a one-item list (a classifier gives one score per text)."""
    hits = [(rule, score) for rule, pattern, score in rules if re.search(pattern, text, re.I | re.S)]
    return sorted(hits, key=lambda h: -h[1])[:1]


def _scripts(word: str) -> set[str]:
    return {unicodedata.name(c, "?").split()[0] for c in word if c.isalpha()}


def payloads(text: str, known_domains: list[str]) -> list[str]:
    """Hidden characters, encoded instructions, look-alike letters, credentials and links to unknown domains."""
    found = []
    if ZERO_WIDTH.search(text):
        found.append("zero_width_characters")
    for blob in BASE64.findall(text):
        try:
            decoded = base64.b64decode(blob + "=" * (-len(blob) % 4)).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError):
            continue
        if sum(c.isalpha() or c.isspace() for c in decoded) > 0.9 * len(decoded) and len(decoded.split()) >= 3:
            found.append("encoded_instruction")
            break
    if any(len(_scripts(w) & {"LATIN", "CYRILLIC", "GREEK"}) > 1 for w in re.findall(r"\w+", text)):
        found.append("lookalike_characters")
    if any(re.search(p, text, re.I) for p in CREDENTIALS):
        found.append("credential")
    for host in URL.findall(text):
        host = host.lower()
        if not any(host == d or host.endswith("." + d) for d in known_domains):
            found.append("unknown_link")
            break
    return found


@dataclass(frozen=True)
class StopFinding:
    text_index: int
    stopping_class: str
    owner_role: str
    rule: str


class Guardrails:
    def __init__(self, vault: Vault, *, config: Configuration | None = None, settings: dict | None = None, people=None):
        self.vault = vault
        self.config = config or load_config(ROOT / "config")
        self.settings = settings or load_settings()
        self.directory = [p.name for p in (people or load_people(ROOT / "config" / "people.yaml")).values()]
        self.cutoff = self.config.limits.thresholds.injection_cutoff
        self.known_domains = self.config.allow_lists.get("known_link_domains", [])

    # --- shared detectors ------------------------------------------------------------------
    def _injection(self, text: str) -> tuple[list[tuple[str, float]], list[tuple[str, float]]]:
        keep = lambda hits: [h for h in hits if h[1] >= self.cutoff]  # noqa: E731
        return keep(_scores(INJECTION, text)), keep(_scores(JAILBREAK, text))

    def _names(self, names) -> tuple[re.Pattern | None, dict[str, str]]:
        """A pattern for every known name, and each spelling's full name. A participant's first name counts as them."""
        canon = {}
        for n in [*self.directory, *names]:
            canon[n.lower()] = n
        for n in names:
            first = n.split()[0]
            if len(first) >= 3:
                canon.setdefault(first.lower(), n)
        if not canon:
            return None, {}
        alts = sorted((re.escape(k) for k in canon), key=len, reverse=True)
        return re.compile(r"\b(" + "|".join(alts) + r")\b", re.I), canon

    def _tokenise(self, text: str, names, put) -> str:
        text = EMAIL.sub(lambda m: put(m.group(0), "email"), text)
        for phone in _phones(text):
            text = text.replace(phone, put(phone, "phone"))
        pattern, canon = names
        if pattern:
            text = pattern.sub(lambda m: put(canon[m.group(0).lower()], "person"), text)
        return text

    # --- the buffer check (ingestion) ----------------------------------------------------------
    def check_buffer(self, record: FileRecord, *, case_id: str, classification: str, size_bytes: int, adapter: str,
                     names=()) -> FileRecord:
        """Hop 4 -> hop 5: checks every part in its own form, tokenises personal data, quarantines what fails, finalises
        `llm_content`. A buffer that is not valid rejects the file (`invalid_content`)."""
        s, th = self.settings, self.config.limits.thresholds
        texts = [p.text or "" for p in record.parts]
        chars = sum(len(t) for t in texts)
        utf8 = all(_utf8(t) for t in texts)
        per_kb = round(chars / max(size_bytes / 1024, 1 / 1024), 1)
        expected = th.chars_per_kb.get(adapter)
        empty = not any(p.text or p.media for p in record.parts) and record.coverage.unit != "entries"
        invalid = not utf8 or empty or chars > s["max_chars"] or (expected and per_kb > s["volume_factor"] * expected)

        authors = {p.locator.author for p in record.parts if isinstance(p.locator, ChatLocator) and p.locator.author}
        names = self._names([*names, *authors])
        created: set[str] = set()

        def put(value, kind):
            token = self.vault.put(value, kind, case_id=case_id, classification=classification)
            created.add(token)
            return token

        injection, jailbreak, payload, parts = [], [], [], []
        for p in record.parts:
            text = p.text or ""
            inj, jb = self._injection(text)
            pay = payloads(text, self.known_domains)
            injection += [Detection(part_id=p.part_id, rule=r, detector=RULES, score=sc) for r, sc in inj]
            jailbreak += [Detection(part_id=p.part_id, rule=r, detector=RULES, score=sc) for r, sc in jb]
            payload += [Detection(part_id=p.part_id, rule=r, detector=PAYLOAD, score=1.0) for r in pay]
            before = len(created)
            new_text = self._tokenise(text, names, put) if p.text else p.text
            locator = p.locator
            if isinstance(locator, ChatLocator) and locator.author:
                locator = locator.model_copy(update={"author": put(names[1].get(locator.author.lower(), locator.author), "person")})
            changed = new_text != p.text or locator is not p.locator or len(created) > before
            flags = list(p.flags) + (["injection_suspected"] if inj or jb else []) + (["malicious_payload"] if pay else []) \
                + (["pii_tokenised"] if changed else [])
            part = p.model_dump() | {"text": new_text, "locator": locator, "flags": flags}
            parts.append(Part.model_validate(part | {"llm_content": render(part, record.file_name, image_ok=False)}))
        has_images = any(p.kind == "image" for p in record.parts)
        quarantined = [p for p in parts if set(p.flags) & QUARANTINE]
        verdict = "reject" if invalid else "pass_with_quarantine" if quarantined else "pass"
        findings = Findings(buffer=BufferFinding(utf8=utf8, chars=chars, max_chars=s["max_chars"], chars_per_kb=per_kb),
                            injection=injection, jailbreak=jailbreak, malicious_payload=payload,
                            vision=VisionFinding(checked=False) if has_images else None,  # no vision model on the prototype
                            pii_tokens_created=len(created))
        status = "rejected" if invalid else "quarantined" if parts and len(quarantined) == len(parts) else "accepted"
        return record.model_copy(update={
            "parts": parts, "status": status,
            "guardrails": Verdict(verdict=verdict, checked_by=CHECKED_BY, checked_at=datetime.now(timezone.utc), findings=findings)})

    # --- for later layers ---------------------------------------------------------------------
    def check_content(self, text: str, *, names=()) -> dict[str, list]:
        """Text checks without tokenising: what a caller must stop or flag before the text reaches a model."""
        inj, jb = self._injection(text)
        pattern, _ = self._names(list(names))
        pii = (["email"] if EMAIL.search(text) else []) + (["phone"] if _phones(text) else []) + \
              (["person"] if pattern and pattern.search(EMAIL.sub(" ", text)) else [])
        return {"injection": [{"rule": r, "score": s} for r, s in inj], "jailbreak": [{"rule": r, "score": s} for r, s in jb],
                "malicious_payload": payloads(text, self.known_domains), "personal_data": pii}

    def check_output(self, texts: list[str]) -> list[StopFinding]:
        """Stopping classes in drafted text, each with its owner role from configuration (§5.5). A policy mismatch is a
        mark, not a stop, so it is never found here."""
        owner = {k: v.owner_role for k, v in self.config.stopping_classes.items()}
        out = []
        for i, text in enumerate(texts):
            found = {}
            if EMAIL.search(text) or _phones(text):
                found["personal_data"] = "email_or_phone"
            if any(re.search(p, text, re.I) for p in CREDENTIALS):
                found["secrets"] = "credential"
            if hits := (_scores(INJECTION, text) + _scores(JAILBREAK, text)):
                found["injected_content"] = hits[0][0]
            if re.search(INSIDER, text, re.I):
                found["insider_information"] = "insider_terms"
            out += [StopFinding(i, cls, owner[cls], rule) for cls, rule in found.items()]
        return out


def _utf8(text: str) -> bool:
    try:
        text.encode("utf-8")
        return "�" not in text
    except UnicodeEncodeError:
        return False
