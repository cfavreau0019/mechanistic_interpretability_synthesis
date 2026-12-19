"""W0_run_synthesis_cycle: one execution of the research synthesis lifecycle (spec §4, §10).

Usage:  python -m workflows.W0_run_synthesis_cycle.workflow_w0 --repo <path>
"""
from __future__ import annotations

import argparse
import json
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ..common import context as context_mod
from ..common import fsutil
from ..common.context import Ctx
from ..common.state import IN_PROGRESS, RunLock, now


@dataclass
class Workflows:
    """The subordinate workflows, injectable so the orchestration can be tested in isolation."""
    w1: Callable
    w2: Callable
    w3: Callable
    w4: Callable
    w5: Callable
    w6: Callable

    @classmethod
    def default(cls) -> "Workflows":
        from ..W1_discover_assess_ingest.workflow_w1 import discover_assess_ingest
        from ..W2_establish_synthesis_baseline.workflow_w2 import establish_synthesis_baseline
        from ..W3_synthesize_candidate.workflow_w3 import synthesize_candidate
        from ..W4_evaluate_candidate.workflow_w4 import evaluate_candidate
        from ..W5_refine_candidate.workflow_w5 import refine_candidate
        from ..W6_validate_and_finalize.workflow_w6 import validate_and_finalize
        return cls(discover_assess_ingest, establish_synthesis_baseline, synthesize_candidate, evaluate_candidate,
                   refine_candidate, validate_and_finalize)


def reconcile_incomplete_prior_operations(ctx: Ctx) -> list[int]:  # T0.2
    """Versions left draft/evaluated/refined by an earlier run are abandoned: files kept, inputs stay pending."""
    marked = []
    for n, v in ctx.state.versions.items():
        if v.get("status") in IN_PROGRESS:
            ctx.state.set_version_status(int(n), "incomplete", abandoned_from=v["status"])
            marked.append(int(n))
    return marked


def record_rejection(ctx: Ctx, n: int, evaluation: dict, refined_file: str | None) -> None:  # T0.9
    lines = ["", "## Rejection record", f"Rejected at evaluation on {now()}. The previous canonical summary "
             "remains in place (none exists on an initial execution); input papers remain pending.",
             f"Rationale: {evaluation['verdict_rationale']}"]
    if refined_file:
        lines.append(f"Note: `{refined_file}` was produced by refinement but is not validated or approved because "
                     "the verdict was reject (workflow sketch T0.7/T0.8; forum issue I1).")
    fsutil.append_text(ctx.repo.evaluation(n), "\n".join(lines) + "\n")
    ctx.state.set_version_status(n, "rejected", rejected_at="evaluation")


def run_synthesis_cycle(ctx: Ctx, wf: Workflows | None = None) -> dict:
    wf = wf or Workflows.default()
    st = ctx.state
    with RunLock(ctx.repo.state_dir / ".lock"):
        run = st.open_run()                                                         # T0.1
        st.save()
        outcome = "incomplete"
        try:
            abandoned = reconcile_incomplete_prior_operations(ctx)                  # T0.2
            st.log_op("T0.2_reconcile", "ok", f"marked incomplete: {abandoned}" if abandoned else "nothing to do")
            st.save()

            try:                                                                    # T0.3 (non-fatal)
                res = wf.w1(ctx)
                st.log_op("W1_discover_assess_ingest", "ok", json.dumps(res.get("counts", {}), sort_keys=True))
            except Exception as exc:  # noqa: BLE001 - W1 failure must not stop the cycle (§6.1)
                st.log_op("W1_discover_assess_ingest", "failed", f"{type(exc).__name__}: {exc}")
                st.add_limitation("discovery did not complete in this run; results may be partial")
            st.save()

            base = wf.w2(ctx)                                                       # T0.4
            run.update(mode=base.mode, version=base.n)
            st.log_op("W2_establish_synthesis_baseline", "ok",
                      f"mode={base.mode} N={base.n} inputs={len(base.input_set)} restored={base.restored_canonical}")
            st.save()

            if base.mode == "noop":
                outcome = "noop"
            else:
                wf.w3(ctx, base)                                                    # T0.5
                st.log_op("W3_synthesize_candidate", "ok")
                evaluation = wf.w4(ctx, base)                                       # T0.6
                st.log_op("W4_evaluate_candidate", "ok", f"verdict={evaluation['verdict']} "
                          f"recommendations={len(evaluation['recommendations'])}")
                refined_file = None
                if evaluation["recommendations"]:                                   # T0.7
                    refined_file = wf.w5(ctx, base)["refined_file"]
                    st.log_op("W5_refine_candidate", "ok", f"refined_file={refined_file}")
                if evaluation["verdict"] != "reject":                               # T0.8
                    result = wf.w6(ctx, base)
                    outcome = "approved" if result["passed"] else "not_approved"
                    st.log_op("W6_validate_and_finalize", "ok", f"{outcome}: {result['target']}")
                else:                                                               # T0.9
                    record_rejection(ctx, base.n, evaluation, refined_file)
                    st.log_op("T0.9_record_rejection", "ok")
                    outcome = "rejected"
        except Exception as exc:  # noqa: BLE001 - single exit: any unhandled failure → incomplete
            st.log_op("unhandled_failure", "failed",
                      f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=5)}")
            outcome = "incomplete"
        finally:
            run.update(outcome=outcome, ended=now())                                # T0.10
            st.save()
    return run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one MI research synthesis cycle (W0).")
    parser.add_argument("--repo", default=".", help="repository root (default: current directory)")
    parser.add_argument("--reasoner", choices=["claude_code", "api"], default=None,
                        help="model backend: claude_code (your Claude subscription, via the Claude Code CLI) or api "
                             "(Anthropic API credentials); default from config, which is claude_code")
    args = parser.parse_args(argv)
    ctx = context_mod.build(Path(args.repo), reasoner_kind=args.reasoner)
    run = run_synthesis_cycle(ctx)
    print(json.dumps({k: run[k] for k in ("run_id", "mode", "version", "outcome")}, indent=2))
    return 0 if run["outcome"] != "incomplete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
