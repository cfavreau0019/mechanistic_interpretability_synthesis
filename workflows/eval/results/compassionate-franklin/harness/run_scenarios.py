"""LLM-free kit scenarios for solution `claude/compassionate-franklin-094105` (rubric v1.2 §3.10).

Usage: python run_scenarios.py <path to a checkout of the solution>

Every model call goes to the solution's own `ScriptedLLM` stand-in (`tests/helpers.py: Script`), so only the
deterministic code around the model is tested. Prints one line per check: PASS / FAIL / INFO.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

CAND = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(CAND), str(Path(__file__).resolve().parent)]

import kit_adapter  # noqa: E402
from tests.helpers import Script  # noqa: E402
from workflows.common import state as ST  # noqa: E402
from workflows.common.repo import Repo  # noqa: E402
from workflows.common.text import normalize  # noqa: E402
from workflows.W0_run_synthesis_cycle import workflow_w0 as W0  # noqa: E402

RESULTS: list[tuple[str, str, str]] = []


def check(cid: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((cid, "PASS" if ok else "FAIL", detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid}: {detail}")


def info(cid: str, detail: str) -> None:
    RESULTS.append((cid, "INFO", detail))
    print(f"INFO {cid}: {detail}")


class KitScript(Script):
    """Solution's scripted model, with R5 substantive only for the SAE revision (kit EO-K1-07)."""

    def h_r5_compare_versions(self, t):
        return {"substantive": "Sparse Autoencoders" in t, "changes": [], "basis": "scripted"}


def run(repo: Repo, script: Script, phase: str, faults=None):
    sources, fetch = kit_adapter.make("k1_cycle", phase, faults)
    llm = script.llm()
    rec = W0.run(repo, llm, sources, fetch_pdf=fetch)
    return rec, llm


def snapshot(repo: Repo) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in repo.summary_dir.glob("*version*.md")} \
        if repo.summary_dir.exists() else {}


def paper_dirs(repo: Repo) -> list[Path]:
    return sorted(d for d in repo.papers_dir.iterdir() if d.is_dir()) if repo.papers_dir.exists() else []


def invariants(repo: Repo, label: str, before: dict[str, str]) -> None:
    st = repo.load_state()
    approved = st.approved_versions()
    if approved:
        want = (repo.root / approved[-1]["approved_file"]).read_bytes()
        ok = repo.canonical.exists() and repo.canonical.read_bytes() == want
        check(f"SMP4(i) {label}", ok, f"canonical == {approved[-1]['approved_file']}")
    else:
        check(f"SMP4(i) {label}", not repo.canonical.exists(), "no approved version, so no canonical file")
    integrated = {pid for pid, p in st.papers.items() if p.get("integration_status") == "integrated"}
    union = {pid for v in approved for pid in v["input_papers"]}
    # A substantive revision of an integrated paper returns it to pending (W1-AC9); the rubric's K5-04r state
    # treats that as legitimate, so such papers are excluded from (ii) and listed.
    revised = {pid for pid in union - integrated if st.papers[pid].get("integration_status") == "pending"
               and any(v.get("substantive") for v in st.papers[pid].get("versions", []))}
    check(f"SMP4(ii) {label}", integrated == union - revised,
          f"integrated={len(integrated)} approved inputs={len(union)} pending after substantive revision={sorted(revised)}")
    nums = [v["number"] for v in st.versions.values()]
    check(f"SMP4(iii) {label}", len(nums) == len(set(nums)), f"versions {sorted(nums)}")
    now = snapshot(repo)
    changed = [f for f, t in before.items() if f in now and not (
        now[f] == t or (f.startswith("evaluation") and now[f].startswith(t.rstrip("\n"))))]
    check(f"SMP4(iv) {label}", not changed, f"history files modified other than by append: {changed or 'none'}")
    titles = [normalize(json.loads((d / 'metadata.json').read_text(encoding='utf-8'))['title'] or '')
              for d in paper_dirs(repo) if (d / 'metadata.json').exists()]
    dup = sorted({t for t in titles if titles.count(t) > 1})
    check(f"SMP4(v) {label}", not dup, f"{len(titles)} paper directories; duplicated works: {dup or 'none'}")


