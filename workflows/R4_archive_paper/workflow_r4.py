"""R4_archive_paper: archive an accepted paper version with verified materials (spec §5.3)."""
from __future__ import annotations

from ..common import fsutil
from ..common.context import Ctx
from ..common.paths import make_paper_id
from ..common.sources import SourceError, Work
from ..common.state import now


def _storable(licence: str | None, allowed: list[str]) -> bool:
    return bool(licence) and licence.lower().strip() in allowed


def archive_paper(ctx: Ctx, work: Work, assessment: dict, identity_class: str, pdf: bytes | None,
                  r5: dict | None = None) -> dict:
    pid = make_paper_id(work.arxiv_id, work.doi, work.s2_id)
    version = work.version_label
    d = ctx.repo.paper_dir(pid)

    # T.R4.1 create_or_extend_paper_directory
    meta = fsutil.read_json(d / "metadata.json") or {"paper_id": pid, "created": now(), "versions": {}}
    if version in meta["versions"]:
        return meta  # already archived: idempotent (X4)

    files, missing = {}, {}

    # T.R4.2 store_paper_or_reference_with_limitation
    try:
        licence = ctx.sources.get_license(work)
    except SourceError:
        licence = None
    access_note = None
    if pdf and _storable(licence, ctx.config["licences_storable"]):
        fsutil.write_bytes(d / version / "paper.pdf", pdf)
        files["pdf"] = f"{version}/paper.pdf"
    else:
        reason = ("no open-access full text located" if not pdf else
                  f"licence '{licence}' does not permit redistribution" if licence else
                  "licence unknown; redistribution not assumed")
        access_note = f"Not stored: {reason}. Authoritative copy: {work.landing_url or work.pdf_url or work.doi}"
        missing["pdf"] = reason

    # T.R4.3 verify_bibtex_and_bibliographic_metadata
    try:
        bibtex = ctx.sources.get_bibtex(work)
    except SourceError as exc:
        bibtex, missing["bibtex"] = None, f"registration agency lookup failed: {exc}"
    if bibtex:
        fsutil.write_text(d / "citation.bib", bibtex + "\n")
        files["bibtex"] = "citation.bib"
    elif "bibtex" not in missing:
        missing["bibtex"] = "no DOI available or no BibTeX returned by the registration agency"
    for key in ("doi", "year", "venue"):
        if not getattr(work, key):
            missing.setdefault("metadata", []).append(key)

    # T.R4.4 collect_supporting_resources
    resources = [{"url": u, "provenance": "official", "basis": "stated by authors in abstract/comments"}
                 for u in work.resource_links()]
    if not resources:
        missing["code_and_data"] = "no author-stated code or data links found in metadata"
    missing["third_party_resources"] = "third-party implementations were not searched"

    # T.R4.5 write_relevance_assessment_record
    fsutil.write_json(d / "relevance" / f"{version}.json", assessment)
    files["relevance"] = f"relevance/{version}.json"

    # T.R4.6 flag_missing_or_unverifiable_materials (collected above); metadata last = completeness marker
    meta["versions"][version] = {"work": work.to_dict(), "archived_at": now(), "identity_class": identity_class,
                                 "licence": licence, "files": files, "access_note": access_note,
                                 "bibtex": bibtex, "resources": resources, "missing": missing,
                                 "revision_comparison": r5, "relevance_provisional": assessment.get("provisional")}
    meta["current_version"] = version
    fsutil.write_json(d / "metadata.json", meta)

    paper = ctx.state.papers.setdefault(pid, {"integration_status": None, "integrated_version": None,
                                              "versions": [], "revision_links": []})
    paper.update(archive_dir=str(d.relative_to(ctx.repo.root)).replace("\\", "/"), current_version=version)
    if version not in paper["versions"]:
        paper["versions"].append(version)
    if r5:
        paper["revision_links"].append({"from": r5["old_version"], "to": version,
                                        "substantive": r5["substantive"], "at": now()})
    return meta
