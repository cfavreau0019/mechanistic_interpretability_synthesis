"""W1_discover_assess_ingest: discovery plan -> candidates -> identity -> relevance -> archive -> pending."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable

from workflows.common.identity import identifiers, paper_id_for, same_work, version_rank
from workflows.common.llm import (INT, LLM, LLMError, NUM, STR, arr, enum, obj, pdf_block, source,
                                  text_block)
from workflows.common.repo import Repo
from workflows.common.sources import SemanticScholarSource, Source, SourceError, download
from workflows.common.state import State, now
from workflows.R4_archive_paper import workflow_r4 as R4
from workflows.R5_compare_paper_versions import workflow_r5 as R5

# ---- T1.1 discovery plan --------------------------------------------------
# Illustrative §5.1 topics and alternative terminology (not a taxonomy). Queries use the
# phrasing of adjacent communities so discovery is not bound to the term "mechanistic interpretability".
TOPIC_QUERIES = [
    "mechanistic interpretability",
    "circuits in neural networks",
    "transformer circuits attention heads mechanism",
    "sparse autoencoder features language model",
    "superposition polysemantic neurons",
    "representation geometry language model internal",
    "linear representation hypothesis",
    "probing classifier internal representations",
    "activation patching causal tracing",
    "causal abstraction neural network interpretability",
    "attribution patching path patching",
    "induction heads in-context learning mechanism",
    "steering vectors activation engineering",
    "automated interpretability neuron explanation",
    "faithfulness evaluation of interpretability explanations",
    "grokking mechanism training dynamics",
    "reasoning mechanisms inside language models",
    "knowledge localization model editing mechanism",
    "vision model features interpretability circuits",
    "theory of learned computation neural network",
]
# T1.2 re-queues deferred and provisional candidates; `failed` ones (incompletely assessed) are re-queued
# too, because §5.4/§10 require incompletely assessed work to stay eligible.
REQUEUE_STATUSES = ("deferred", "accepted_provisional", "failed")
CONTRIBUTION_TYPES = ("empirical_mechanism", "methodology", "theory", "resource", "evaluation_of_methods",
                      "negative_result_or_critique", "review_or_synthesis")


@dataclass
class Config:
    per_query: int = 25                 # results per (source, query)
    influential_per_query: int = 10     # initial run: most-cited works per query
    expand_papers: int = 15             # T1.4 bound: corpus papers expanded per run
    expand_per_paper: int = 20          # T1.4 bound: neighbours per expanded paper
    screen_batch: int = 25
    accept_score: float = 6.0           # placeholder thresholds: the rubric is defined outside the spec (§5.2)
    defer_score: float = 4.0


@dataclass
class Candidate:
    record: dict
    requeued: bool = False
    paper_id: str = ""
    identity_class: str = ""
    known_id: str | None = None
    full_text: object = None
    assessment: dict = field(default_factory=dict)
    status: str = ""


def build_plan(state: State, sources: dict[str, Source], cfg: Config) -> list[dict]:
    since = last_discovery_date(state)
    plan = [{"source": s, "query": q, "mode": "recent", "since": since, "limit": cfg.per_query}
            for q in TOPIC_QUERIES for s in sources]
    if state.is_first_execution and "semantic_scholar" in sources:   # foundational / influential work
        plan += [{"source": "semantic_scholar", "query": q, "mode": "influential", "since": None,
                  "limit": cfg.influential_per_query} for q in TOPIC_QUERIES]
    return plan


def last_discovery_date(state: State) -> str | None:
    for r in reversed(state.runs):
        if r is not state.run and any(o["op"] == "W1" and o["outcome"] == "ok" for o in r["operations"]):
            return r["started"][:10]
    return None


# ---- LLM schemas -----------------------------------------------------------
SCREEN_SCHEMA = obj({"items": arr(obj({"id": STR, "possibly_relevant": enum("yes", "unclear", "no"),
                                       "reason": STR}))})
ASSESS_SCHEMA = obj({
    "mi_relevancy_score": NUM,
    "determination": enum("relevant", "borderline", "not_relevant"),
    "contribution_types": arr(enum(*CONTRIBUTION_TYPES)),
    "directness": INT, "mechanistic_specificity": INT, "scientific_utility": INT,
    "basis": STR, "uncertainty": STR,
})
RELEVANCE_RULES = (
    "Mechanistic interpretability (MI) = scientific investigation of how neural networks internally implement "
    "computations, representations, algorithms and behaviours through their learned components. Relevant: "
    "empirical findings about internal mechanisms/circuits/representations; MI methods; theory of internal "
    "computation; datasets/benchmarks/resources with a substantive mechanistic link; evaluations of MI methods or "
    "of mechanistic explanations; negative results and critiques; conceptual reviews. Judge each paper against "
    "its own purpose (a method or theory paper need not find a circuit). NOT MI merely for using related words: "
    "generic XAI attribution without mechanistic claims, black-box behavioural analysis, performance "
    "benchmarking, general model engineering. Relevance is NOT quality: do not penalise weak evidence and do "
    "not reward rigour outside scope."
)
SCREEN_SYSTEM = (
    "You pre-screen titles and abstracts for a mechanistic interpretability corpus. " + RELEVANCE_RULES +
    " Answer 'no' ONLY when the abstract clearly has no connection to the internal computation of neural "
    "networks; answer 'unclear' whenever in doubt."
)
ASSESS_SYSTEM = (
    "You assess one paper's relevance to mechanistic interpretability. " + RELEVANCE_RULES +
    " Score mi_relevancy_score from 0 (unrelated) to 10 (central MI contribution). directness, "
    "mechanistic_specificity and scientific_utility are 0-10 sub-scores. basis: the specific content that "
    "justifies the determination. uncertainty: what is unclear, including limits of the material provided."
)


def run(repo: Repo, state: State, llm: LLM, sources: dict[str, Source], cfg: Config | None = None,
        fetch_pdf: Callable[[str], bytes] = download) -> dict:
    cfg = cfg or Config()
    s2 = sources.get("semantic_scholar") if isinstance(sources.get("semantic_scholar"), SemanticScholarSource) \
        else sources.get("semantic_scholar")
    stats = {"discovered": 0, "skipped": 0, "assessed": 0, "accepted": 0, "pending_marked": 0}

    plan = build_plan(state, sources, cfg)                                       # T1.1
    cands = [Candidate(c["record"], requeued=True)                               # T1.2
             for c in state.candidates.values() if c["status"] in REQUEUE_STATUSES]
    for step in plan:                                                            # T1.3
        src = sources[step["source"]]
        try:
            found = (src.most_cited(step["query"], step["limit"]) if step["mode"] == "influential"
                     else src.search(step["query"], step["limit"], step["since"]))
            cands += [Candidate(r) for r in found if r.get("title")]
        except SourceError as e:
            state.record_limitation(f"{step['source']} search failed for '{step['query']}': {e}")
    if s2 is not None:                                                           # T1.4
        cands += expand_citations(state, s2, cfg)
    state.record_limitation(                                                     # T1.5
        "Research-laboratory publication pages and paywalled journal indexes are not searched directly; "
        "coverage relies on arXiv and Semantic Scholar indexing.")
    stats["discovered"] = len(cands)

    batch_ids: list[dict] = []
    todo: list[Candidate] = []
    for c in cands:                                                              # T1.6
        resolve_identity(state, c, batch_ids)
        if c.identity_class in ("known_unchanged", "duplicate"):
            stats["skipped"] += 1
            continue
        todo.append(c)

    screen(llm, todo, cfg)                     # T1.8 stage 1 (abstract screen); see ARCHITECTURE.md
    for c in todo:
        try:
            if c.status != "rejected":
                acquire_full_text(repo, state, c, fetch_pdf)                     # T1.7
                c.assessment = assess(llm, c)                                    # T1.8 stage 2
                c.status = decide(c.assessment, cfg)                             # T1.9
            stats["assessed"] += 1
            if c.status in ("accepted", "accepted_provisional"):
                r5 = None
                if c.identity_class == "revised_version":
                    r5 = R5.run(repo, state, llm, c.paper_id, state.papers[c.paper_id]["current_version"],
                                c.record, c.record.get("arxiv_version") or "v0", c.full_text)
                bib = (lambda rec: (s2.paper(f"arXiv:{rec['arxiv_id']}") or {}).get("bibtex")
                       if rec.get("arxiv_id") else None) if s2 is not None else None
                was_known = c.paper_id in state.papers
                R4.run(repo, state, {"paper_id": c.paper_id, "record": c.record, "status": c.status,
                                     "version": c.record.get("arxiv_version") or "v0",
                                     "assessment": c.assessment, "full_text": c.full_text, "r5": r5},
                       bib_lookup=_safe(bib))
                stats["accepted"] += 1
                if not was_known or (r5 and r5["substantive"]):                  # T1.10
                    state.set_integration(c.paper_id, "pending")
                    stats["pending_marked"] += 1
        except (LLMError, SourceError, OSError) as e:
            c.status = "failed"
            c.assessment = {**c.assessment, "error": str(e)}
            state.record_limitation(f"{c.paper_id}: processing failed ({e})")
        persist(state, c)                                                        # T1.11
        state.save()                       # progress survives a later failure (X1)
    return stats


def expand_citations(state: State, s2, cfg: Config) -> list[Candidate]:
    """T1.4: neighbours of the most recently archived corpus papers (depth 1, bounded)."""
    ids = sorted(state.papers.values(), key=lambda p: p["versions"][-1]["archived_at"] if p["versions"] else "",
                 reverse=True)[: cfg.expand_papers]
    out = []
    for p in ids:
        cid = state.candidates.get(p["paper_id"], {}).get("identity", {})
        ref = f"arXiv:{cid['arxiv_id']}" if cid.get("arxiv_id") else cid.get("s2_id")
        if not ref:
            continue
        for direction in ("citations", "references"):
            try:
                out += [Candidate(r) for r in s2.neighbours(ref, direction, cfg.expand_per_paper)]
            except SourceError as e:
                state.record_limitation(f"citation expansion ({direction}) failed for {p['paper_id']}: {e}")
    return out


def resolve_identity(state: State, c: Candidate, batch: list[dict]) -> None:
    """T1.6: new | known_unchanged | revised_version | duplicate (re-queued candidates are never skipped)."""
    ids = identifiers(c.record)
    for prev in batch:
        if same_work(prev["ids"], ids):
            _merge(prev["record"], c.record)
            c.identity_class, c.paper_id = "duplicate", prev["paper_id"]
            return
    known = next((pid for pid, rec in state.candidates.items() if same_work(rec["identity"], ids)), None)
    c.paper_id = known or paper_id_for(c.record)
    if c.requeued:
        c.identity_class = "requeued"
    elif known is None:
        c.identity_class = "new"
    else:
        seen = state.candidates[known].get("versions_seen", [])
        newer = version_rank(c.record.get("arxiv_version")) > max((version_rank(v) for v in seen), default=0)
        accepted = state.candidates[known]["status"] in ("accepted", "accepted_provisional")
        c.identity_class = "revised_version" if newer and accepted else "known_unchanged"
    batch.append({"ids": ids, "record": c.record, "paper_id": c.paper_id})


def _merge(into: dict, other: dict) -> None:
    for k, v in other.items():
        if into.get(k) in (None, "", []) and v not in (None, "", []):
            into[k] = v


def screen(llm: LLM, todo: list[Candidate], cfg: Config) -> None:
    fresh = [c for c in todo if c.identity_class == "new"]
    for i in range(0, len(fresh), cfg.screen_batch):
        batch = fresh[i:i + cfg.screen_batch]
        listing = "\n\n".join(f"id={j}\ntitle: {c.record['title']}\nabstract: {c.record.get('abstract') or '(none)'}"
                              for j, c in enumerate(batch))
        out = llm.json("w1_screen", SCREEN_SYSTEM, source("candidates", listing), SCREEN_SCHEMA, effort="low")
        verdict = {r["id"]: r for r in out["items"]}
        for j, c in enumerate(batch):
            r = verdict.get(str(j))
            if r and r["possibly_relevant"] == "no" and c.record.get("abstract"):
                c.status = "rejected"
                c.assessment = {"mi_relevancy_score": 0, "determination": "not_relevant", "contribution_types": [],
                                "basis": r["reason"], "uncertainty": "Screened from title and abstract only.",
                                "provisional": True, "stage": "abstract_screen", "assessed_at": now(),
                                "abstract": c.record.get("abstract")}


def acquire_full_text(repo: Repo, state: State, c: Candidate, fetch_pdf) -> None:
    url = c.record.get("pdf_url") or (f"https://arxiv.org/pdf/{c.record['arxiv_id']}{c.record.get('arxiv_version') or ''}"
                                      if c.record.get("arxiv_id") else None)
    if not url:
        return
    path = repo.cache_pdf(c.paper_id, c.record.get("arxiv_version") or "v0")
    if path.exists():
        c.full_text = path
        return
    try:
        data = fetch_pdf(url)
        if not data.startswith(b"%PDF"):
            raise SourceError("response is not a PDF")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        c.full_text = path
    except SourceError as e:
        state.record_limitation(f"{c.paper_id}: full text not acquired ({e}); assessment will be provisional")


def assess(llm: LLM, c: Candidate) -> dict:
    head = text_block(f"Title: {c.record['title']}\nAuthors: {', '.join(c.record.get('authors') or [])}\n"
                      f"Venue/status: {c.record.get('venue') or c.record.get('publication_status') or 'unknown'}")
    if c.full_text is not None:
        blocks, provisional = [head, pdf_block(c.full_text, c.record["title"])], False
    else:
        blocks = [head, text_block(source("abstract", c.record.get("abstract") or "(no abstract)")),
                  text_block("Only the abstract is available; your assessment is provisional.")]
        provisional = True
    out = llm.json("w1_assess", ASSESS_SYSTEM, blocks, ASSESS_SCHEMA, effort="medium")
    return {**out, "provisional": provisional, "stage": "full_text" if not provisional else "abstract_only",
            "assessed_at": now(), "abstract": c.record.get("abstract")}


def decide(a: dict, cfg: Config) -> str:
    score = a["mi_relevancy_score"]
    if a["determination"] == "relevant" and score >= cfg.accept_score:
        return "accepted_provisional" if a["provisional"] else "accepted"
    if a["determination"] == "not_relevant" or score < cfg.defer_score:
        return "rejected"
    return "deferred"


def persist(state: State, c: Candidate) -> None:
    rec = state.candidates.setdefault(c.paper_id, {"paper_id": c.paper_id, "history": [], "versions_seen": []})
    rec["identity"] = identifiers(c.record)
    rec["record"] = c.record
    v = c.record.get("arxiv_version") or "v0"
    if v not in rec["versions_seen"]:
        rec["versions_seen"].append(v)
    status = c.status
    if c.identity_class == "revised_version" and status not in ("accepted", "accepted_provisional"):
        # A revision's re-assessment never silently removes an accepted work from the corpus (§5.3):
        # the earlier acceptance stands and the disagreement is surfaced for review.
        state.record_limitation(f"{c.paper_id}: revision {v} assessed as {status}; earlier acceptance kept")
        status = rec["status"]
    rec["status"] = status
    rec["assessment"] = {k: v for k, v in c.assessment.items() if k != "abstract"}
    rec["history"].append({"at": now(), "status": status, "assessed_as": c.status, "identity_class": c.identity_class,
                           "run": state.run and state.run["run_id"]})
    state.event("candidate", paper=c.paper_id, status=status, identity_class=c.identity_class)


def _safe(fn):
    if fn is None:
        return None

    def wrapped(rec):
        try:
            return fn(rec)
        except SourceError:
            return None
    return wrapped
