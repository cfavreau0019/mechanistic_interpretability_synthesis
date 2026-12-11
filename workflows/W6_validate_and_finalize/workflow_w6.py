"""W6_validate_and_finalize: select target, re-verify a refinement, check §9.1, promote or record non-approval."""
from __future__ import annotations

import json

from workflows.common.llm import LLM, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, source
from workflows.common.repo import Repo
from workflows.common.state import State, now
from workflows.common.text import normalize, parse_citations
from workflows.R2_verify_claims_and_citations import workflow_r2 as R2
from workflows.R3_compare_summaries import workflow_r3 as R3

CRITERIA = (
    ("inaccuracies_resolved", "Consequential scientific inaccuracies and unsupported modifications have been resolved."),
    ("citations_valid", "Citations are valid, traceable, and appropriate to the claims they support."),
    ("knowledge_preserved", "Previously represented knowledge has been preserved or revised with scientific justification."),
    ("contributions_represented", "Substantive new research contributions have been appropriately represented."),
    ("uncertainty_communicated", "Scientific uncertainty and limitations are communicated appropriately."),
    ("coherent", "The summary remains internally consistent and conceptually coherent."),
    ("unresolved_documented", "Any unresolved evaluation recommendations have been documented and do not preclude approval."),
)
SCHEMA = obj({"criteria": arr(obj({"criterion": enum(*(c for c, _ in CRITERIA)), "passes": enum("yes", "no"),
                                   "evidence": STR}))})
SYSTEM = ("You perform the final scientific validation of a research summary version before it can become the "
          "canonical mechanistic interpretability summary. Assess EACH of the seven criteria separately against the "
          "evidence provided (evaluation report, recommendation dispositions, comparisons, verification results). "
          "Check the whole target for regressions, not only whether recommendations were addressed. A criterion "
          "passes only if the evidence shows it is met. " + SCIENTIFIC_STANDARDS)


def run(repo: Repo, state: State, llm: LLM, n: int) -> dict:
    v = state.version(n)
    refined = repo.candidate_file(n, refined=True)
    target = refined if refined.exists() else repo.candidate_file(n)            # T6.1
    target_rel = f"summary/{target.name}"
    text = repo.read(target)
    original = repo.read(repo.candidate_file(n))
    baseline = v.get("baseline")
    previous = repo.read(repo.root / baseline["file"]) if baseline else None

    checks: dict = {"target": target_rel}
    if target == refined:
        checks["vs_original"] = R3.run(original, text, llm, f"v{n}", f"v{n}b")
        if previous is not None:
            checks["vs_previous"] = R3.run(previous, text, llm, f"approved v{baseline['number']}", f"v{n}b")
        changed = {normalize(c["new"]) for c in checks["vs_original"]["changes"] if c["new"] and c["kind"] != "moved"}
        checks["verification"] = R2.run(repo, state, llm, text, claim_filter=changed)
    else:
        checks["verification"] = R2.run(repo, state, None, text, claim_filter=set())  # citations only; claims were verified by W4

    gates = hard_gates(v, text, checks)
    evidence = (f"TARGET ({target_rel}):\n{source('target', text)}\n\n"
                f"EVALUATION REPORT WITH DISPOSITIONS:\n{source('evaluation', repo.read(repo.evaluation_file(n)))}\n\n"
                + "".join(f"{k.upper()}:\n{source(k, R3.render(checks[k]))}\n\n" for k in ("vs_original", "vs_previous") if k in checks)
                + f"VERIFICATION OF THE TARGET:\n{source('verification', R2.render(checks['verification']))}\n\n"
                + f"DETERMINISTIC GATES:\n{source('gates', json.dumps(gates, ensure_ascii=False))}")
    judged = {c["criterion"]: c for c in llm.json("w6_validate", SYSTEM, evidence, SCHEMA, effort="high")["criteria"]}
    results = []
    for key, desc in CRITERIA:                                                  # T6.2
        j = judged.get(key, {"passes": "no", "evidence": "not assessed"})
        gate = gates.get(key)
        ok = j["passes"] == "yes" and not gate
        results.append({"criterion": key, "description": desc, "passes": ok,
                        "evidence": j["evidence"] + (f" [Gate failed: {gate}]" if gate else "")})
    passed = all(r["passes"] for r in results)

    _append(repo, n, target_rel, checks, results, passed)                       # T6.3
    if passed:
        repo.write(repo.canonical, text)                                        # T6.4
        for pid in v["input_papers"]:                                           # T6.5
            state.set_integration(pid, "integrated", n)
        state.set_version_status(n, "approved", approved_file=target_rel, validation=results)   # T6.6
    else:
        state.set_version_status(n, "rejected", stage="validation", validation=results)        # T6.7
    state.save()
    return {"approved": passed, "target": target_rel, "criteria": results}


def hard_gates(v: dict, text: str, checks: dict) -> dict:
    """Deterministic failures that no judgment can override."""
    g: dict[str, str] = {}
    ver = checks["verification"]
    if ver["dangling"]:
        g["citations_valid"] = f"{len(ver['dangling'])} citation(s) do not resolve to accepted corpus papers"
    if ver["claim_findings"] or ver["uncited"]:
        g["inaccuracies_resolved"] = (f"{len(ver['claim_findings'])} changed claim(s) not supported by their source; "
                                      f"{len(ver['uncited'])} uncited empirical claim(s)")
    cited = {c.paper_id for c in parse_citations(text)}
    missing = [p for p in v["input_papers"] if p not in cited]
    if missing:
        g["contributions_represented"] = f"input papers never cited: {missing}"
    recs, disp = v.get("recommendations") or [], {d["id"] for d in v.get("dispositions") or []}
    undisposed = [r["id"] for r in recs if r["id"] not in disp]
    if undisposed:
        g["unresolved_documented"] = f"recommendations without a recorded disposition: {undisposed}"
    return g


def _append(repo: Repo, n: int, target_rel: str, checks: dict, results: list[dict], passed: bool) -> None:
    L = ["", "## Final validation (W6)", "", f"_Validated {now()}. Target: `{target_rel}`._", ""]
    for k, title in (("vs_original", "Refined vs original candidate"), ("vs_previous", "Refined vs previous approved")):
        if k in checks:
            L += [f"### {title}", "", R3.render(checks[k]), ""]
    L += ["### Verification of the target", "", R2.render(checks["verification"]), "",
          "### §9.1 criteria", "", "| Criterion | Result | Evidence |", "|---|---|---|"]
    L += [f"| {r['description']} | {'pass' if r['passes'] else 'FAIL'} | {r['evidence'].replace('|', '/')} |" for r in results]
    L += ["", f"**Outcome: {'approved — promoted to `summary/research_summary.md`' if passed else 'not approved — the previous canonical summary (if any) remains canonical'}.**"]
    path = repo.evaluation_file(n)
    repo.write(path, repo.read(path).rstrip("\n") + "\n" + "\n".join(L) + "\n")
