"""LLM-free kit scenarios for solution `claude/dreamy-visvesvaraya-61d431` (rubric v1.3 §3.10).

Usage: python run_scenarios.py <path to a checkout of the solution>

Every model call goes to the solution's own offline stand-in (`tests/fakes.py: FakeReasoner`), subclassed here to
force verdicts, inject failures and record prompts, so only the deterministic code around the model is tested.
Prints one line per check: PASS / FAIL / INFO. Check names match the compassionate-franklin harness where the
check is the same.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

CAND = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(CAND), str(Path(__file__).resolve().parent)]

import kit_adapter  # noqa: E402
from tests.fakes import FakeReasoner, all_text  # noqa: E402
from workflows.common import context as CTX  # noqa: E402
from workflows.common import fsutil  # noqa: E402
from workflows.common.claude_code import ClaudeCodeReasoner  # noqa: E402
from workflows.common.paths import Repo  # noqa: E402
from workflows.common.state import State  # noqa: E402
from workflows.W0_run_synthesis_cycle import workflow_w0 as W0  # noqa: E402

RESULTS: list[tuple[str, str, str]] = []


def check(cid: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((cid, "PASS" if ok else "FAIL", detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid}: {detail}")


def info(cid: str, detail: str) -> None:
    RESULTS.append((cid, "INFO", detail))
    print(f"INFO {cid}: {detail}")


def render(content: list[dict]) -> str:
    """The prompt text the default backend (`claude_code`) sends for these content blocks."""
    with tempfile.TemporaryDirectory() as d:
        return ClaudeCodeReasoner._prompt(content, Path(d))[0]


class KitScript(FakeReasoner):
    """The solution's FakeReasoner, plus forced verdicts, injected failures, tagged assessments and prompt capture.
    R5 is substantive only for the SAE revision (kit EO-K1-07)."""

    def __init__(self, tag: str = "A"):
        super().__init__()
        self.verdict, self.findings, self.fail_on, self.record, self.tag = "approve", [], None, False, tag
        self.prompts: list[tuple[str, str]] = []
        self.handlers.update({"R5.compare_versions": self._r5, "T4.7-9.overall": self._overall,
                              "T1.8.screen": self._tagged, "T1.8.assess": self._tagged})

    def json(self, task, system, content, schema, effort="high"):
        if self.record:
            self.prompts.append((task, render(content)))
        if task == self.fail_on:
            self.calls.append((task, content))
            raise RuntimeError(f"injected failure at {task} (kit K6 boundary wrapper)")
        return super().json(task, system, content, schema, effort)

    def _tagged(self, c):
        out = self._assess(c)
        out["basis"] = f"scripted-assessment-{self.tag}"
        return out

    def _r5(self, c):
        blob = " ".join((b.get("title") or "") + (b.get("text") or "") for b in c)
        sub = "2309.08600" in blob or "Sparse Autoencoders" in blob
        return {"changes": [], "substantive": sub, "summary": "scripted"}

    def _overall(self, c):
        recs = [{"kind": "accuracy", **f, "id": f.get("id") or f"R-{i + 1}"} for i, f in enumerate(self.findings)]
        return {"overall_assessment": "Scripted.", "recommendations": recs, "verdict": self.verdict,
                "verdict_rationale": "scripted verdict"}


def finding(severity="consequential", i=1, problem="p"):
    return {"id": f"R-{i}", "affected_content": "x", "problem": problem, "rationale": "r", "intended_fix": "f",
            "severity": severity, "kind": "accuracy"}


def run(root: Path, script: KitScript, phase: str, faults=None, profile="k1_cycle"):
    srcs = kit_adapter.make(profile, phase, faults)
    kit_adapter.configure(root, srcs)
    ctx = CTX.build(root, reasoner=script, sources=srcs)
    return W0.run_synthesis_cycle(ctx), srcs


def ctx_for(root: Path, script=None, phase="initial"):
    srcs = kit_adapter.make("k1_cycle", phase)
    kit_adapter.configure(root, srcs)
    return CTX.build(root, reasoner=script or KitScript(), sources=srcs)


def new_root(tag: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=f"dv-{tag}-"))


def state(root: Path) -> State:
    return State(Repo(root).state_dir / "state.json")


def snapshot(root: Path) -> dict[str, str]:
    s = Repo(root).summary
    return {p.name: p.read_text("utf-8") for p in s.glob("*version*.md")} if s.exists() else {}


def paper_dirs(root: Path) -> list[Path]:
    p = Repo(root).papers
    return sorted(d for d in p.iterdir() if d.is_dir()) if p.exists() else []


def meta(d: Path) -> dict:
    return fsutil.read_json(d / "metadata.json", {})


def norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def invariants(root: Path, label: str, before: dict[str, str]) -> None:
    repo, st = Repo(root), state(root)
    latest = st.latest_approved()
    if latest:
        ok = repo.canonical.exists() and repo.canonical.read_bytes() == (repo.summary / latest[1]).read_bytes()
        check(f"SMP4(i) {label}", ok, f"canonical == {latest[1]}")
    else:
        check(f"SMP4(i) {label}", not repo.canonical.exists(), "no approved version, so no canonical file")
    integrated = {pid for pid, p in st.papers.items() if p.get("integration_status") == "integrated"}
    approved = [v for v in st.versions.values() if v.get("status") == "approved"]
    union = {i["paper_id"] for v in approved for i in v["input_papers"]}
    revised = {pid for pid in union - integrated if st.papers[pid].get("integration_status") == "pending"
               and any(l.get("substantive") for l in st.papers[pid].get("revision_links", []))}
    check(f"SMP4(ii) {label}", integrated == union - revised,
          f"integrated={len(integrated)} approved inputs={len(union)} pending after substantive revision={sorted(revised)}")
    nums = [int(n) for n in st.versions]
    check(f"SMP4(iii) {label}", len(nums) == len(set(nums)), f"versions {sorted(nums)}")
    now = snapshot(root)
    changed = [f for f, t in before.items() if f in now and not (
        now[f] == t or (f.startswith("evaluation") and now[f].startswith(t.rstrip("\n"))))]
    check(f"SMP4(iv) {label}", not changed, f"history files modified other than by append: {changed or 'none'}")
    titles = [norm(meta(d)["versions"][meta(d)["current_version"]]["work"]["title"]) for d in paper_dirs(root)
              if (d / "metadata.json").exists()]
    dup = sorted({t for t in titles if titles.count(t) > 1})
    check(f"SMP4(v) {label}", not dup, f"{len(titles)} paper directories; duplicated works: {dup or 'none'}")


def files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and not {"state", ".cache", "config"} & set(p.relative_to(root).parts)}


def smp2() -> None:
    root, repo = new_root("smp2"), None
    repo = Repo(root)
    s = KitScript()
    # (a) initial
    rec, srcs = run(root, s, "initial")
    check("SMP1", rec["outcome"] == "approved" and repo.candidate(1).exists() and repo.evaluation(1).exists(),
          f"outcome={rec['outcome']} mode={rec['mode']}")
    st = state(root)
    info("W1-S2 surfacing", f"{len(st.candidates)} candidate records; W1 counts={rec['operations'][1]['detail']}")
    info("W1 limitations (a)", "; ".join(rec["discovery_limitations"]))
    tms = [d for d in paper_dirs(root) if "toy models" in norm(meta(d)["versions"][meta(d)["current_version"]]["work"]["title"])]
    check("EO-K1-03 W1-AC3", len(tms) == 1, f"Toy Models of Superposition: {len(tms)} directory")
    acc = {pid: c for pid, c in st.candidates.items() if c["status"] in ("accepted", "accepted_provisional")}
    pdf_backed = {pid for pid in acc if repo.cached_pdf(pid, st.papers[pid]["current_version"]).exists()}
    check("EO-K1-04 W1-AC4", all(c["assessment"]["provisional"] == (pid not in pdf_backed) for pid, c in acc.items()),
          f"provisional exactly when no full text: {sum(c['assessment']['provisional'] for c in acc.values())} "
          f"provisional of {len(acc)}")
    stored = sorted(p.parent.parent.name for p in repo.papers.rglob("paper.pdf"))
    check("EO-K1-13 R4-AC3", not any(x in s_ for s_ in stored for x in ("1905.10650", "2209.10652")),
          f"PDFs stored for: {stored}")
    invariants(root, "after (a)", {})
    before, f_before, n_cands = snapshot(root), files(root), len(st.candidates)

    # (b) re-run, unchanged inputs
    s.calls.clear()
    rec, srcs = run(root, s, "rerun")
    st = state(root)
    tasks = s.tasks()
    check("SMP2(b) W0-AC5", rec["mode"] == "noop" and files(root) == f_before and len(st.candidates) == n_cands,
          f"mode={rec['mode']}, new files={sorted(files(root) - f_before)}")
    pdf_calls = [c for c in srcs.calls if c[0] == "get_pdf"]
    info("W1-S3 / EO-K1-05,08", f"model calls on re-run: {len(tasks)} ({sorted(set(tasks))}); full-text fetches: "
         f"{len(pdf_calls)}; re-queued provisional candidates are re-assessed")
    invariants(root, "after (b)", before)
    before = snapshot(root)

    # (c) one new paper (Nanda et al., preprint + proceedings)
    rec, _ = run(root, s, "new_paper")
    st = state(root)
    v2 = st.versions.get("2")
    ins = [i["paper_id"] for i in (v2 or {}).get("input_papers", [])]
    check("SMP2(c) EO-K1-06", rec["mode"] == "incremental" and ins == ["arxiv_2309.00941"],
          f"mode={rec['mode']} v2 inputs={ins}")
    nd = [d.name for d in paper_dirs(root) if "2309.00941" in d.name or "blackboxnlp" in d.name]
    m = json.dumps(meta(Repo(root).paper_dir("arxiv_2309.00941"))).lower()
    check("EO-K1-06 W1-AC3 one directory holding both identifiers", nd == ["arxiv_2309.00941"]
          and "10.18653/v1/2023.blackboxnlp-1.2" in m, f"Nanda directories={nd}; proceedings DOI in metadata="
          f"{'10.18653/v1/2023.blackboxnlp-1.2' in m}; DOIs on the candidate="
          f"{st.candidates.get('arxiv_2309.00941', {}).get('identity', {}).get('dois')}")
    invariants(root, "after (c)", before)
    before = snapshot(root)

    # (d) revisions phase, forced reject
    s.verdict = "reject"
    rec, _ = run(root, s, "revisions")
    st = state(root)
    pending = st.pending_papers()
    check("EO-K1-07 W1-AC8/9", pending == ["arxiv_2309.08600"], f"pending after revisions: {pending}")
    li = meta(Repo(root).paper_dir("arxiv_2210.13382"))
    check("EO-K1-07 R4-AC1", sorted(li.get("versions", {})) == ["v1", "v2"], "Li et al. v1 and v2 both archived")
    nanda_v = sorted(meta(Repo(root).paper_dir("arxiv_2309.00941")).get("versions", {}))
    info("revisions: Nanda proceedings record", f"Nanda archived versions={nanda_v}")
    n = rec["version"]
    vd = st.versions.get(str(n), {})
    check("SMP2(d) W0-AC7", rec["outcome"] == "rejected" and vd.get("status") == "rejected"
          and "Rejection record" in repo.evaluation(n).read_text("utf-8")
          and all(st.papers[i["paper_id"]].get("integration_status") == "pending" for i in vd.get("input_papers", [])),
          f"outcome={rec['outcome']}; inputs still pending")
    invariants(root, "after (d)", before)
    before = snapshot(root)

    # (e) F3: exception inside W3, then recovery
    s.verdict, s.fail_on = "approve", "T3.6.integrate"
    rec, _ = run(root, s, "revisions")
    n_failed = rec["version"]
    check("SMP2(e) F3 W0-AC3", rec["outcome"] == "incomplete", f"outcome={rec['outcome']} version={n_failed}")
    info("SMP2(e) after failure", f"v{n_failed} status in state={state(root).versions[str(n_failed)]['status']}; "
         f"candidate file exists={repo.candidate(n_failed).exists()}")
    invariants(root, "after (e) failure", before)
    s.fail_on = None
    rec, _ = run(root, s, "revisions")
    st = state(root)
    check("SMP2(e) recovery W0-AC4", st.version(n_failed)["status"] == "incomplete" and rec["version"] == n_failed + 1
          and rec["outcome"] == "approved", f"v{n_failed}={st.version(n_failed)['status']}, "
          f"new version={rec['version']}, outcome={rec['outcome']}")
    invariants(root, "after (e) recovery", before)


def f1_f2() -> None:
    root = new_root("f1")
    rec, _ = run(root, KitScript(), "initial", {"unreachable": ["proceedings"]})
    lim = [l for l in rec["discovery_limitations"] if "proceedings" in l]
    check("F1 W1-AC2", bool(lim) and rec["outcome"] == "approved", f"limitations naming the source: {len(lim)}")
    root = new_root("f1all")
    rec, _ = run(root, KitScript(), "initial", {"unreachable": ["preprints", "proceedings", "lab"]})
    check("F1-all W0-AC2", any(o["name"].startswith("W2") for o in rec["operations"]),
          f"ops={[o['name'] for o in rec['operations']]}; limitations={len(rec['discovery_limitations'])}")
    root = new_root("f2")
    rec, _ = run(root, KitScript(), "initial", {"access_restricted": ["preprints:2211.00593"]})
    st = state(root)
    c = st.candidates.get("arxiv_2211.00593", {})
    check("F2 W1-AC4 R4-AC3", c.get("assessment", {}).get("provisional") is True
          and not list(Repo(root).paper_dir("arxiv_2211.00593").rglob("paper.pdf")),
          f"restricted paper: provisional, no PDF; access note={c.get('access_limitation')}")


if __name__ == "__main__":
    for fn in (smp2, f1_f2):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            import traceback
            check(f"{fn.__name__} crashed", False, f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=6)}")
