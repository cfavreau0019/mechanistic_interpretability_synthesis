"""W1_discover_assess_ingest: discovery, relevance assessment and ingestion (spec §5)."""
from __future__ import annotations

import re

from ..common import fsutil
from ..common.context import Ctx
from ..common.paths import make_paper_id
from ..common.reasoner import S, I, arr, document, enum, obj, pdf as pdf_block, text
from ..common.sources import SourceError, Work
from ..common.state import now
from ..R4_archive_paper.workflow_r4 import archive_paper, record_identifiers
from ..R5_compare_paper_versions.workflow_r5 import compare_paper_versions

RUBRIC_VERSION = "placeholder-0"  # thresholds in config["relevance"]; real rubric deferred (§5.2, Q13)
# Fields of an assessment that change on every re-assessment without changing its content (bookkeeping).
ASSESSMENT_BOOKKEEPING = ("assessed_at",)
# Candidates assessed again on the next run (T1.2; forum I2). None = processing interrupted before a status was set.
REQUEUE_STATUSES = ("deferred", "accepted_provisional", "failed", None)
CONTRIBUTION_TYPES = ("empirical_mechanism", "methodology", "theory", "resource_dataset_benchmark",
                      "evaluation_of_methods_or_explanations", "negative_result_or_critique", "review_or_synthesis")

ASSESS_SCHEMA = obj(
    mi_relevancy_score=I, determination=enum("relevant", "borderline", "not_relevant"),
    basis=S, contribution_types=arr(enum(*CONTRIBUTION_TYPES)), mechanistic_specificity=S,
    adjacent_field_distinction=S, uncertainty=S)

ASSESS_SYSTEM = (
    "Assess whether a paper belongs in a curated corpus of mechanistic interpretability (MI) research: the "
    "scientific investigation of how neural networks internally implement computations, representations, "
    "algorithms and behaviours. Relevant contributions include empirical findings about mechanisms, circuits or "
    "representations; interpretability methods; theory of learned computation; datasets, tasks or benchmarks with "
    "a substantive link to mechanistic investigation; evaluations of methods or of mechanistic explanations; "
    "negative results and critiques; and conceptual reviews. Judge the contribution against its own purpose: a "
    "theory, method or resource paper need not identify a circuit. Do not count generic explainable-AI attribution, "
    "black-box behavioural analysis, performance benchmarking or model engineering as MI merely because of shared "
    "vocabulary, and do not reject work merely because it avoids the term 'mechanistic interpretability'. "
    "Relevance is NOT scientific quality: do not lower the score for weak evidence. Score 0-10 (10 = central MI "
    "contribution). State the basis, contribution types, how directly the work concerns internal computation, "
    "how it differs from adjacent fields if borderline, and your uncertainty, including limits of the material."
)


# ---- T1.6 identity -----------------------------------------------------------------------------------------
def norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def _find_existing(state, work: Work) -> str | None:
    nt = norm_title(work.title)
    for pid, c in state.candidates.items():
        ident = c["identity"]
        if work.arxiv_id and ident.get("arxiv_id") == work.arxiv_id:
            return pid
        if work.doi and work.doi in ident.get("dois", []):
            return pid
        if nt and nt == ident.get("norm_title") and (not work.year or not ident.get("year")
                                                     or abs(work.year - ident["year"]) <= 1):
            return pid
    return None


def resolve_candidate_identity(state, work: Work, requeued: set[str], seen_this_run: set[str]) -> tuple[str, str]:
    """→ (class, paper_id) with class ∈ new | known_unchanged | revised_version | duplicate | requeued."""
    pid = _find_existing(state, work)
    if pid is None:
        pid = make_paper_id(work.arxiv_id, work.doi, work.s2_id)
        return ("duplicate" if pid in seen_this_run else "new"), pid
    if pid in seen_this_run:
        return "duplicate", pid
    c = state.candidates[pid]
    if work.arxiv_version and work.arxiv_version > c.get("max_arxiv_version", 0) and c.get("max_arxiv_version"):
        return "revised_version", pid
    if (work.publication_status == "published" and work.doi and work.doi not in c["identity"].get("dois", [])
            and c["identity"].get("publication_status") != "published"):
        return "revised_version", pid
    # a published record (no arXiv version) whose version was never ingested, e.g. proceedings first seen as a
    # same-run duplicate of the preprint: its DOI is already merged, but the published version is still new
    if (work.publication_status == "published" and not work.arxiv_version and c.get("status")
            and work.version_label not in c.get("versions_seen", [])):
        return "revised_version", pid
    if pid in requeued:
        return "requeued", pid
    return "known_unchanged", pid


