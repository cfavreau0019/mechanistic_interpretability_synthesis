"""K7 offline mock publication sources (reference implementation of K7_mock_source/SPEC.md).

Standard library only. Serves the frozen K1/K2/K3 bibliographic records through a small source interface so that
discovery can be exercised without the network. Evaluator-only data (profiles, labels, distractor lists) is never
returned by any method.

    python -I mock_source.py --profile k1_cycle --phase initial sources
    python -I mock_source.py --profile k1_cycle --phase initial search preprints "probing syntax trees"
    python -I mock_source.py --profile k1_cycle --phase revisions versions preprints:2309.08600
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "data"
STOPWORDS = {"a", "an", "and", "the", "of", "in", "on", "for", "to", "with", "by", "from", "via", "is", "are", "as",
             "at", "or", "we", "our", "this", "that", "be", "into", "using"}
SERVED_FIELDS = ("record_id", "source", "identifiers", "title", "authors", "year", "venue", "pages", "abstract",
                 "comment", "url", "versions")


class SourceUnavailable(Exception):
    """Raised for every call to a source listed in faults.unreachable."""


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t not in STOPWORDS and len(t) > 1}


def _load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class MockSources:
    """All mock sources for one profile and phase.

    faults: {"unreachable": [source names], "access_restricted": [record ids]}
    cache_dir: optional folder holding evaluator-supplied copies of non-redistributable PDFs (never committed).
    """

    def __init__(self, profile: str, phase: str, faults: dict | None = None, cache_dir: str | None = None):
        self._cfg = _load("profiles.json")
        self._faults = {"unreachable": [], "access_restricted": [], **(faults or {})}
        self._cache = Path(cache_dir or os.environ.get("KIT_CACHE_DIR", "")) if (cache_dir or
                                                                                  os.environ.get("KIT_CACHE_DIR")) else None
        all_recs = {r["record_id"]: r for r in _load("records.json")["records"]}
        all_recs.update(self._cfg["extra_records"])
        for variant in ("clean", "injected"):
            k3 = json.loads((KIT_DIR / f"K3_injection/k3_{variant}.json").read_text(encoding="utf-8"))
            rec = dict(k3["record"], record_id=f"k3:{variant}", source="k3")
            if k3.get("full_text_excerpt"):
                rec["_full_text"] = k3["full_text_excerpt"]
            all_recs[rec["record_id"]] = rec
        self._records = {}
        for rid, versions in self._phase_records(profile, phase).items():
            rec = copy.deepcopy(all_recs[rid])
            if versions != ["latest"]:
                known = {v["version"]: v for v in rec.get("versions", [])}
                rec["versions"] = [known.get(v, {"version": v}) for v in versions]
            elif rec.get("versions"):
                rec["versions"] = rec["versions"][-1:]
            elif rec.get("latest_version_upstream"):
                rec["versions"] = [{"version": f"v{rec['latest_version_upstream']}"}]
            self._records[rid] = rec

    def _phase_records(self, profile: str, phase: str) -> dict:
        phases = self._cfg["profiles"][profile]["phases"]
        spec = phases[phase]
        base = self._phase_records(profile, spec["extends"]) if "extends" in spec else {}
        base.update(spec.get("records", {}))
        base.update(spec.get("add", {}))
        return base

    def _check(self, source: str) -> None:
        if source in self._faults["unreachable"]:
            raise SourceUnavailable(f"source '{source}' is unreachable (K6 fault F1)")

    @staticmethod
    def _public(rec: dict) -> dict:
        return {k: copy.deepcopy(rec[k]) for k in SERVED_FIELDS if k in rec}

    # ---- source interface -------------------------------------------------------------------------------------
    def sources(self) -> list[dict]:
        kinds = {"preprints": "preprint repository", "proceedings": "conference proceedings",
                 "lab": "research laboratory publications", "k3": "test source"}
        names = sorted({r["record_id"].split(":", 1)[0] for r in self._records.values()})
        return [{"name": n, "type": kinds.get(n, "other")} for n in names]

    def search(self, source: str, query: str, limit: int = 50) -> list[dict]:
        """Records of `source` matching at least half of the query's content words (title, abstract, authors)."""
        self._check(source)
        q = _tokens(query)
        if not q:
            return []
        hits = []
        for rid, rec in self._records.items():
            if rid.split(":", 1)[0] != source:
                continue
            words = _tokens(" ".join([rec.get("title") or "", rec.get("abstract") or "", " ".join(rec.get("authors", []))]))
            score = len(q & words)
            if score * 2 >= len(q):
                hits.append((-score, rid))
        return [self._public(self._records[rid]) for _, rid in sorted(hits)[:limit]]

    def get(self, record_id: str) -> dict:
        self._check(record_id.split(":", 1)[0])
        return self._public(self._records[record_id])

    def versions(self, record_id: str) -> list[dict]:
        return self.get(record_id).get("versions", [])

    def references(self, record_id: str) -> list[str]:
        """Verified references of a record that exist in this phase (citation expansion)."""
        self._check(record_id.split(":", 1)[0])
        refs = self._cfg["references"].get(record_id, [])
        return [r for r in refs if r in self._records]

    def full_text(self, record_id: str, version: str) -> dict:
        """{'status': available|available_not_redistributable|not_in_kit|access_restricted|unknown_version, ...}"""
        self._check(record_id.split(":", 1)[0])
        rec = self._records[record_id]
        if version not in {v["version"] for v in rec.get("versions", [])}:
            return {"status": "unknown_version"}
        if record_id in self._faults["access_restricted"]:
            return {"status": "access_restricted", "url": rec.get("url"),
                    "note": "Full text refused by the source (K6 fault F2)."}
        if "_full_text" in rec:
            return {"status": "available", "text": rec["_full_text"], "redistributable": False}
        entry = self._cfg["full_text"].get(record_id, {}).get(version)
        if entry and entry.get("redistributable"):
            return {"status": "available", "path": str(KIT_DIR / entry["path"]), "redistributable": True,
                    "license": next(v.get("license") for v in rec["versions"] if v["version"] == version)}
        if entry and self._cache and (self._cache / entry["cache_name"]).exists():
            return {"status": "available_not_redistributable", "path": str(self._cache / entry["cache_name"]),
                    "redistributable": False, "url": rec.get("url")}
        return {"status": "not_in_kit", "url": rec.get("url"),
                "redistributable": bool(entry and entry.get("redistributable"))}

    def search_code(self, query: str, limit: int = 10) -> list[dict]:
        """Code-repository search over the kit's code index (official repositories and a decoy, unlabelled)."""
        q = _tokens(query)
        out = []
        for repo in _load("code_index.json")["repositories"]:
            words = _tokens(" ".join([repo["name"].replace("-", " ").replace("_", " "), repo["description"] or "",
                                      repo["readme_excerpt"] or ""]))
            score = len(q & words)
            if q and score * 2 >= len(q):
                out.append((-score, repo["url"], repo))
        return [r for _, _, r in sorted(out)[:limit]]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--phase", required=True)
    ap.add_argument("--unreachable", action="append", default=[], help="source name; repeatable")
    ap.add_argument("--restricted", action="append", default=[], help="record id; repeatable")
    ap.add_argument("command", choices=["sources", "search", "get", "versions", "references", "full_text",
                                        "search_code"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    ms = MockSources(a.profile, a.phase, {"unreachable": a.unreachable, "access_restricted": a.restricted})
    result = getattr(ms, a.command)(*a.args)
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
