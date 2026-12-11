"""External literature sources behind one small facade (used by W1, R4, R5).

Standard-library HTTP only. Network or format failures raise `SourceError`, which callers record as discovery
limitations (§5.1) instead of reading them as "nothing new".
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
from dataclasses import asdict, dataclass, field

USER_AGENT = "mi-research-synthesis/0.1 (research literature indexing)"
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"
URL_RE = re.compile(r"https?://(?:www\.)?(github\.com|gitlab\.com|huggingface\.co|zenodo\.org|osf\.io)/[^\s)\]}>,;\"']+")


class SourceError(Exception):
    pass


@dataclass
class Work:
    """Bibliographic record of one version of one work, as reported by a source."""
    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    abstract: str = ""
    arxiv_id: str | None = None       # without version suffix
    arxiv_version: int | None = None
    doi: str | None = None
    s2_id: str | None = None
    venue: str | None = None
    publication_status: str = "unknown"  # preprint | published | unknown
    pdf_url: str | None = None
    landing_url: str | None = None
    license: str | None = None
    comments: str = ""
    updated: str | None = None
    source: str = ""
    found_via: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Work":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    @property
    def version_label(self) -> str:
        if self.arxiv_version:
            return f"v{self.arxiv_version}"
        return "published" if self.publication_status == "published" else "v1"

    def resource_links(self) -> list[str]:
        """Code/data links stated by the authors in abstract or comments (author-provided, hence official)."""
        return sorted({m.group(0).rstrip(".") for m in URL_RE.finditer(f"{self.abstract}\n{self.comments}")})


class Http:
    def __init__(self, min_interval: float = 1.0, timeout: float = 30.0):
        self.min_interval = min_interval
        self.timeout = timeout
        self._last: dict[str, float] = {}

    def get(self, url: str, accept: str = "*/*", interval: float | None = None) -> bytes:
        host = urllib.parse.urlparse(url).netloc
        wait = (interval or self.min_interval) - (time.monotonic() - self._last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        headers = {"User-Agent": USER_AGENT, "Accept": accept}
        if host == "api.semanticscholar.org" and os.environ.get("S2_API_KEY"):
            headers["x-api-key"] = os.environ["S2_API_KEY"]  # optional; keyless access is heavily rate-limited
        req = urllib.request.Request(url, headers=headers)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    self._last[host] = time.monotonic()
                    return resp.read()
            except urllib.error.HTTPError as exc:
                if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise SourceError(f"{host}: HTTP {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt < 2:
                    time.sleep(3)
                    continue
                raise SourceError(f"{host}: {exc}") from exc
        raise SourceError(f"{host}: unreachable")

    def get_json(self, url: str, **kw) -> dict:
        try:
            return json.loads(self.get(url, accept="application/json", **kw))
        except json.JSONDecodeError as exc:
            raise SourceError(f"invalid JSON from {url}") from exc


def _norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip()).lower()


def _arxiv_from_url(url: str | None) -> str | None:
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})", url or "")
    return m.group(1) if m else None


class Sources:
    """Facade over arXiv, Semantic Scholar, OpenAlex and doi.org."""

    names = ("arxiv", "semantic_scholar", "openalex")

    def __init__(self, http: Http | None = None, categories: list[str] | None = None):
        self.http = http or Http()
        self.categories = categories or []

    # ---- search (T1.3) -----------------------------------------------------------------------------
    def search(self, source: str, query: str, since: str | None, limit: int) -> list[Work]:
        fn = {"arxiv": self._arxiv_search, "semantic_scholar": self._s2_search, "openalex": self._oa_search}.get(source)
        if fn is None:
            raise SourceError(f"unknown source {source}")
        works = fn(query, since, limit)
        for w in works:
            w.found_via = f"search:{source}:{query}"
        return works

    def _arxiv_search(self, query: str, since: str | None, limit: int) -> list[Work]:
        terms = " AND ".join(f"all:{t}" for t in query.split())
        if self.categories:
            terms = f"({terms}) AND ({' OR '.join('cat:' + c for c in self.categories)})"
        params = {"search_query": terms, "start": 0, "max_results": limit,
                  "sortBy": "lastUpdatedDate" if since else "relevance", "sortOrder": "descending"}
        works = self._arxiv_query(params)
        return [w for w in works if not since or (w.updated or "") >= since[:10]]

    def _arxiv_query(self, params: dict) -> list[Work]:
        url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
        try:
            root = ET.fromstring(self.http.get(url, interval=3.0))
        except ET.ParseError as exc:
            raise SourceError("arXiv: unparsable response") from exc
        out = []
        for e in root.findall(f"{ATOM}entry"):
            m = re.search(r"abs/([^v]+)v(\d+)$", e.findtext(f"{ATOM}id", ""))
            if not m:
                continue
            doi = e.findtext(f"{ARXIV}doi")
            out.append(Work(
                title=" ".join(e.findtext(f"{ATOM}title", "").split()),
                authors=[a.findtext(f"{ATOM}name", "") for a in e.findall(f"{ATOM}author")],
                year=int(e.findtext(f"{ATOM}published", "0")[:4] or 0) or None,
                abstract=" ".join(e.findtext(f"{ATOM}summary", "").split()),
                arxiv_id=m.group(1), arxiv_version=int(m.group(2)), doi=_norm_doi(doi),
                venue=e.findtext(f"{ARXIV}journal_ref"),
                publication_status="published" if doi or e.findtext(f"{ARXIV}journal_ref") else "preprint",
                pdf_url=f"https://arxiv.org/pdf/{m.group(1)}v{m.group(2)}",
                landing_url=f"https://arxiv.org/abs/{m.group(1)}v{m.group(2)}",
                comments=e.findtext(f"{ARXIV}comment", "") or "",
                updated=e.findtext(f"{ATOM}updated", "")[:10], source="arxiv"))
        return out

    def _s2_fields(self) -> str:
        return "title,year,authors,abstract,externalIds,venue,publicationTypes,openAccessPdf,publicationDate"

    def _s2_work(self, p: dict) -> Work | None:
        if not p or not p.get("title"):
            return None
        ext = p.get("externalIds") or {}
        return Work(title=p["title"], authors=[a.get("name", "") for a in p.get("authors") or []],
                    year=p.get("year"), abstract=p.get("abstract") or "", arxiv_id=ext.get("ArXiv"),
                    doi=_norm_doi(ext.get("DOI")), s2_id=p.get("paperId"), venue=p.get("venue") or None,
                    publication_status="published" if p.get("venue") and ext.get("DOI") else "unknown",
                    pdf_url=(p.get("openAccessPdf") or {}).get("url"), source="semantic_scholar",
                    updated=p.get("publicationDate"))

    def _s2_search(self, query: str, since: str | None, limit: int) -> list[Work]:
        params = {"query": query, "limit": min(limit, 100), "fields": self._s2_fields()}
        if since:
            params["publicationDateOrYear"] = since[:10] + ":"
        data = self.http.get_json("https://api.semanticscholar.org/graph/v1/paper/search?" +
                                  urllib.parse.urlencode(params), interval=1.5)
        return [w for w in (self._s2_work(p) for p in data.get("data") or []) if w]

    def _oa_work(self, r: dict) -> Work | None:
        if not r.get("title"):
            return None
        oa = r.get("best_oa_location") or {}
        inv = r.get("abstract_inverted_index") or {}
        words = sorted(((pos, w) for w, ps in inv.items() for pos in ps))
        arxiv = next((_arxiv_from_url(loc.get("landing_page_url")) for loc in r.get("locations") or []
                      if _arxiv_from_url(loc.get("landing_page_url"))), None)
        src = ((r.get("primary_location") or {}).get("source") or {})
        return Work(title=r["title"], authors=[a["author"]["display_name"] for a in r.get("authorships") or []],
                    year=r.get("publication_year"), abstract=" ".join(w for _, w in words), arxiv_id=arxiv,
                    doi=_norm_doi(r.get("doi")), venue=src.get("display_name"),
                    publication_status="published" if src.get("type") in ("journal", "conference") else "unknown",
                    pdf_url=oa.get("pdf_url"), license=oa.get("license"), source="openalex",
                    updated=r.get("updated_date", "")[:10] or None)

    def _oa_search(self, query: str, since: str | None, limit: int) -> list[Work]:
        params = {"search": query, "per_page": min(limit, 200)}
        if since:
            params["filter"] = f"from_publication_date:{since[:10]}"
        data = self.http.get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
        return [w for w in (self._oa_work(r) for r in data.get("results") or []) if w]

    # ---- lookup and expansion (T1.4, seeds, revisions) -------------------------------------------------
    def lookup_arxiv(self, arxiv_id: str) -> Work | None:
        works = self._arxiv_query({"id_list": arxiv_id, "max_results": 1})
        return works[0] if works else None

    def expand(self, work: Work, limit: int) -> list[Work]:
        """References of and citations to `work`, via Semantic Scholar."""
        pid = work.s2_id or (f"arXiv:{work.arxiv_id}" if work.arxiv_id else f"DOI:{work.doi}" if work.doi else None)
        if not pid:
            return []
        out = []
        for rel, key in (("references", "citedPaper"), ("citations", "citingPaper")):
            data = self.http.get_json(f"https://api.semanticscholar.org/graph/v1/paper/{urllib.parse.quote(pid)}/"
                                      f"{rel}?limit={limit}&fields={self._s2_fields()}", interval=1.5)
            for item in data.get("data") or []:
                w = self._s2_work(item.get(key) or {})
                if w:
                    w.found_via = f"{rel}:{work.title[:60]}"
                    out.append(w)
        return out

    # ---- materials (T1.7, R4) ---------------------------------------------------------------------------
    def get_pdf(self, work: Work, max_bytes: int) -> bytes | None:
        url = work.pdf_url or (f"https://arxiv.org/pdf/{work.arxiv_id}v{work.arxiv_version}"
                               if work.arxiv_id and work.arxiv_version else None)
        if not url:
            return None
        data = self.http.get(url, accept="application/pdf", interval=3.0 if "arxiv.org" in url else None)
        if not data.startswith(b"%PDF") or len(data) > max_bytes:
            return None
        return data

    def _arxiv_license(self, arxiv_id: str) -> str | None:
        """Licence declared on arXiv (OAI-PMH 'arXiv' format), normalised to an SPDX-like short name."""
        url = ("https://export.arxiv.org/oai2?verb=GetRecord&metadataPrefix=arXiv&identifier=oai:arXiv.org:"
               + urllib.parse.quote(arxiv_id))
        m = re.search(r"<license>([^<]+)</license>", self.http.get(url, interval=3.0).decode("utf-8", "replace"))
        if not m:
            return None
        lic = m.group(1)
        if "publicdomain/zero" in lic:
            return "cc0"
        cc = re.search(r"creativecommons\.org/licenses/([a-z-]+)/", lic)
        if cc:
            return "cc-" + cc.group(1)
        return "arxiv-nonexclusive" if "nonexclusive" in lic else lic

    def get_license(self, work: Work) -> str | None:
        if work.license:
            return work.license
        if work.arxiv_id:
            try:
                lic = self._arxiv_license(work.arxiv_id)
            except SourceError:
                lic = None
            if lic:
                return lic
        doi = work.doi or (f"10.48550/arxiv.{work.arxiv_id}" if work.arxiv_id else None)
        if not doi:
            return None
        try:
            r = self.http.get_json("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))
        except SourceError:
            return None
        return (r.get("best_oa_location") or {}).get("license") or (r.get("primary_location") or {}).get("license")

    def get_bibtex(self, work: Work) -> str | None:
        doi = work.doi or (f"10.48550/arXiv.{work.arxiv_id}" if work.arxiv_id else None)
        if not doi:
            return None
        text = self.http.get("https://doi.org/" + urllib.parse.quote(doi), accept="application/x-bibtex").decode(
            "utf-8", "replace").strip()
        return text if text.startswith("@") else None