# ---- T1.1 plan -------------------------------------------------------------------------------------------------
def build_discovery_plan(ctx: Ctx, initial: bool) -> dict:
    cfg = ctx.config["discovery"]
    since = None
    last = ctx.state.last_successful_discovery()
    if last and not initial:
        from datetime import datetime, timedelta
        since = (datetime.fromisoformat(last) - timedelta(days=cfg["overlap_days"])).date().isoformat()
    return {"initial": initial, "since": since, "sources": list(cfg["sources"]), "queries": list(cfg["queries"]),
            "seed_works": list(cfg["seed_works"]) if initial else [], "limit": cfg["results_per_query"]}


# ---- T1.8 / T1.9 ----------------------------------------------------------------------------------------------
def assess_mi_relevance(ctx: Ctx, work: Work, pdf: bytes | None) -> dict:
    record = document("candidate record", f"Title: {work.title}\nAuthors: {', '.join(work.authors)}\n"
                                          f"Year: {work.year}\nVenue: {work.venue}\nAbstract: {work.abstract}")
    rel = ctx.config["relevance"]
    screen = ctx.reasoner.json("T1.8.screen", ASSESS_SYSTEM,
                               [record, text("Only the abstract is available for this screening pass.")],
                               ASSESS_SCHEMA, ctx.effort("screen"))
    result, material = screen, "abstract"
    if pdf and screen["mi_relevancy_score"] >= rel["screen_reject_below"]:
        result = ctx.reasoner.json("T1.8.assess", ASSESS_SYSTEM, [pdf_block(pdf, work.title), record],
                                   ASSESS_SCHEMA, ctx.effort("relevance"))
        material = "full_text"
    result["mi_relevancy_score"] = max(0, min(rel["scale_max"], int(result["mi_relevancy_score"])))
    result.update(provisional=material != "full_text", material=material, rubric_version=RUBRIC_VERSION,
                  assessed_at=now(), version=work.version_label)
    return result


def decide_candidate_status(ctx: Ctx, assessment: dict) -> str:
    rel, s = ctx.config["relevance"], assessment["mi_relevancy_score"]
    if s >= rel["accept_at"]:
        return "accepted_provisional" if assessment["provisional"] else "accepted"
    if s >= rel["defer_at"]:
        return "deferred"
    return "rejected"


# ---- workflow --------------------------------------------------------------------------------------------------
def _candidate_record(state, pid: str, work: Work) -> dict:
    c = state.candidates.setdefault(pid, {"identity": {"dois": []}, "versions_seen": [], "history": [],
                                          "status": None, "max_arxiv_version": 0})
    ident = c["identity"]
    ident.update(title=work.title, authors=work.authors, year=work.year, norm_title=norm_title(work.title),
                 arxiv_id=ident.get("arxiv_id") or work.arxiv_id, s2_id=ident.get("s2_id") or work.s2_id,
                 publication_status=("published" if "published" in (ident.get("publication_status"),
                                                                    work.publication_status)
                                     else work.publication_status))
    if work.doi and work.doi not in ident["dois"]:
        ident["dois"].append(work.doi)
    if work.version_label not in c["versions_seen"]:
        c["versions_seen"].append(work.version_label)
    c["max_arxiv_version"] = max(c["max_arxiv_version"], work.arxiv_version or 0)
    c["work"] = work.to_dict()
    return c


def merge_identifiers(ctx: Ctx, pid: str, work: Work) -> bool:
    """A duplicate or unchanged record's extra identifiers go on the existing candidate and, if archived, into its
    metadata.json (W1-AC3: one work, one directory holding every identifier). Version and status are untouched."""
    ident = ctx.state.candidates[pid]["identity"]
    before = repr(ident)
    if work.doi and work.doi.lower() not in [x.lower() for x in ident.setdefault("dois", [])]:
        ident["dois"].append(work.doi)
    for key in ("arxiv_id", "s2_id"):
        if getattr(work, key) and not ident.get(key):
            ident[key] = getattr(work, key)
    changed = repr(ident) != before
    if pid in ctx.state.papers:
        changed = record_identifiers(ctx, pid, work) or changed
    return changed


