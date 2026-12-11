"""R2_verify_claims_and_citations: read-only check of a summary's citations and claims.

T.R2.1 deterministic; T.R2.2 and the substantiveness filter of T.R2.3 use the LLM.
"""
from __future__ import annotations

import json

from workflows.common.llm import (BOOL, LLM, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, pdf_block, source,
                                  text_block)
from workflows.common.repo import Repo
from workflows.common.state import State
from workflows.common.text import Claim, claims, looks_empirical, normalize

ACCEPTED = ("accepted", "accepted_provisional")
VERDICTS = ("supported", "partially_supported", "overstated", "unsupported", "misattributed", "unverifiable")
BATCH = 30

SUPPORT_SCHEMA = obj({"claims": arr(obj({"id": STR, "verdict": enum(*VERDICTS), "problem": STR}))})
UNCITED_SCHEMA = obj({"sentences": arr(obj({"id": STR, "needs_citation": BOOL, "reason": STR}))})

SUPPORT_SYSTEM = (
    "You verify claims from a mechanistic interpretability research summary against the ONE paper they "
    "cite. For each claim decide: supported; partially_supported (some parts unsupported); overstated "
    "(stronger evidence, wider scope, causal wording, or more certainty than the paper shows; misquoted "
    "numbers); unsupported (the paper does not make or support it); misattributed (the paper is about "
    "something else); unverifiable (the material provided is insufficient). Check the locator when given. "
    "problem: '' if supported, else what exactly is wrong. " + SCIENTIFIC_STANDARDS
)
UNCITED_SYSTEM = (
    "Decide which sentences from a mechanistic interpretability research summary are substantive empirical "
    "claims that need a citation: statements of experimental results, measured quantities, or findings "
    "about specific models. Definitions, organisational sentences, open questions and the summary's own "
    "framing do not need citations."
)


def run(repo: Repo, state: State, llm: LLM | None, summary: str,
        claim_filter: set[str] | None = None) -> dict:
    """claim_filter: normalised claim texts to check with the LLM (None = all). Citation resolution
    (T.R2.1) always covers the whole document."""
    all_claims = claims(summary)
    report = {"citations_checked": 0, "dangling": [], "claim_findings": [], "unchecked": [], "uncited": [],
              "claims_checked": 0}

    # T.R2.1 citations resolve to corpus entries
    by_paper: dict[str, list[tuple[str, Claim]]] = {}
    for i, c in enumerate(all_claims):
        for cit in c.citations:
            report["citations_checked"] += 1
            p = state.papers.get(cit.paper_id)
            cand = state.candidates.get(cit.paper_id, {})
            if not p or cand.get("status") not in ACCEPTED or \
                    not (repo.paper_dir(cit.paper_id) / "metadata.json").exists():
                report["dangling"].append({"paper_id": cit.paper_id, "claim": c.text, "section": c.section,
                                           "problem": "citation does not resolve to an accepted corpus paper"})
            elif claim_filter is None or normalize(c.text) in claim_filter:
                by_paper.setdefault(cit.paper_id, []).append((f"k{i}", c))

    # T.R2.2 claims supported by cited source
    for pid, items in by_paper.items():
        material = _material(repo, state, pid)
        if material is None or llm is None:
            reason = "no full text or extraction available" if material is None else "no LLM configured"
            report["unchecked"] += [{"paper_id": pid, "claim": c.text, "section": c.section, "reason": reason}
                                    for _, c in items]
            continue
        for start in range(0, len(items), BATCH):
            batch = items[start:start + BATCH]
            listing = "\n".join(
                f"id={cid} locator={next((x.locator for x in c.citations if x.paper_id == pid), None) or '-'}: "
                f"{c.text}" for cid, c in batch)
            out = llm.json("r2_check_support", SUPPORT_SYSTEM,
                           material + [text_block(source("claims", listing))], SUPPORT_SCHEMA, effort="medium")
            got = {r["id"]: r for r in out["claims"]}
            for cid, c in batch:
                report["claims_checked"] += 1
                r = got.get(cid)
                if r is None or r["verdict"] == "unverifiable":
                    report["unchecked"].append({"paper_id": pid, "claim": c.text, "section": c.section,
                                                "reason": (r or {}).get("problem") or "not assessed"})
                elif r["verdict"] != "supported":
                    report["claim_findings"].append({"paper_id": pid, "claim": c.text, "section": c.section,
                                                     "verdict": r["verdict"], "problem": r["problem"]})

    # T.R2.3 unsupported or untraceable claims: uncited sentences that look empirical
    cands = [(f"u{i}", c) for i, c in enumerate(all_claims)
             if not c.citations and looks_empirical(c.text)
             and (claim_filter is None or normalize(c.text) in claim_filter)]
    if cands and llm is not None:
        out = llm.json("r2_uncited", UNCITED_SYSTEM,
                       source("sentences", "\n".join(f"id={i}: {c.text}" for i, c in cands)),
                       UNCITED_SCHEMA, effort="low")
        need = {r["id"]: r["reason"] for r in out["sentences"] if r["needs_citation"]}
        report["uncited"] = [{"claim": c.text, "section": c.section, "reason": need[i]} for i, c in cands if i in need]
    elif cands:
        report["uncited"] = [{"claim": c.text, "section": c.section,
                              "reason": "heuristic only (no LLM): uncited sentence with empirical wording"}
                             for _, c in cands]
    report["ok"] = not (report["dangling"] or report["claim_findings"] or report["uncited"])
    return report


def _material(repo: Repo, state: State, pid: str) -> list[dict] | None:
    """Primary text when available; otherwise the retained extraction, labelled as such."""
    p = state.papers[pid]
    version = p.get("current_version") or "v0"
    pdf = repo.paper_pdf(pid, version)
    if pdf is not None:
        return [text_block(f"Cited paper {pid}:"), pdf_block(pdf, pid)]
    ext = state.extractions.get(f"{pid}@{version}")
    if ext and (repo.root / ext).exists():
        return [text_block(f"Cited paper {pid}: full text unavailable; this is a structured extraction of it. "
                           "Judge 'unverifiable' where the extraction cannot settle a claim."),
                text_block(source(f"extraction-{pid}", (repo.root / ext).read_text(encoding="utf-8")))]
    return None


def render(report: dict) -> str:
    out = [f"Citations checked: {report['citations_checked']}; claims checked against sources: "
           f"{report['claims_checked']}."]
    for title, key, fields in (("Dangling or non-corpus citations", "dangling", ("paper_id", "problem")),
                               ("Claims not supported by their cited source", "claim_findings",
                                ("paper_id", "verdict", "problem")),
                               ("Substantive empirical claims without citation", "uncited", ("reason",)),
                               ("Claims that could not be checked", "unchecked", ("paper_id", "reason"))):
        items = report[key]
        out.append(f"\n**{title}:** {len(items) or 'none'}")
        for it in items:
            extra = "; ".join(f"{f}: {it[f]}" for f in fields if it.get(f))
            out.append(f"- [{it['section']}] “{it['claim']}” — {extra}")
    return "\n".join(out)


def as_json(report: dict) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False)
