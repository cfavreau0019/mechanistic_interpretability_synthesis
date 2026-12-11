"""Paper identity (used by T1.6 and R4). One work = one `paper_id` across identifiers."""
from __future__ import annotations

import hashlib
import re

from .text import normalize


def norm_title(title: str | None) -> str:
    return normalize(title or "")


def norm_doi(doi: str | None) -> str | None:
    return doi.strip().lower().removeprefix("https://doi.org/") if doi else None


def paper_id_for(rec: dict) -> str:
    """Stable, filesystem-safe id: arXiv id, else DOI, else title hash."""
    if rec.get("arxiv_id"):
        return "arxiv-" + rec["arxiv_id"].replace("/", "_")
    if rec.get("doi"):
        return "doi-" + re.sub(r"[^a-z0-9.\-]+", "_", norm_doi(rec["doi"]))
    return "title-" + hashlib.sha1(norm_title(rec.get("title")).encode()).hexdigest()[:12]


def identifiers(rec: dict) -> dict:
    return {"arxiv_id": rec.get("arxiv_id"), "doi": norm_doi(rec.get("doi")),
            "s2_id": rec.get("s2_id"), "title": norm_title(rec.get("title"))}


def same_work(a: dict, b: dict) -> bool:
    """a, b: identifier dicts. Any shared strong identifier, or an identical normalised title."""
    for k in ("arxiv_id", "doi", "s2_id"):
        if a.get(k) and b.get(k) and a[k] == b[k]:
            return True
    return bool(a.get("title")) and len(a["title"]) > 20 and a["title"] == b.get("title")


def version_rank(v: str | None) -> int:
    m = re.match(r"v(\d+)$", v or "")
    return int(m.group(1)) if m else 0