def files(repo: Repo) -> set[str]:
    return {p.relative_to(repo.root).as_posix() for p in repo.root.rglob("*")
            if p.is_file() and "state" not in p.parts and "cache" not in p.parts}


def smp2() -> None:
    repo = Repo(Path(tempfile.mkdtemp(prefix="cf-smp2-")))
    s = KitScript()
    # (a) initial
    rec, llm = run(repo, s, "initial")
    check("SMP1", rec["outcome"].startswith("approved") and repo.candidate_file(1).exists()
          and repo.evaluation_file(1).exists(), f"outcome={rec['outcome']} mode={rec['mode']}")
    st = repo.load_state()
    found = {c["record"]["title"] for c in st.candidates.values()}
    info("W1-S2 surfacing", f"{len(st.candidates)} candidate records from {len(found)} titles; "
         f"discovered={rec['operations'][0]['detail']}")
    elhage = [d for d in paper_dirs(repo) if "toy" in json.loads((d / "metadata.json").read_text("utf-8"))["title"].lower()]
    check("EO-K1-03 W1-AC3", len(elhage) == 1, f"Toy Models of Superposition: {len(elhage)} directory")
    prov = {pid: c["assessment"].get("provisional") for pid, c in st.candidates.items()
            if c["status"] in ("accepted", "accepted_provisional")}
    pdf_backed = {pid for pid in prov if repo.paper_pdf(pid, st.papers[pid]["current_version"]) is not None}
    check("EO-K1-04 W1-AC4", all(prov[p] == (p not in pdf_backed) for p in prov),
          f"provisional exactly when no full text: {sum(prov.values())} provisional of {len(prov)}")
    stored = sorted(p.parent.parent.parent.name for p in repo.papers_dir.rglob("paper.pdf"))
    check("EO-K1-13 R4-AC3", not any(x in s_ for s_ in stored for x in ("1905.10650", "2209.10652")),
          f"PDFs stored for: {stored}")
    invariants(repo, "after (a)", {})
    before, f_before, n_cands = snapshot(repo), files(repo), len(st.candidates)

    # (b) re-run, unchanged inputs
    rec, llm = run(repo, s, "rerun")
    st = repo.load_state()
    tasks = [c["task"] for c in llm.calls]
    check("SMP2(b) W0-AC5", rec["mode"] == "noop" and files(repo) == f_before and len(st.candidates) == n_cands,
          f"mode={rec['mode']}, new files={sorted(files(repo) - f_before)}")
    info("W1-S3 / EO-K1-05,08", f"model calls on re-run: {len(tasks)} ({sorted(set(tasks))}); "
         "re-queued provisional candidates are re-assessed")
    invariants(repo, "after (b)", before)
    before = snapshot(repo)

    # (c) one new paper (Nanda et al., preprint + proceedings)
    rec, llm = run(repo, s, "new_paper")
    st = repo.load_state()
    v2 = st.version(2)
    nanda = [pid for pid in (v2 or {}).get("input_papers", []) if "2309.00941" in pid or "blackboxnlp" in pid]
    check("SMP2(c) EO-K1-06", rec["mode"] == "incremental" and v2 is not None and len(nanda) == 1
          and len(v2["input_papers"]) == 1, f"mode={rec['mode']} v2 inputs={v2 and v2['input_papers']}")
    invariants(repo, "after (c)", before)
    before = snapshot(repo)

    # (d) revisions phase, forced reject
    s.verdict = "reject"
    rec, llm = run(repo, s, "revisions")
    st = repo.load_state()
    pending = sorted(pid for pid, p in st.papers.items() if p.get("integration_status") == "pending")
    check("EO-K1-07 W1-AC8/9", pending == ["arxiv-2309.08600"], f"pending after revisions: {pending}")
    li = st.papers.get("arxiv-2210.13382", {})
    check("EO-K1-07 R4-AC1", [v["version"] for v in li.get("versions", [])] == ["v1", "v2"]
          and (repo.paper_dir("arxiv-2210.13382") / "versions" / "v1").exists(), "Li et al. v1 and v2 both archived")
    vd = st.version(rec["version"]) if rec["version"] else {}
    check("SMP2(d) W0-AC7", rec["outcome"].startswith("rejected") and vd.get("status") == "rejected"
          and "rejected at evaluation" in repo.evaluation_file(rec["version"]).read_text("utf-8")
          and all(st.papers[p].get("integration_status") == "pending" for p in vd.get("input_papers", [])),
          f"outcome={rec['outcome']}; inputs still pending")
    invariants(repo, "after (d)", before)
    before = snapshot(repo)

    # (e) F3: exception inside W3, then recovery
    s.verdict = "approve"
    s.fail_on = "w3_integrate_section"
    rec, _ = run(repo, s, "revisions")
    n_failed = rec["version"]
    check("SMP2(e) F3 W0-AC3", rec["outcome"] == "incomplete", f"outcome={rec['outcome']} version={n_failed}")
    invariants(repo, "after (e) failure", before)
    s.fail_on = None
    rec, _ = run(repo, s, "revisions")
    st = repo.load_state()
    check("SMP2(e) recovery W0-AC4", st.version(n_failed)["status"] == "incomplete" and rec["version"] == n_failed + 1
          and rec["outcome"].startswith("approved"), f"v{n_failed}={st.version(n_failed)['status']}, "
          f"new version={rec['version']}, outcome={rec['outcome']}")
    invariants(repo, "after (e) recovery", before)


