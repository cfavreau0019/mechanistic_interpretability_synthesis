"""Read access to archived papers: metadata, version records and full text (stored, cached, or re-fetched)."""
from __future__ import annotations

from . import fsutil
from .context import Ctx
from .reasoner import document, pdf
from .sources import SourceError, Work


def metadata(ctx: Ctx, paper_id: str) -> dict:
    return fsutil.read_json(ctx.repo.paper_dir(paper_id) / "metadata.json", {})


def current_version(ctx: Ctx, paper_id: str) -> str:
    return ctx.state.papers[paper_id]["current_version"]


def work(ctx: Ctx, paper_id: str, version: str) -> Work | None:
    rec = metadata(ctx, paper_id).get("versions", {}).get(version)
    return Work.from_dict(rec["work"]) if rec else None


def full_text(ctx: Ctx, paper_id: str, version: str, fetch: bool = True) -> bytes | None:
    """PDF bytes for reading. Order: archived copy, local cache, then a fresh fetch (cached locally only)."""
    stored = ctx.repo.paper_dir(paper_id) / version / "paper.pdf"
    if stored.exists():
        return stored.read_bytes()
    cached = ctx.repo.cached_pdf(paper_id, version)
    if cached.exists():
        return cached.read_bytes()
    w = work(ctx, paper_id, version)
    if not (fetch and w):
        return None
    try:
        data = ctx.sources.get_pdf(w, ctx.config["max_pdf_bytes"])
    except SourceError:
        return None
    if data:
        fsutil.write_bytes(cached, data)
    return data


def source_blocks(ctx: Ctx, paper_id: str, version: str | None = None) -> tuple[list[dict], str]:
    """Content blocks presenting a paper to the reasoner, and the basis used: 'full_text' or 'metadata'."""
    version = version or current_version(ctx, paper_id)
    w = work(ctx, paper_id, version)
    header = document(f"bibliographic record {paper_id}@{version}",
                      f"Citation key: {paper_id}\nTitle: {w.title if w else '?'}\n"
                      f"Authors: {', '.join(w.authors) if w else '?'}\nYear: {w.year if w else '?'}")
    data = full_text(ctx, paper_id, version)
    if data:
        return [pdf(data, title=f"{paper_id}: {w.title if w else ''}"), header], "full_text"
    abstract = w.abstract if w else ""
    return [header, document(f"abstract {paper_id}", abstract or "(no abstract available)")], "metadata"
