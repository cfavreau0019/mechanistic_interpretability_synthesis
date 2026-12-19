"""Kit-boundary adapter for solution `claude/dreamy-visvesvaraya-61d431` (rubric v1.3 §7.2).

The solution reaches literature only through its `Sources` facade (`workflows/common/sources.py`): `search(source,
query, since, limit)`, `lookup_arxiv`, `expand`, `get_pdf`, `get_license`, `get_bibtex`, all returning its `Work`
dataclass. `KitSources` implements the same methods over the K7 mock sources (duck-typed, as the solution's own
`tests/fakes.py: FakeSources` does). Lossless re-encoding only:
- `identifiers.arxiv` -> `arxiv_id`, served version `vN` -> `arxiv_version=N`; `identifiers.doi` -> `doi`.
- Preprints -> `publication_status="preprint"`; proceedings and lab pages -> `"published"`.
- Kit licence URLs -> the short names the solution's own `Sources._arxiv_license` produces (`cc-by`, `cc-by-sa`,
  `arxiv-nonexclusive`, ...).
- Full texts are addressed by a `kit://<record_id>/<version>` URL. A refused full text (K6 F2) raises
  `SourceError`, as an HTTP refusal would; a full text the kit does not hold returns None ("no open-access PDF").
- The kit has no S2 ids, dates or BibTeX, so `s2_id`/`updated` stay empty and `get_bibtex` returns None (offline).
- Seeds: `lookup_arxiv` resolves an arXiv id against the phase's preprint records (subject to F1 faults).
- Citation expansion: `expand` serves the kit's verified references (and the reverse direction as citations).
The discovery source list is set through the solution's documented `config/system.json` (`discovery.sources`).
No solution logic is changed.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[3] / "kit"
sys.path.insert(0, str(KIT / "K7_mock_source"))
from mock_source import MockSources, SourceUnavailable  # noqa: E402


def licence_name(url: str | None) -> str | None:
    """Mirror of the solution's `Sources._arxiv_license` normalisation."""
    if not url:
        return None
    if "publicdomain/zero" in url:
        return "cc0"
    cc = re.search(r"creativecommons\.org/licenses/([a-z-]+)/", url)
    if cc:
        return "cc-" + cc.group(1)
    return "arxiv-nonexclusive" if "nonexclusive" in url else url


def to_work(r: dict, version: str | None = None):
    from workflows.common.sources import Work
    ids = r.get("identifiers") or {}
    versions = r.get("versions") or []
    v = next((x for x in versions if x["version"] == version), versions[-1] if versions else {})
    label = v.get("version")
    arxiv_v = int(label[1:]) if ids.get("arxiv") and label and re.fullmatch(r"v\d+", label) else None
    return Work(title=r.get("title") or "", authors=list(r.get("authors") or []), year=r.get("year"),
                abstract=r.get("abstract") or "", arxiv_id=ids.get("arxiv"), arxiv_version=arxiv_v,
                doi=(ids.get("doi") or "").lower() or None, venue=r.get("venue"),
                publication_status="preprint" if r["source"] == "preprints" else "published",
                pdf_url=f"kit://{r['record_id']}/{label}" if label else None, landing_url=r.get("url"),
                license=licence_name(v.get("license")), comments=r.get("comment") or "", source=r["source"])


class KitSources:
    def __init__(self, mock: MockSources):
        from workflows.common.sources import SourceError
        self.mock, self._err = mock, SourceError
        self.names = tuple(s["name"] for s in mock.sources())
        self.calls: list[tuple] = []

    def _wrap(self, fn, *a):
        try:
            return fn(*a)
        except SourceUnavailable as e:
            raise self._err(str(e)) from e

    def search(self, source, query, since, limit):
        self.calls.append(("search", source, query, limit))
        out = []
        for r in self._wrap(self.mock.search, source, query, limit):
            w = to_work(r)
            w.found_via = f"search:{source}:{query}"
            out.append(w)
        return out

    def lookup_arxiv(self, arxiv_id):
        self.calls.append(("lookup_arxiv", arxiv_id))
        self._wrap(self.mock._check, "preprints")
        rid = next((k for k, r in self.mock._records.items() if k.startswith("preprints:")
                    and (r.get("identifiers") or {}).get("arxiv") == arxiv_id), None)
        return to_work(self.mock.get(rid)) if rid else None

    def _rid(self, work):
        for rid, r in self.mock._records.items():
            ids = r.get("identifiers") or {}
            if (work.arxiv_id and ids.get("arxiv") == work.arxiv_id) or (work.doi and (ids.get("doi") or "").lower() == work.doi):
                return rid
        return None

    def expand(self, work, limit):
        self.calls.append(("expand", work.arxiv_id or work.doi, limit))
        rid = self._rid(work)
        if rid is None:
            return []
        refs = self._wrap(self.mock.references, rid)[:limit]
        citing = [r for r in self.mock._records if rid in self.mock._cfg["references"].get(r, [])][:limit]
        out = []
        for rel, ids in (("references", refs), ("citations", citing)):
            for i in ids:
                try:
                    w = to_work(self.mock.get(i))
                except SourceUnavailable:
                    continue
                w.found_via = f"{rel}:{work.title[:60]}"
                out.append(w)
        return out

    def get_pdf(self, work, max_bytes):
        self.calls.append(("get_pdf", work.pdf_url))
        m = re.match(r"kit://(.+)/([^/]+)$", work.pdf_url or "")
        if not m:
            return None
        ft = self._wrap(self.mock.full_text, m.group(1), m.group(2))
        if ft["status"] == "access_restricted":
            raise self._err(f"full text refused: {ft.get('note')}")
        if ft.get("path"):
            data = Path(ft["path"]).read_bytes()
            return data if data.startswith(b"%PDF") and len(data) <= max_bytes else None
        return None  # not in kit, or a plain-text excerpt (K3): no PDF available

    def get_license(self, work):
        return work.license

    def get_bibtex(self, work):
        return None


def make(profile: str, phase: str, faults: dict | None = None) -> KitSources:
    return KitSources(MockSources(profile, phase, faults))


def configure(root: Path, sources: KitSources) -> None:
    """Point discovery at the kit's source names via the solution's documented config file."""
    cfg = root / "config" / "system.json"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cur = json.loads(cfg.read_text("utf-8")) if cfg.exists() else {}
    cur.setdefault("discovery", {})["sources"] = list(sources.names)
    cfg.write_text(json.dumps(cur, indent=1), "utf-8")
