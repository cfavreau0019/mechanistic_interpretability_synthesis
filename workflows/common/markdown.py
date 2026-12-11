"""Summary document model: `##` sections as the unit of placement, and the citation syntax `[@key, locator]`."""
from __future__ import annotations

import re
from dataclasses import dataclass

CITE_BLOCK_RE = re.compile(r"\[(@[^\[\]]+)\]")
CITE_ITEM_RE = re.compile(r"@([A-Za-z0-9_.:-]+)(?:\s*,\s*([^;\]]+))?")
HEADING_RE = re.compile(r"^## +(.+?)\s*$", re.MULTILINE)


@dataclass
class Section:
    heading: str  # text after '## '
    body: str     # everything up to the next '## ' heading (sub-headings included)

    @property
    def id(self) -> str:
        return slug(self.heading)

    def render(self) -> str:
        return f"## {self.heading}\n{self.body.rstrip()}\n"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_sections(md: str) -> tuple[str, list[Section]]:
    matches = list(HEADING_RE.finditer(md))
    if not matches:
        return md, []
    preamble = md[: matches[0].start()]
    sections = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(md)
        sections.append(Section(m.group(1), md[m.end():end].lstrip("\n")))
    return preamble, sections


def join_sections(preamble: str, sections: list[Section]) -> str:
    parts = [preamble.rstrip() + "\n\n"] if preamble.strip() else []
    parts += [s.render() + "\n" for s in sections]
    return "".join(parts).rstrip() + "\n"


def citations(text: str) -> list[tuple[str, str | None]]:
    """All (key, locator) pairs in reading order."""
    out = []
    for block in CITE_BLOCK_RE.finditer(text):
        for item in CITE_ITEM_RE.finditer(block.group(1)):
            out.append((item.group(1), (item.group(2) or "").strip() or None))
    return out


def citation_keys(text: str) -> set[str]:
    return {k for k, _ in citations(text)}


_SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[(])")


def sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(line.strip() for line in para.splitlines() if not line.lstrip().startswith("#"))
        out += [s.strip() for s in _SENT_RE.split(para) if s.strip()]
    return out


def cited_sentences(md: str) -> list[dict]:
    """Every sentence carrying a citation, located by section (input to R2.2)."""
    _, sections = split_sections(md)
    out = []
    for sec in sections:
        for sent in sentences(sec.body):
            keys = [k for k, _ in citations(sent)]
            if keys:
                out.append({"section": sec.heading, "sentence": sent, "keys": keys})
    return out


def outline(md: str) -> list[dict]:
    """Section headings with their citation keys: a compact map of a summary for navigation."""
    _, sections = split_sections(md)
    return [{"id": s.id, "heading": s.heading, "citations": sorted(citation_keys(s.body))} for s in sections]