def _gather(ctx: Ctx, plan: dict, requeued: list[str]) -> list[Work]:
    st, pool = ctx.state, []
    # T1.2 requeue_deferred_and_provisional_candidates
    for pid in requeued:
        w = Work.from_dict(st.candidates[pid]["work"])
        w.found_via = "requeue"
        pool.append(w)
    # seeds for an initial execution (foundational literature, §5.1)
    for seed in plan["seed_works"]:
        try:
            w = ctx.sources.lookup_arxiv(seed["arxiv"])
        except SourceError as exc:
            st.add_limitation(f"seed {seed['arxiv']} unavailable: {exc}")
            continue
        if not w or norm_title(seed["expected_title"]) not in norm_title(w.title):
            st.add_limitation(f"seed {seed['arxiv']} title mismatch or missing; not ingested")
            continue
        w.found_via = "seed"
        pool.append(w)
    # T1.3 search_source_for_candidates
    for source in plan["sources"]:
        for q in plan["queries"]:
            try:
                pool += ctx.sources.search(source, q, plan["since"], plan["limit"])
            except SourceError as exc:
                st.add_limitation(f"{source} query '{q}' failed: {exc}")
    # T1.4 expand_via_citations_of_accepted_and_corpus_papers (depth 1, bounded)
    exp = ctx.config["discovery"]["citation_expansion"]
    seeds = [Work.from_dict(st.candidates[pid]["work"]) for pid in sorted(st.papers)[-exp["max_seed_papers"]:]]
    seeds += [w for w in pool if w.found_via == "seed"]
    expanded = []
    for w in seeds[: exp["max_seed_papers"]]:
        try:
            expanded += ctx.sources.expand(w, limit=25)
        except SourceError as exc:
            st.add_limitation(f"citation expansion from '{w.title[:60]}' failed: {exc}")
    pool += expanded[: exp["max_new_candidates"]]
    # T1.5 record_discovery_limitations
    st.add_limitation("research-laboratory publication pages are not searched programmatically")
    if len(expanded) > exp["max_new_candidates"]:
        st.add_limitation(f"citation expansion truncated at {exp['max_new_candidates']} candidates")
    # re-queued first, then records with an arXiv id, so a work's preprint identity is claimed before a
    # proceedings/journal record of the same work arrives (which then merges into it as a duplicate)
    return sorted(pool, key=lambda w: 0 if w.found_via == "requeue" else 1 if w.arxiv_id else 2)


def _enrich(ctx: Ctx, work: Work) -> Work:
    """Records found via S2/OpenAlex that carry an arXiv id lack version data; fetch it from arXiv."""
    if work.arxiv_id and not work.arxiv_version:
        try:
            full = ctx.sources.lookup_arxiv(work.arxiv_id)
        except SourceError:
            return work
        if full:
            full.doi = full.doi or work.doi
            full.s2_id, full.found_via = work.s2_id, work.found_via
            if work.publication_status == "published":
                full.venue, full.publication_status = work.venue or full.venue, "published"
            return full
    return work


def _process(ctx: Ctx, work: Work, cls: str, pid: str) -> str:
    st = ctx.state
    previous = st.candidates.get(pid, {})
    old_version = st.papers.get(pid, {}).get("current_version")
    c = _candidate_record(st, pid, work)
    c["found_via"] = work.found_via

    # T1.7 acquire_full_text_if_permitted
    try:
        pdf = ctx.sources.get_pdf(work, ctx.config["max_pdf_bytes"])
    except SourceError as exc:
        pdf = None
        c["access_limitation"] = f"full text not obtained: {exc}"
    if pdf:
        fsutil.write_bytes(ctx.repo.cached_pdf(pid, work.version_label), pdf)  # local reading copy only
    elif "access_limitation" not in c:
        c["access_limitation"] = "no open-access full text located"

    # T1.8 assess_mi_relevance, T1.9 decide_candidate_status
    assessment, changed = _record_assessment(c, assess_mi_relevance(ctx, work, pdf))
    status = decide_candidate_status(ctx, assessment)

    if status in ("accepted", "accepted_provisional"):
        r5 = None
        if cls == "revised_version" and old_version:
            r5 = compare_paper_versions(ctx, pid, old_version, work, pdf)
        already = work.version_label in st.papers.get(pid, {}).get("versions", [])
        archive_paper(ctx, work, assessment, cls, pdf, r5, paper_id=pid)
        if already and changed:  # re-assessment of an archived version (e.g. provisional -> full text)
            _update_archived_assessment(ctx, pid, work.version_label, assessment)
        c["assessment_ref"] = f"{st.papers[pid]['archive_dir']}/relevance/{work.version_label}.json"
        # T1.10 mark_pending_integration
        newly_in_corpus = previous.get("status") not in ("accepted", "accepted_provisional")
        if newly_in_corpus or (r5 and r5["substantive"]):
            st.papers[pid]["integration_status"] = "pending"
            st.papers[pid]["pending_reason"] = "substantive revision" if r5 else "newly accepted"
    return status


