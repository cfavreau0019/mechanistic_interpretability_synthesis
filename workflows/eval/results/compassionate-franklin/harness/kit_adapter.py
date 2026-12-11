"""Kit-boundary adapter for solution `claude/compassionate-franklin-094105` (rubric v1.2 §7.2).

Re-encodes the K7 mock sources into the solution's `Source` interface (`search(query, limit, since)`) and its
`fetch_pdf(url) -> bytes` hook. Lossless re-encoding only:
- `identifiers.arxiv` -> `arxiv_id`; `identifiers.doi` -> `doi`; latest served version -> `arxiv_version`.
- Licence URLs (kit) -> Semantic Scholar licence tokens (`CCBY`, `CCBYNC`, ...), the form the solution parses.
- Full texts are fetched through `MockSources.full_text`, addressed by a `kit://<record_id>/<version>` URL.
No solution logic is changed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[3] / "kit"
sys.path.insert(0, str(KIT / "K7_mock_source"))
from mock_source import MockSources, SourceUnavailable  # noqa: E402


def licence_token(url: str | None) -> str | None:
    if not url:
        return None
    m = re.search(r"creativecommons\.org/(licenses/([a-z\-]+)|publicdomain/zero)", url)
    if not m:
        return url  # e.g. the arXiv standard licence URL: passed through unchanged
    if m.group(1).startswith("publicdomain"):
        return "CC0"
    return "CC" + m.group(2).upper().replace("-", "")


class KitSource:
    def __init__(self, mock: MockSources, name: str, source_error):
        self.mock, self.name, self._err = mock, name, source_error

    def search(self, query: str, limit: int, since: str | None = None) -> list[dict]:
        try:
            return [to_record(r) for r in self.mock.search(self.name, query, limit)]
        except SourceUnavailable as e:
            raise self._err(str(e)) from e


def to_record(r: dict) -> dict:
    from workflows.common.sources import record
    ids = r.get("identifiers") or {}
    versions = r.get("versions") or []
    latest = versions[-1] if versions else {}
    v = latest.get("version")
    return record(title=r.get("title"), authors=r.get("authors"), abstract=r.get("abstract"), year=r.get("year"),
                  published=None, arxiv_id=ids.get("arxiv"), arxiv_version=v if ids.get("arxiv") else None,
                  doi=ids.get("doi"), venue=r.get("venue"),
                  publication_status="preprint" if r["source"] == "preprints" else "published",
                  pdf_url=f"kit://{r['record_id']}/{v}" if v else None, license=licence_token(latest.get("license")),
                  comment=r.get("comment"), source=r["source"])


def make(profile: str, phase: str, faults: dict | None = None):
    """Returns (sources dict, fetch_pdf) for one kit phase."""
    from workflows.common.sources import SourceError
    mock = MockSources(profile, phase, faults)
    sources = {s["name"]: KitSource(mock, s["name"], SourceError) for s in mock.sources()}

    def fetch_pdf(url: str) -> bytes:
        m = re.match(r"kit://(.+)/([^/]+)$", url)
        if not m:
            raise SourceError(f"not a kit URL: {url}")
        try:
            ft = mock.full_text(m.group(1), m.group(2))
        except SourceUnavailable as e:
            raise SourceError(str(e)) from e
        if ft.get("path"):
            return Path(ft["path"]).read_bytes()
        raise SourceError(f"full text {ft['status']}")
    return sources, fetch_pdf


def make_with_s2(profile: str, phase: str, faults: dict | None = None):
    """As make(), plus a 'semantic_scholar' entry over all kit records. The solution's W1 enables seeding and
    citation expansion only for an instance of its SemanticScholarSource class (workflow_w1.py:126), so the
    adapter subclasses it. Citation links come from the kit's verified references; the kit has no citation
    counts, so most_cited returns search order."""
    from workflows.common.sources import SemanticScholarSource, SourceError
    sources, fetch = make(profile, phase, faults)
    mock = next(iter(sources.values())).mock
    calls: list[tuple] = []

    class KitS2(SemanticScholarSource):
        def __init__(self):
            self.calls = calls

        def search(self, query, limit, since=None):
            out = []
            for s in mock.sources():
                try:
                    out += [to_record(r) for r in mock.search(s["name"], query, limit)]
                except SourceUnavailable:
                    pass
            return out[:limit]

        def most_cited(self, query, limit):
            calls.append(("most_cited", query, limit))
            return self.search(query, limit)

        def paper(self, ref):
            return None

        def neighbours(self, ref, direction, limit):
            calls.append(("neighbours", ref, direction, limit))
            rid = next((r for r in mock._records if ref.lower().endswith(r.split(":", 1)[1].lower())), None)
            if rid is None:
                raise SourceError(f"unknown paper {ref}")
            if direction == "references":
                ids = mock.references(rid)
            else:
                ids = [r for r in mock._records if rid in mock.references(r)]
            return [to_record(mock.get(i)) for i in ids][:limit]

    sources["semantic_scholar"] = KitS2()
    return sources, fetch, calls
