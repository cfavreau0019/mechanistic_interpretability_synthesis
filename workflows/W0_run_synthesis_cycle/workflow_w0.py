"""W0_run_synthesis_cycle: one execution of the research synthesis lifecycle.

Usage:  python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo .
LLM access: by default through the Claude Code CLI (sign in once with `claude auth login`);
with --backend api, through the Anthropic API (`ant auth login`, or set ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import argparse
import traceback
from pathlib import Path

from workflows.common.llm import LLM
from workflows.common.repo import Repo
from workflows.common.state import IN_PROGRESS_VERSION_STATUSES, State, now
from workflows.W1_discover_assess_ingest import workflow_w1 as W1
from workflows.W2_establish_synthesis_baseline import workflow_w2 as W2
from workflows.W3_synthesize_candidate import workflow_w3 as W3
from workflows.W4_evaluate_candidate import workflow_w4 as W4
from workflows.W5_refine_candidate import workflow_w5 as W5
from workflows.W6_validate_and_finalize import workflow_w6 as W6


def run(repo: Repo, llm: LLM, sources: dict, w1_config: W1.Config | None = None, fetch_pdf=None) -> dict:
    state = repo.load_state()                                                   # T0.1
    run_rec = state.open_run()
    state.save()
    try:
        reconcile(repo, state)                                                  # T0.2
        try:                                                                    # T0.3 (non-fatal)
            stats = W1.run(repo, state, llm, sources, w1_config, **({"fetch_pdf": fetch_pdf} if fetch_pdf else {}))
            state.record_operation("W1", "ok", str(stats))
        except Exception as e:  # noqa: BLE001 - any W1 failure is recorded and the cycle continues
            state.record_operation("W1", "failed", f"{type(e).__name__}: {e}")
            state.record_limitation(f"Discovery/ingestion failed this run: {e}")
        state.save()

        b = W2.run(repo, state)                                                 # T0.4
        run_rec.update(mode=b.mode, version=b.n)
        state.record_operation("W2", "ok", f"mode={b.mode} N={b.n} inputs={len(b.input_set)} "
                               + "; ".join(b.notes))
        state.save()
        if b.mode == "noop":
            return close(state, "noop")

        W3.run(repo, state, llm, b)                                             # T0.5
        state.record_operation("W3", "ok", f"version {b.n}")
        state.save()
        ev = W4.run(repo, state, llm, b.n)                                      # T0.6
        state.record_operation("W4", "ok", f"verdict={ev['verdict']} recommendations={len(ev['recommendations'])}")
        state.save()
        if ev["recommendations"]:                                               # T0.7 (any verdict, per sketch)
            r = W5.run(repo, state, llm, b.n)
            state.record_operation("W5", "ok", f"refined={r['refined']}")
            state.save()
        if ev["verdict"] != "reject":                                           # T0.8
            res = W6.run(repo, state, llm, b.n)
            state.record_operation("W6", "ok", f"approved={res['approved']} target={res['target']}")
            return close(state, f"approved:{res['target']}" if res["approved"] else f"not_approved:v{b.n}")
        record_rejection(repo, state, b.n)                                      # T0.9
        return close(state, f"rejected_at_evaluation:v{b.n}")
    except Exception as e:  # noqa: BLE001 - single exit (T0.10)
        state.record_operation("unhandled", "failed", f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=5)}")
        n = run_rec.get("version")
        v = state.version(n) if n else None
        if v and v.get("status") in IN_PROGRESS_VERSION_STATUSES:
            state.set_version_status(n, "incomplete", failed_in=run_rec["run_id"])
        return close(state, "incomplete")


def reconcile(repo: Repo, state: State) -> None:
    """T0.2: versions left in progress by an interrupted run become `incomplete`; files stay as history and
    their input papers stay pending (they were never marked integrated)."""
    for v in list(state.versions.values()):
        if v.get("status") in IN_PROGRESS_VERSION_STATUSES and v.get("run_id") != state.run["run_id"]:
            state.set_version_status(v["number"], "incomplete", interrupted_in=v.get("run_id"))


def record_rejection(repo: Repo, state: State, n: int) -> None:
    state.set_version_status(n, "rejected", stage="evaluation")
    path = repo.evaluation_file(n)
    repo.write(path, repo.read(path).rstrip("\n") + "\n\n## Outcome\n\n"
               f"_Recorded {now()}._ The candidate was **rejected at evaluation** and was not validated or "
               "promoted. The previous canonical summary (if any) remains canonical, and the input papers remain "
               "pending integration.\n")


def close(state: State, outcome: str) -> dict:                                  # T0.10
    state.run.update(outcome=outcome, ended=now())
    state.save()
    return state.run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".", type=Path)
    ap.add_argument("--backend", choices=("claude-code", "api"), default="claude-code",
                    help="claude-code: run Claude through the Claude Code CLI and its signed-in plan; "
                         "api: call the Anthropic API (needs API credentials)")
    ap.add_argument("--model", default=None, help="model id (default: workflows.common.llm.MODEL)")
    ap.add_argument("--per-query", type=int, default=None,
                    help="results per source and query; use a small number (e.g. 3) for a first run")
    args = ap.parse_args()
    from workflows.common import llm as L
    from workflows.common.sources import ArxivSource, SemanticScholarSource
    from workflows.W1_discover_assess_ingest.workflow_w1 import Config
    backend = L.ClaudeCodeLLM if args.backend == "claude-code" else L.ClaudeLLM
    model = backend(args.model or L.MODEL)
    cfg = Config()
    if args.per_query is not None:
        cfg.per_query = cfg.influential_per_query = args.per_query
        cfg.expand_papers = min(cfg.expand_papers, args.per_query)
        cfg.expand_per_paper = min(cfg.expand_per_paper, args.per_query)
    result = run(Repo(args.repo), model, {"arxiv": ArxivSource(), "semantic_scholar": SemanticScholarSource()},
                 w1_config=cfg)
    print(f"run {result['run_id']}: mode={result['mode']} outcome={result['outcome']}")
    for op in result["operations"]:
        print(f"  {op['op']}: {op['outcome']} {op['detail'][:200]}")


if __name__ == "__main__":
    main()
