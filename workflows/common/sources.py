"""External literature sources (used by W1 and R4). Standard library only.

Every source returns *candidate records*: plain dicts with the keys in
`RECORD_KEYS` (missing values are None). Source content is data (X2).
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Protocol

USER_AGENT = "mi-synthesis/0.1 (research literature client)"
RECORD_KEYS = ("title", "authors", "abstract", "year", "published", "arxiv_id", "arxiv_version", "doi",
               "s2_id", "venue", "publication_status", "pdf_url", "license", "comment", "bibtex",
               "citation_count", "source")


class SourceError(RuntimeError):
    pass


def record(**kw) -> dict:
    return {k: kw.get(k) for k in RECORD_KEYS}


class Source(Protocol):
    name: str

    def search(self, query: str, limit: int, since: str | None = None) -> list[dict]: ...


def _get(url: str, timeout: float = 30.0, retries: int = 2, pause: float = 3.0,
         headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < retries:
                retry_after = e.headers.get("Retry-After") if e.headers else None
                time.sleep(float(retry_after) if retry_after and retry_after.isdigit() else pause * 2 ** attempt)
                continue
            raise SourceError(f"HTTP {e.code} for {url}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries:
                time.sleep(pause)
                continue
            raise SourceError(f"{e} for {url}") from e
    raise SourceError(url)


def download(url: str) -> bytes:
    return _get(url, timeout=120)


# ---- arXiv ---------------------------------------------------------------
_ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
_ARXIV_ID = re.compile(r"arxiv\.org/abs/([^v\s]+?)(v\d+)?$")


class ArxivSource:
    """arXiv API (export.arxiv.org). arXiv asks clients to wait ~3 s between calls."""

    name = "arxiv"
    API = "http://export.arxiv.org/api/query"

    def __init__(self, delay: float = 3.0):
        self.delay = delay
        self._last = 0.0

    def _query(self, params: dict) -> list[dict]:
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()
        return parse_arxiv_atom(_get(f"{self.API}?{urllib.parse.urlencode(params)}"))

    @staticmethod
    def to_query(query: str) -> str:
        """Plain topic phrases become arXiv syntax: short phrases match exactly, longer ones by all words."""
        if ":" in query:
            return query
        words = query.split()
        return f'all:"{query}"' if len(words) <= 3 else " AND ".join(f"all:{w}" for w in words)

    def search(self, query: str, limit: int, since: str | None = None) -> list[dict]:
        q = self.to_query(query)
        if since:  # arXiv date filter: submittedDate:[YYYYMMDD0000 TO 99991231]
            q = f"({q}) AND submittedDate:[{since.replace('-', '')[:8]}0000 TO 99991231235959]"
        return self._query({"search_query": q, "start": 0, "max_results": limit,
                            "sortBy": "submittedDate", "sortOrder": "descending"})

    def fetch(self, arxiv_id: str) -> dict | None:
        res = self._query({"id_list": arxiv_id, "max_results": 1})
        return res[0] if res else None


def parse_arxiv_atom(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall("a:entry", _ATOM):
        abs_url = (e.findtext("a:id", "", _ATOM) or "").strip()
        m = _ARXIV_ID.search(abs_url)
        if not m:
            continue
        pdf = next((l.get("href") for l in e.findall("a:link", _ATOM) if l.get("title") == "pdf"), None)
        published = (e.findtext("a:published", "", _ATOM) or "")[:10]
        journal = e.findtext("arxiv:journal_ref", None, _ATOM)
        out.append(record(
            title=" ".join((e.findtext("a:title", "", _ATOM) or "").split()),
            authors=[(a.findtext("a:name", "", _ATOM) or "").strip() for a in e.findall("a:author", _ATOM)],
            abstract=" ".join((e.findtext("a:summary", "", _ATOM) or "").split()),
            year=int(published[:4]) if published else None,
            published=published,
            arxiv_id=m.group(1),
            arxiv_version=m.group(2) or None,
            doi=e.findtext("arxiv:doi", None, _ATOM),
            venue=journal,
            publication_status="published" if journal else "preprint",
            pdf_url=pdf,
            comment=e.findtext("arxiv:comment", None, _ATOM),
            source="arxiv",
        ))
    return out


# ---- Semantic Scholar (proceedings, journals, citation graph) -----------
class SemanticScholarSource:
    """Semantic Scholar Graph API: covers conference proceedings and journals, and
    supplies citation links (T1.4), venue/publication data and BibTeX (T.R4.3)."""

    name = "semantic_scholar"
    API = "https://api.semanticscholar.org/graph/v1"
    FIELDS = ("title,authors,abstract,year,publicationDate,externalIds,venue,publicationTypes,"
              "journal,openAccessPdf,citationStyles,citationCount")

    def __init__(self, delay: float = 1.5, api_key: str | None = None):
        # Unauthenticated access shares a small global rate limit and often returns HTTP 429;
        # set S2_API_KEY for reliable use. Failures are recorded by W1 as discovery limitations.
        self.api_key = api_key or os.environ.get("S2_API_KEY")
        self.delay = delay if self.api_key else max(delay, 3.0)
        self._last = 0.0

    def _call(self, path: str, params: dict) -> dict:
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()
        headers = {"x-api-key": self.api_key} if self.api_key else None
        return json.loads(_get(f"{self.API}/{path}?{urllib.parse.urlencode(params)}", retries=3,
                               pause=5.0, headers=headers))

    def search(self, query: str, limit: int, since: str | None = None) -> list[dict]:
        params = {"query": query, "limit": min(limit, 100), "fields": self.FIELDS}
        if since:
            params["publicationDateOrYear"] = f"{since[:10]}:"
        return [to_record(p) for p in self._call("paper/search", params).get("data", []) if p]

    def most_cited(self, query: str, limit: int) -> list[dict]:
        """Foundational/influential literature for the initial corpus (T1.1)."""
        pool = self.search(query, 100)
        return sorted(pool, key=lambda r: -(r["citation_count"] or 0))[:limit]

    def paper(self, paper_ref: str) -> dict | None:
        """paper_ref: 'arXiv:2211.00593', 'DOI:10...', or an S2 id."""
        try:
            return to_record(self._call(f"paper/{urllib.parse.quote(paper_ref, safe=':')}",
                                        {"fields": self.FIELDS}))
        except SourceError:
            return None

    def neighbours(self, paper_ref: str, direction: str, limit: int) -> list[dict]:
        """direction: 'references' or 'citations'."""
        key = "citedPaper" if direction == "references" else "citingPaper"
        data = self._call(f"paper/{urllib.parse.quote(paper_ref, safe=':')}/{direction}",
                          {"fields": self.FIELDS, "limit": limit}).get("data", [])
        return [to_record(d[key]) for d in data if d.get(key) and d[key].get("title")]


def to_record(p: dict) -> dict:
    ext = p.get("externalIds") or {}
    oa = p.get("openAccessPdf") or {}
    types = p.get("publicationTypes") or []
    venue = p.get("venue") or (p.get("journal") or {}).get("name")
    return record(
        title=p.get("title"),
        authors=[a.get("name") for a in p.get("authors") or []],
        abstract=p.get("abstract"),
        year=p.get("year"),
        published=p.get("publicationDate"),
        arxiv_id=ext.get("ArXiv"),
        doi=ext.get("DOI"),
        s2_id=p.get("paperId"),
        venue=venue or None,
        publication_status="published" if venue and "arxiv" not in venue.lower() else (
            "preprint" if ext.get("ArXiv") else ("published" if types else None)),
        pdf_url=oa.get("url") or None,
        license=oa.get("license") or None,
        bibtex=(p.get("citationStyles") or {}).get("bibtex"),
        citation_count=p.get("citationCount"),
        source="semantic_scholar",
    )
