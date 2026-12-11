"""R2_verify_claims_and_citations: citations resolve, claims are supported, empirical claims are cited (§2.2, §9.1)."""
from __future__ import annotations

from collections import defaultdict

from ..common import corpus, markdown
from ..common.context import Ctx
from ..common.reasoner import S, I, arr, as_json, document, enum, obj, text

SUPPORT_SCHEMA = obj(checks=arr(obj(
    index=I, support=enum("supported", "partially_supported", "not_supported"),
    issue=enum("none", "misattribution", "overstated_causality", "overgeneralization", "misquoted_number",
               "hedge_removed", "other"),
    explanation=S)))

UNCITED_SCHEMA = obj(uncited=arr(obj(section=S, sentence=S, reason=S)))

SUPPORT_SYSTEM = (
    "You verify a research summary against one cited source. For each numbered claim, decide whether the source "
    "supports it as stated. Check evidential strength (correlation or decodability stated as causation, "
    "intervention stated as full mechanism), scope (results from one model, scale or task stated generally), "
    "exact numbers, and whether hedges in the source were dropped. Judge only from the source provided; if the "
    "source material is only an abstract, say so in the explanation."
)

UNCITED_SYSTEM = (
    "Identify sentences in this research summary that make a substantive empirical claim (a statement about "
    "measured model behaviour, internal structure, or an experimental result) but carry no citation of the form "
    "[@key]. Ignore definitions, organisational text, open questions and statements about future work. Copy each "
    "sentence verbatim."
)


def verify_claims_and_citations(ctx: Ctx, summary_md: str, label: str, skip_sentences: set[str] | None = None,
                                check_support: bool = True) -> dict:
    cited = markdown.cited_sentences(summary_md)

    # T.R2.1 check_citations_resolve_to_corpus_entries
    unresolved = [{"key": k, "section": c["section"], "sentence": c["sentence"]}
                  for c in cited for k in c["keys"] if k not in ctx.state.papers]
    report = {"label": label, "unresolved_citations": unresolved, "claim_checks": [], "problems": [],
              "uncited_claims": [], "unchecked": [], "basis_by_key": {}}
    if not check_support:
        return _finish(report)

    # T.R2.2 check_claims_supported_by_cited_source
    by_key: dict[str, list[dict]] = defaultdict(list)
    for c in cited:
        if skip_sentences and c["sentence"] in skip_sentences:
            continue
        for k in c["keys"]:
            if k in ctx.state.papers:
                by_key[k].append(c)
    for key, claims in sorted(by_key.items()):
        blocks, basis = corpus.source_blocks(ctx, key)
        w = corpus.work(ctx, key, corpus.current_version(ctx, key))
        if basis != "full_text" and not (w and w.abstract):
            report["unchecked"] += [{"key": key, "sentence": c["sentence"], "reason": "source content unavailable"}
                                    for c in claims]
            continue
        report["basis_by_key"][key] = basis
        numbered = [{"index": i, "section": c["section"], "claim": c["sentence"]} for i, c in enumerate(claims)]
        result = ctx.reasoner.json("R2.check_support", SUPPORT_SYSTEM,
                                   blocks + [as_json(f"claims citing {key}", numbered)], SUPPORT_SCHEMA,
                                   ctx.effort("verify"))
        for chk in result["checks"]:
            if not 0 <= chk["index"] < len(claims):
                continue
            entry = {"key": key, "section": claims[chk["index"]]["section"],
                     "sentence": claims[chk["index"]]["sentence"], "basis": basis, **chk}
            entry.pop("index")
            report["claim_checks"].append(entry)
            if chk["support"] != "supported":
                report["problems"].append(entry)
        checked = {chk["index"] for chk in result["checks"]}
        report["unchecked"] += [{"key": key, "sentence": c["sentence"], "reason": "no verdict returned"}
                                for i, c in enumerate(claims) if i not in checked]

    # T.R2.3 list_unsupported_or_untraceable_claims
    result = ctx.reasoner.json("R2.uncited", UNCITED_SYSTEM, [document("summary", summary_md)], UNCITED_SCHEMA,
                               ctx.effort("verify"))
    report["uncited_claims"] = [u for u in result["uncited"] if not markdown.citations(u["sentence"])]
    return _finish(report)


def _finish(report: dict) -> dict:
    report["counts"] = {k: len(v) for k, v in report.items() if isinstance(v, list)}
    return report


def render(report: dict) -> str:
    """Markdown rendering used inside evaluation reports."""
    lines = [f"Verification of `{report['label']}`: {report['counts']}", ""]
    for u in report["unresolved_citations"]:
        lines.append(f"- **Unresolved citation** `@{u['key']}` ({u['section']}): \"{u['sentence']}\"")
    for p in report["problems"]:
        lines.append(f"- **{p['support']} / {p['issue']}** `@{p['key']}` ({p['section']}, basis: {p['basis']}): "
                     f"\"{p['sentence']}\" — {p['explanation']}")
    for u in report["uncited_claims"]:
        lines.append(f"- **Uncited empirical claim** ({u['section']}): \"{u['sentence']}\" — {u['reason']}")
    for u in report["unchecked"]:
        lines.append(f"- *Not checked* `@{u['key']}`: \"{u['sentence']}\" ({u['reason']})")
    if len(lines) == 2:
        lines.append("No problems found.")
    return "\n".join(lines) + "\n"