def _content(assessment: dict | None) -> dict | None:
    return None if assessment is None else {k: v for k, v in assessment.items() if k not in ASSESSMENT_BOOKKEEPING}


def _record_assessment(c: dict, new: dict) -> tuple[dict, bool]:
    """Keep every earlier assessment (X5). A re-assessment with the same content keeps the existing record, so an
    identical re-run changes no archive file; only state's bookkeeping field `last_assessed_at` moves."""
    old = c.get("assessment")
    c["last_assessed_at"] = new["assessed_at"]
    if _content(old) == _content(new):
        return old, False
    if old is not None:
        c.setdefault("assessment_history", []).append(old)
    c["assessment"] = new
    return new, True


def _update_archived_assessment(ctx: Ctx, pid: str, version: str, assessment: dict) -> None:
    """Supersede the archived relevance record without destroying it: the old one moves to relevance/history/."""
    d = ctx.repo.paper_dir(pid)
    current = d / "relevance" / f"{version}.json"
    old = fsutil.read_json(current)
    meta = fsutil.read_json(d / "metadata.json")
    entry = meta["versions"][version]
    if old is not None:
        stamp = re.sub(r"[^0-9A-Za-z]+", "", str(old.get("assessed_at", "unknown")))
        ref = f"relevance/history/{version}@{stamp}.json"
        fsutil.write_json(d / ref, old)
        if ref not in entry.setdefault("relevance_history", []):
            entry["relevance_history"].append(ref)
    fsutil.write_json(current, assessment)
    entry["relevance_provisional"] = assessment["provisional"]
    fsutil.write_json(d / "metadata.json", meta)


def discover_assess_ingest(ctx: Ctx) -> dict:
    st = ctx.state
    initial = st.latest_approved() is None  # W1's notion of "initial" (flagged ambiguity; decided here)
    plan = build_discovery_plan(ctx, initial)                                   # T1.1
    requeued = sorted(pid for pid, c in st.candidates.items()
                      if c.get("status") in REQUEUE_STATUSES and c.get("work"))  # T1.2
    pool = _gather(ctx, plan, requeued)                                         # T1.2 - T1.5
    counts: dict[str, int] = {}
    seen: set[str] = set()
    for work in pool:
        pid, cls = None, "unidentified"
        try:  # every per-candidate step, identity included: any exception → this candidate failed, loop goes on
            cls, pid = resolve_candidate_identity(st, work, set(requeued), seen)  # T1.6
            if cls in ("known_unchanged", "duplicate"):
                counts[cls] = counts.get(cls, 0) + 1
                if merge_identifiers(ctx, pid, work):
                    st.save()
                continue
            counts[cls] = counts.get(cls, 0) + 1
            seen.add(pid)
            work = _enrich(ctx, work)
            status = _process(ctx, work, cls, pid)                              # T1.7 - T1.10
            st.candidates[pid].pop("failure", None)
        except Exception as exc:  # noqa: BLE001 - recorded per candidate (W1-AC7)
            status, reason = "failed", f"{type(exc).__name__}: {exc}"
            if pid is None:  # no identity could be formed: nothing to key a candidate record on
                st.add_limitation(f"candidate '{(work.title or '?')[:80]}' could not be identified: {reason}")
                counts["failed"] = counts.get("failed", 0) + 1
                continue
            _candidate_record(st, pid, work)
            st.candidates[pid]["failure"] = reason
        st.set_candidate_status(pid, status, note=f"{cls} via {work.found_via}")  # T1.11 persist (all outcomes)
        counts[status] = counts.get(status, 0) + 1
        st.save()
    return {"initial": initial, "since": plan["since"], "counts": counts}
