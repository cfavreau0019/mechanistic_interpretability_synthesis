"""W5_refine_candidate: triage recommendations, write version<N>b if any are implemented, record dispositions."""
from __future__ import annotations

import json

from workflows.common.llm import LLM, SCIENTIFIC_STANDARDS, STR, arr, enum, obj, source
from workflows.common.repo import Repo
from workflows.common.state import State, now

TRIAGE_SCHEMA = obj({"dispositions": arr(obj({
    "id": STR, "disposition": enum("implement", "reject", "defer", "infeasible"),
    "rationale": STR, "implications_for_approval": STR}))})
APPLY_SCHEMA = obj({"markdown": STR, "applied": arr(obj({"id": STR, "where": STR, "what": STR}))})

TRIAGE_SYSTEM = (
    "You triage an evaluator's recommendations for a candidate mechanistic interpretability research summary "
    "against the scientific evidence (paper abstracts and the evaluation's verification against full texts). "
    "implement: justified and feasible now; reject: conflicts with the evidence or would make the summary worse "
    "(explain with evidence); defer: valid but better handled in a later cycle; infeasible: cannot be done with "
    "the available material. Do not implement recommendations uncritically. implications_for_approval: for any "
    "non-implemented consequential recommendation, whether it should preclude approval and why ('' otherwise). "
    + SCIENTIFIC_STANDARDS
)
APPLY_SYSTEM = (
    "You revise a candidate research summary by implementing ONLY the listed recommendations. Substantial "
    "restructuring (moving, merging, splitting or renaming sections) is allowed where a recommendation calls for "
    "it; relocate related content consistently and keep cross-references valid. Leave every passage that no "
    "recommendation targets unchanged. Keep all citations in the form [@paper_id] or [@paper_id, locator] and "
    "never introduce a paper_id that is not already cited in the document or named in a recommendation. Return the "
    "complete revised document and, for each recommendation id, where and what you changed. "
    + SCIENTIFIC_STANDARDS
)


def run(repo: Repo, state: State, llm: LLM, n: int) -> dict:
    v = state.version(n)
    recs: list[dict] = v["recommendations"]
    candidate = repo.read(repo.candidate_file(n))
    evaluation = repo.read(repo.evaluation_file(n))
    abstracts = "\n\n".join(source(pid, _abstract(repo, pid)) for pid in v["input_papers"])

    brief = (f"RECOMMENDATIONS:\n{source('recommendations', json.dumps(recs, ensure_ascii=False))}\n\n"
             f"EVALUATION REPORT:\n{source('evaluation', evaluation)}\n\nLITERATURE:\n{abstracts}\n\n"
             f"CANDIDATE:\n{source('candidate', candidate)}")
    triage = {d["id"]: d for d in llm.json("w5_triage", TRIAGE_SYSTEM, brief, TRIAGE_SCHEMA)["dispositions"]}  # T5.1
    dispositions = []
    for r in recs:
        d = triage.get(r["id"]) or {"disposition": "defer", "rationale": "not triaged (missing from triage output)",
                                    "implications_for_approval": "unknown: triage incomplete"}
        dispositions.append({"id": r["id"], "severity": r["severity"], **{k: d[k] for k in
                             ("disposition", "rationale", "implications_for_approval")}})

    to_apply = [r for r, d in zip(recs, dispositions) if d["disposition"] == "implement"]
    refined_written = False
    if to_apply:                                                                # T5.2
        out = llm.json("w5_apply", APPLY_SYSTEM,
                       f"RECOMMENDATIONS TO IMPLEMENT:\n{source('recs', json.dumps(to_apply, ensure_ascii=False))}\n\n"
                       f"LITERATURE:\n{abstracts}\n\nCANDIDATE (version {n}):\n{source('candidate', candidate)}",
                       APPLY_SCHEMA, effort="high", max_tokens=128000)
        applied = {a["id"]: a for a in out["applied"]}
        for d in dispositions:
            if d["disposition"] == "implement":
                if d["id"] in applied:
                    d["applied"] = f"{applied[d['id']]['where']}: {applied[d['id']]['what']}"
                else:
                    d.update(disposition="infeasible", rationale=d["rationale"] + " [Not applied by the revision.]")
        if any(d["disposition"] == "implement" for d in dispositions):
            repo.write(repo.candidate_file(n, refined=True), out["markdown"])  # T5.3
            refined_written = True

    _append_dispositions(repo, n, dispositions, refined_written, v.get("verdict"))  # T5.4
    files = {**v.get("files", {})}
    if refined_written:
        files["refined"] = f"summary/{repo.candidate_file(n, refined=True).name}"
        state.set_version_status(n, "refined", files=files, dispositions=dispositions,
                                 refined_after_reject=v.get("verdict") == "reject")
    else:
        v["dispositions"] = dispositions
        state.event("dispositions_recorded", version=n, refined=False)
    return {"refined": refined_written, "dispositions": dispositions}


def _abstract(repo: Repo, pid: str) -> str:
    p = repo.paper_dir(pid) / "metadata.json"
    m = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return f"{m.get('title')}\n{m.get('abstract') or '(no abstract)'}"


def _append_dispositions(repo: Repo, n: int, dispositions: list[dict], refined: bool, verdict: str | None) -> None:
    L = ["", "## Refinement dispositions (W5)", "",
         f"_Recorded {now()}. " + (f"Refined candidate written to `summary/research_summary_version{n}b.md`."
                                    if refined else "No recommendation was implemented, so no refined version was created.")
         + "_", ""]
    if verdict == "reject" and refined:
        L += ["_The evaluation verdict was `reject`; under the workflow sketch (T0.8) this refinement is not validated "
              "and cannot be approved. See forums/workflow_sketch_v2_inconsistencies.md, issue I1._", ""]
    L += ["| Recommendation | Severity | Disposition | Rationale | Implications for approval | Change made |",
          "|---|---|---|---|---|---|"]
    L += [f"| {d['id']} | {d['severity']} | {d['disposition']} | {_c(d['rationale'])} | "
          f"{_c(d['implications_for_approval'])} | {_c(d.get('applied', ''))} |" for d in dispositions]
    path = repo.evaluation_file(n)
    repo.write(path, repo.read(path).rstrip("\n") + "\n" + "\n".join(L) + "\n")


def _c(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ")
