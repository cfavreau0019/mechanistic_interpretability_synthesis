"""R4_archive_paper: archive one accepted paper version under papers/<paper_id>/.

Deterministic. See ARCHITECTURE.md in this directory.
"""
from __future__ import annotations

import json
import re
import shutil
from typing import Callable

from workflows.common.identity import norm_title
from workflows.common.repo import Repo
from workflows.common.state import State, now

REDISTRIBUTABLE = re.compile(r"^(cc[\s_-]?by|cc0|public[\s_-]?domain)", re.I)
_URL = re.compile(r"https?://[^\s,;)\]}>\"']+")
_RESOURCE_HOSTS = {
    "github.com": "code", "gitlab.com": "code", "huggingface.co": "model_or_dataset",
    "zenodo.org": "data", "colab.research.google.com": "notebook", "openreview.net": "supplement",
}
_BIB_TITLE = re.compile(r"title\s*=\s*[{\"](.+?)[}\"]\s*,?\s*\n", re.I | re.S)
_BIB_YEAR = re.compile(r"year\s*=\s*[{\"]?(\d{4})", re.I)


def verify_bibtex(bibtex: str | None, rec: dict) -> tuple[bool, str]:
    """T.R4.3: a BibTeX entry is verified only if its title (and year, when both
    are known) match the authoritative metadata it was obtained alongside."""
    if not bibtex:
        return False, "no BibTeX entry available from an authoritative source"
    m = _BIB_TITLE.search(bibtex + "\n")
    if not m or norm_title(m.group(1).replace("{", "").replace("}", "")) != norm_title(rec.get("title")):
        return False, "BibTeX title does not match the paper's metadata"
    y = _BIB_YEAR.search(bibtex)
    if y and rec.get("year") and abs(int(y.group(1)) - int(rec["year"])) > 1:
        return False, f"BibTeX year {y.group(1)} does not match metadata year {rec['year']}"
    return True, "title and year match authoritative metadata"


def find_resources(rec: dict) -> list[dict]:
    """T.R4.4: links stated by the authors (abstract, arXiv comment) are official."""
    out, seen = [], set()
    for field in ("abstract", "comment"):
        for url in _URL.findall(rec.get(field) or ""):
            url = url.rstrip(".")
            host = re.sub(r"^www\.", "", url.split("/")[2].lower())
            kind = _RESOURCE_HOSTS.get(host)
            if kind and url not in seen:
                seen.add(url)
                out.append({"url": url, "kind": kind, "provenance": "official",
                            "basis": f"stated by the authors in the paper's {field}"})
    return out


def run(repo: Repo, state: State, cand: dict,
        bib_lookup: Callable[[dict], str | None] | None = None) -> dict:
    """cand: {paper_id, record, version, status, assessment, identity_class,
    full_text (Path|None), r5 (dict|None)}. Returns the state.papers entry."""
    pid, rec, version = cand["paper_id"], cand["record"], cand.get("version") or "v0"
    pdir = repo.paper_dir(pid)
    vdir = pdir / "versions" / version
    vdir.mkdir(parents=True, exist_ok=True)                                  # T.R4.1
    missing: list[dict] = []

    # T.R4.2 store paper or reference with limitation
    access = {"source_url": rec.get("pdf_url") or _abs_url(rec), "license": rec.get("license")}
    full_text = cand.get("full_text")
    if full_text and rec.get("license") and REDISTRIBUTABLE.match(rec["license"]):
        shutil.copyfile(full_text, vdir / "paper.pdf")
        access["stored"] = f"versions/{version}/paper.pdf"
    else:
        access["stored"] = None
        access["limitation"] = (
            "Full text not stored: licence unknown or not redistributable. Use the source link."
            if full_text else "Full text could not be obtained; only metadata is archived.")
        missing.append({"item": "paper PDF", "reason": access["limitation"]})

    # T.R4.3 verified BibTeX and bibliographic metadata
    bibtex = rec.get("bibtex") or (bib_lookup(rec) if bib_lookup else None)
    ok, basis = verify_bibtex(bibtex, rec)
    if ok:
        repo.write(pdir / "citation.bib", bibtex.strip() + "\n")
    else:
        missing.append({"item": "verified BibTeX", "reason": basis})

    # T.R4.4 supporting resources
    resources = find_resources(rec)
    if not any(r["kind"] == "code" for r in resources):
        missing.append({"item": "code repository", "reason": "no repository link stated by the authors was found"})

    # T.R4.5 relevance assessment record
    repo.write(vdir / "relevance_assessment.json",
               json.dumps(cand["assessment"], indent=2, ensure_ascii=False))

    # T.R4.6 explicit flags; metadata.json is written last, so its presence marks a complete archive
    meta_path = pdir / "metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {
        "paper_id": pid, "versions": {}}
    meta.update({
        "title": rec.get("title"), "authors": rec.get("authors"), "year": rec.get("year"),
        "abstract": rec.get("abstract"),
        "identifiers": {"arxiv": rec.get("arxiv_id"), "doi": rec.get("doi"), "semantic_scholar": rec.get("s2_id")},
        "venue": rec.get("venue"), "publication_status": rec.get("publication_status"),
        "authoritative_link": _abs_url(rec), "bibtex_verified": ok, "bibtex_basis": basis,
        "resources": resources, "current_version": version,
    })
    meta["versions"][version] = {
        "archived_at": now(), "status": cand["status"], "access": access, "missing": missing,
        "provisional_assessment": cand["assessment"].get("provisional", True),
        "revision_of": cand.get("r5", {}).get("previous_version") if cand.get("r5") else None,
        "substantive_changes": cand.get("r5", {}).get("changes") if cand.get("r5") else None,
    }
    repo.write(meta_path, json.dumps(meta, indent=2, ensure_ascii=False))

    entry = state.papers.setdefault(pid, {"paper_id": pid, "versions": [], "integration_status": None,
                                          "integrated_version": None})
    if version not in [v["version"] for v in entry["versions"]]:
        entry["versions"].append({"version": version, "archived_at": now(),
                                  "substantive": cand.get("r5", {}).get("substantive") if cand.get("r5") else None})
    entry.update({"title": rec.get("title"), "archive": f"papers/{pid}", "current_version": version,
                  "provisional": cand["status"] == "accepted_provisional"})
    state.event("paper_archived", paper=pid, version=version, missing=[m["item"] for m in missing])
    return entry


def _abs_url(rec: dict) -> str | None:
    if rec.get("arxiv_id"):
        return f"https://arxiv.org/abs/{rec['arxiv_id']}{rec.get('arxiv_version') or ''}"
    if rec.get("doi"):
        return f"https://doi.org/{rec['doi']}"
    return rec.get("pdf_url")
