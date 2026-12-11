"""Deterministic text utilities for summaries: citations, sections, claims.

Citation convention (project decision D4): `[@paper_id]` or `[@paper_id, locator]`,
several separated by `;`, e.g. `[@arxiv-2211.00593, §4; @arxiv-2301.05217]`.
The key is the corpus `paper_id` (= directory name under `papers/`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_BRACKET = re.compile(r"\[(@[^\[\]]+)\]")
_KEY = re.compile(r"^@([A-Za-z0-9][\w.:\-]*)\s*(?:,\s*(.+))?$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[(])")
_EMPIRICAL_HINT = re.compile(
    r"\d|\b(show(s|ed|n)?|demonstrat\w*|find(s|ing)?|found|reveal\w*|identif\w*|"
    r"outperform\w*|achiev\w*|caus\w*|implement\w*|increas\w*|decreas\w*|reduc\w*)\b",
    re.I,
)


@dataclass
class Citation:
    paper_id: str
    locator: str | None


@dataclass
class Claim:
    """A sentence of the summary, with the citations it carries."""
    text: str
    section: str
    citations: list[Citation] = field(default_factory=list)

    @property
    def cited_ids(self) -> list[str]:
        return [c.paper_id for c in self.citations]


def parse_citations(text: str) -> list[Citation]:
    out: list[Citation] = []
    for m in _BRACKET.finditer(text):
        for part in m.group(1).split(";"):
            km = _KEY.match(part.strip())
            if km:
                out.append(Citation(km.group(1), (km.group(2) or "").strip() or None))
    return out


def strip_citations(text: str) -> str:
    return _BRACKET.sub("", text)


@dataclass
class Section:
    title: str          # heading text ("" for the preamble before the first heading)
    level: int          # number of '#', 0 for preamble
    path: str           # "Parent > Child"
    body: str           # text between this heading and the next heading of any level


def split_sections(markdown: str) -> list[Section]:
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    cur = Section("", 0, "", "")
    body: list[str] = []
    for line in markdown.splitlines():
        m = _HEADING.match(line)
        if m:
            cur.body = "\n".join(body).strip("\n")
            sections.append(cur)
            level, title = len(m.group(1)), m.group(2)
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            cur = Section(title, level, " > ".join(t for _, t in stack), "")
            body = []
        else:
            body.append(line)
    cur.body = "\n".join(body).strip("\n")
    sections.append(cur)
    return [s for s in sections if s.level or s.body]


def join_sections(sections: list[Section]) -> str:
    parts = []
    for s in sections:
        head = f"{'#' * s.level} {s.title}\n\n" if s.level else ""
        parts.append(head + s.body.strip("\n"))
    return "\n\n".join(parts).rstrip("\n") + "\n"


def sentences(paragraph: str) -> list[str]:
    paragraph = " ".join(paragraph.split())
    return [s for s in _SENTENCE_END.split(paragraph) if s.strip()] if paragraph else []


def claims(markdown: str) -> list[Claim]:
    """Every prose sentence of the summary (headings, tables and code excluded)."""
    out: list[Claim] = []
    for sec in split_sections(markdown):
        for para in re.split(r"\n\s*\n", sec.body):
            if para.lstrip().startswith(("|", "```", ">")):
                continue
            for s in sentences(para.replace("\n", " ").lstrip("-* ")):
                out.append(Claim(s, sec.path, parse_citations(s)))
    return out


def looks_empirical(sentence: str) -> bool:
    """Cheap pre-filter for 'substantive empirical claim' candidates (R2.3)."""
    return bool(_EMPIRICAL_HINT.search(strip_citations(sentence)))


def normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", " ".join(strip_citations(s).lower().split()))