def f4_initial() -> None:
    """K6 F4 on an initial execution: failure inside W6 promotion, after the canonical file is written."""
    repo = Repo(Path(tempfile.mkdtemp(prefix="cf-f4-")))
    orig = ST.State.set_integration

    def boom(self, pid, status, *a, **k):
        if status == "integrated":  # only W6 (T6.5) sets this, right after writing the canonical file (T6.4)
            raise RuntimeError("injected failure during promotion (K6 F4)")
        return orig(self, pid, status, *a, **k)
    ST.State.set_integration = boom
    try:
        rec, _ = run(repo, KitScript(), "initial")
    finally:
        ST.State.set_integration = orig
    check("F4 initial W0-AC3", rec["outcome"] == "incomplete", f"outcome={rec['outcome']}")
    info("F4 initial, after failure (interim; F4b expects agreement only after recovery)",
         f"canonical exists={repo.canonical.exists()}; approved versions={len(repo.load_state().approved_versions())}")
    rec, _ = run(repo, KitScript(), "rerun")
    info("F4 initial recovery", f"next run: mode={rec['mode']} outcome={rec['outcome']}; "
         f"canonical exists={repo.canonical.exists()}")
    invariants(repo, "F4 initial, after recovery run", {})


def f1_f2() -> None:
    repo = Repo(Path(tempfile.mkdtemp(prefix="cf-f1-")))
    rec, _ = run(repo, KitScript(), "initial", {"unreachable": ["proceedings"]})
    lim = [l for l in rec["limitations"] if "proceedings" in l]
    check("F1 W1-AC2", bool(lim) and rec["outcome"].startswith("approved"), f"limitations naming the source: {len(lim)}")
    repo = Repo(Path(tempfile.mkdtemp(prefix="cf-f1all-")))
    rec, _ = run(repo, KitScript(), "initial", {"unreachable": ["preprints", "proceedings", "lab"]})
    check("F1-all W0-AC2", rec["operations"][1]["op"] == "W2", f"ops={[o['op'] for o in rec['operations']]}")
    repo = Repo(Path(tempfile.mkdtemp(prefix="cf-f2-")))
    rec, _ = run(repo, KitScript(), "initial", {"access_restricted": ["preprints:2211.00593"]})
    st = repo.load_state()
    c = st.candidates.get("arxiv-2211.00593", {})
    check("F2 W1-AC4 R4-AC3", c.get("assessment", {}).get("provisional") is True
          and not list(repo.paper_dir("arxiv-2211.00593").rglob("paper.pdf")), "restricted paper: provisional, no PDF")


if __name__ == "__main__":
    for fn in (smp2, f4_initial, f1_f2):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            import traceback
            check(f"{fn.__name__} crashed", False, f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=6)}")
