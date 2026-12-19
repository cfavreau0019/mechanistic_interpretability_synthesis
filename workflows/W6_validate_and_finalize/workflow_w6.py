"""W6_validate_and_finalize: final validation and promotion to canonical (spec §9)."""
from __future__ import annotations

from ..common import fsutil, markdown
from ..common.context import Ctx
from ..common.reasoner import S, B, arr, as_json, document, enum, obj
from ..common.state import now
from ..R2_verify_claims_and_citations import workflow_r2 as r2
from ..R3_compare_summaries import workflow_r3 as r3
from ..W2_establish_synthesis_baseline.workflow_w2 import Baseline

CRITERIA = {  # spec §9.1, in order
    "C1": "Consequential scientific inaccuracies and unsupported modifications have been resolved.",
    "C2": "Citations are valid, traceable, and appropriate to the claims they support.",
    "C3": "Previously represented knowledge has been preserved or revised with scientific justification.",
    "C4": "Substantive new research contributions have been appropriately represented.",
    "C5": "Scientific uncertainty and limitations are communicated appropriately.",
    "C6": "The summary remains internally consistent and conceptually coherent.",
    "C7": "Any unresolved evaluation recommendations have been documented and do not preclude approval.",
}
SCHEMA = obj(criteria=arr(obj(id=enum(*CRITERIA), satisfied=B, evidence=S)))
SYSTEM = (
    "Perform final validation of a research summary before it may become canonical. Judge each of the seven "
    "criteria separately from the evidence supplied (evaluation findings, dispositions, re-verification and diffs). "
    "Where a refined version exists, check that it resolves the evaluation findings WITHOUT introducing new "
    "inaccuracies, unsupported claims or losses of established knowledge; diff labels marked provisional must be "
    "confirmed or rejected against the evidence. A criterion is satisfied only if the evidence shows it."
)


def _guards(ev: dict, r2_report: dict, refined: bool) -> dict[str, list[str]]:
    """Deterministic failures that override the model's judgment for a criterion."""
    g: dict[str, list[str]] = {k: [] for k in CRITERIA}
    g["C2"] += [f"unresolved citation @{u['key']}" for u in r2_report["unresolved_citations"]]
    g["C2"] += [f"claim not supported by @{p['key']}" for p in r2_report["problems"] if p["support"] == "not_supported"]
    for d in ev.get("dispositions", []):
        if d["disposition"] != "implement" and d["precludes_approval"]:
            g["C7"].append(f"{d['id']} unresolved and precludes approval")
    if ev["verdict"] == "refine" and not refined:
        g["C1"].append("evaluation required refinement but no refined version was produced")
    return g


def validate_and_finalize(ctx: Ctx, base: Baseline) -> dict:
    st, repo, n = ctx.state, ctx.repo, base.n
    ev = fsutil.read_json(repo.evaluation_json(n))

    # T6.1 select_approval_target
    refined = bool(ev.get("refined_file")) and repo.candidate(n, refined=True).exists()
    target = repo.candidate(n, refined=refined)
    target_md = target.read_text(encoding="utf-8")
    evidence = {"evaluation": {k: ev[k] for k in ("verdict", "recommendations", "coverage", "hard_failures")},
                "dispositions": ev.get("dispositions", [])}

    if refined:
        vn = repo.candidate(n).read_text(encoding="utf-8")
        evidence["diff_vs_candidate"] = r3.compare_summaries(ctx, vn, target_md, repo.candidate(n).name, target.name)
        if base.baseline:
            prev = (repo.summary / base.baseline["file"]).read_text(encoding="utf-8")
            evidence["diff_vs_previous"] = r3.compare_summaries(ctx, prev, target_md, base.baseline["file"], target.name)
        verified = {c["sentence"] for c in ev["verification"]["claim_checks"] if c["support"] == "supported"}
        r2_report = r2.verify_claims_and_citations(ctx, target_md, target.name,
                                                   skip_sentences=verified & {c["sentence"] for c in
                                                                              markdown.cited_sentences(target_md)})
    else:
        r2_report = ev["verification"]  # W4 verified this exact file (sketch Q3: no independent re-pass)
    evidence["verification"] = {k: r2_report[k] for k in ("unresolved_citations", "problems", "uncited_claims",
                                                          "unchecked")}
    for key in ("diff_vs_candidate", "diff_vs_previous"):
        if key in evidence:
            evidence[key] = {"claim_changes": evidence[key]["claim_changes"], "textual": evidence[key]["textual"]}

    # T6.2 check_final_validation_criteria
    judged = ctx.reasoner.json("T6.2.validate", SYSTEM, [as_json("criteria", CRITERIA),
                                                         document(f"approval target {target.name}", target_md),
                                                         as_json("evidence", evidence)], SCHEMA, ctx.effort("validate"))
    by_id = {c["id"]: c for c in judged["criteria"]}
    guards = _guards(ev, r2_report, refined)
    results = []
    for cid, text_ in CRITERIA.items():
        c = by_id.get(cid, {"satisfied": False, "evidence": "no judgment returned"})
        ok = c["satisfied"] and not guards[cid]
        results.append({"id": cid, "criterion": text_, "satisfied": ok, "evidence": c["evidence"],
                        "guard_failures": guards[cid]})
    passed = all(r["satisfied"] for r in results)

    # T6.3 record_validation_outcome_in_report
    outcome = {"target": target.name, "passed": passed, "criteria": results, "at": now(),
               "reverification": {"r2": evidence["verification"],
                                  "diffs": {k: evidence[k] for k in ("diff_vs_candidate", "diff_vs_previous")
                                            if k in evidence}}}
    ev["validation"] = outcome
    fsutil.write_json(repo.evaluation_json(n), ev)
    lines = ["", "## Final validation (W6)", f"Approval target: `{target.name}`. Outcome: "
             f"**{'approved' if passed else 'not approved'}**.", ""]
    for r in results:
        lines.append(f"- {r['id']} {'✔' if r['satisfied'] else '✘'} {r['criterion']} {r['evidence']}"
                     + (f" Guard: {'; '.join(r['guard_failures'])}" if r["guard_failures"] else ""))
    if refined:
        lines += ["", "### Re-verification of the refined version", r2.render(r2_report)]
        for key in ("diff_vs_candidate", "diff_vs_previous"):
            if key in outcome["reverification"]["diffs"]:
                d = outcome["reverification"]["diffs"][key]
                lines.append(r3.render({"a": key, "b": target.name, **d}))
    fsutil.append_text(repo.evaluation(n), "\n".join(lines) + "\n")

    if passed:
        # T6.5 + T6.6 recorded first (state is authoritative), then T6.4 promotes the file atomically.
        for item in base.input_set:
            p = st.papers[item["paper_id"]]
            if p.get("current_version") == item["version"]:
                p.update(integration_status="integrated", integrated_version=n, pending_reason=None)
            p.setdefault("integration_history", []).append({"version": n, "paper_version": item["version"]})
        st.set_version_status(n, "approved", approved_file=target.name)
        st.save()
        fsutil.write_text(repo.canonical, target_md)                               # T6.4
    else:
        st.set_version_status(n, "rejected", rejected_at="validation")             # T6.7
        st.save()
    return outcome
