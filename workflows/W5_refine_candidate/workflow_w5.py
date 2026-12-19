"""W5_refine_candidate: triage recommendations against evidence and produce version<N>b (spec §8)."""
from __future__ import annotations

from ..common import fsutil, markdown
from ..common.context import Ctx
from ..common.reasoner import S, B, arr, as_json, document, enum, obj
from ..W2_establish_synthesis_baseline.workflow_w2 import Baseline
from ..W4_evaluate_candidate.workflow_w4 import primary_sources

TRIAGE_SCHEMA = obj(dispositions=arr(obj(id=S, disposition=enum("implement", "reject", "defer", "infeasible"),
                                         rationale=S, precludes_approval=B)))
APPLY_SCHEMA = obj(markdown=S, applied=arr(obj(id=S, change=S, location=S)))

TRIAGE_SYSTEM = (
    "Decide how to handle each evaluation recommendation for a research summary. Check each against the primary "
    "literature supplied: implement it only if the evidence supports it; reject it (with an evidence-based "
    "rationale) if it conflicts with the evidence; defer it if it is valid but belongs to a later cycle; mark it "
    "infeasible if it cannot be carried out with the available material. For every recommendation not implemented, "
    "state whether leaving it unresolved should preclude approval of the summary."
)
APPLY_SYSTEM = (
    "Revise the research summary by implementing exactly the listed recommendations, including structural changes "
    "(new, split, merged, renamed or reordered '##' sections) where they are among them. Leave every other passage "
    "unchanged. Preserve all claims, qualifications and citations except where a recommendation requires changing "
    "them. Keep the citation syntax [@paper_id, locator]. Do not introduce claims that the cited sources do not "
    "support. Return the complete revised document and, for each implemented recommendation id, what you changed "
    "and where."
)


def refine_candidate(ctx: Ctx, base: Baseline) -> dict:
    st, repo, n = ctx.state, ctx.repo, base.n
    ev = fsutil.read_json(repo.evaluation_json(n))
    recs = ev["recommendations"]
    candidate = repo.candidate(n).read_text(encoding="utf-8")
    keys = sorted({k for r in recs for k in markdown.citation_keys(r["affected_content"] + " " + r["problem"])
                   if k in st.papers} | {p["paper_id"] for p in base.input_set})
    primary, _ = primary_sources(ctx, keys)

    # T5.1 triage_against_evidence
    out = ctx.reasoner.json("T5.1.triage", TRIAGE_SYSTEM, [document("candidate", candidate),
                                                           as_json("recommendations", recs)] + primary,
                            TRIAGE_SCHEMA, ctx.effort("refine"))
    returned = {d["id"]: d for d in out["dispositions"]}
    dispositions = []
    for r in recs:  # exactly one disposition per recommendation
        d = returned.get(r["id"]) or {"id": r["id"], "disposition": "infeasible",
                                      "rationale": "triage returned no disposition",
                                      "precludes_approval": r["severity"] == "consequential"}
        dispositions.append({**d, "severity": r["severity"]})

    implement = [r for r in recs if returned.get(r["id"], {}).get("disposition") == "implement"]
    refined_file = None
    if implement:
        # T5.2 apply_recommendations_to_candidate (based on version<N>)
        applied = ctx.reasoner.json("T5.2.apply", APPLY_SYSTEM, [document("candidate", candidate),
                                                                 as_json("recommendations to implement", implement)]
                                    + primary, APPLY_SCHEMA, ctx.effort("refine"))
        done = {a["id"]: a for a in applied["applied"]}
        for d in dispositions:
            if d["disposition"] == "implement":
                if d["id"] in done:
                    d["applied"] = done[d["id"]]
                else:
                    d.update(disposition="infeasible", rationale="selected for implementation but not applied by "
                             "the refinement", precludes_approval=d["severity"] == "consequential")
        if done:
            # T5.3 write_refined_candidate (version<N> kept unchanged)
            fsutil.write_text(repo.candidate(n, refined=True), applied["markdown"].rstrip() + "\n")
            refined_file = repo.candidate(n, refined=True).name

    # T5.4 record_recommendation_dispositions (always)
    ev["dispositions"], ev["refined_file"] = dispositions, refined_file
    fsutil.write_json(repo.evaluation_json(n), ev)
    lines = ["", "## Refinement dispositions (W5)",
             f"Refined candidate: `{refined_file}`" if refined_file else "No refined candidate produced "
             "(no recommendation was implemented).", ""]
    for d in dispositions:
        lines.append(f"- **{d['id']}** ({d['severity']}): **{d['disposition']}**: {d['rationale']}"
                     + (f" Applied: {d['applied']['change']} ({d['applied']['location']})" if d.get("applied") else "")
                     + (" *Precludes approval while unresolved.*" if d["disposition"] != "implement"
                        and d["precludes_approval"] else ""))
    fsutil.append_text(repo.evaluation(n), "\n".join(lines) + "\n")
    if refined_file:
        st.set_version_status(n, "refined", files={**st.version(n)["files"], "refined": refined_file})
    st.save()
    return {"dispositions": dispositions, "refined_file": refined_file}
