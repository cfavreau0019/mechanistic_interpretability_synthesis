"""W0 orchestration against EVALUATION_CRITERIA W0-AC1..AC8, with stubbed subordinate workflows."""
import unittest

from tests.fakes import make_ctx
from workflows.common import fsutil
from workflows.common.state import RunLock
from workflows.W0_run_synthesis_cycle.workflow_w0 import Workflows, run_synthesis_cycle
from workflows.W2_establish_synthesis_baseline.workflow_w2 import Baseline


def stub(ctx, mode="initial", verdict="approve", recs=0, passed=True, fail_in=None, log=None):
    log = log if log is not None else []

    def step(name, result=None):
        def fn(*a):
            log.append(name)
            if fail_in == name:
                raise RuntimeError(f"injected failure in {name}")
            return result(*a) if callable(result) else result
        return fn

    def w4(ctx_, base):
        fsutil.write_text(ctx_.repo.evaluation(base.n), "# Evaluation\n")
        ctx_.state.set_version_status(base.n, "evaluated")
        return {"verdict": verdict, "verdict_rationale": "r",
                "recommendations": [{"id": f"R-{i}"} for i in range(recs)]}

    def w3(ctx_, base):
        ctx_.state.set_version_status(base.n, "draft")

    base = Baseline(mode, None, [] if mode == "noop" else [{"paper_id": "p", "version": "v1"}],
                    None if mode == "noop" else 1)
    return Workflows(step("W1", {"counts": {}}), step("W2", base), step("W3", w3), step("W4", w4),
                     step("W5", {"refined_file": None}), step("W6", {"passed": passed, "target": "t"})), log


class Branching(unittest.TestCase):
    def test_w0_ac1_branch_table(self):
        cases = [
            (dict(mode="noop"), ["W1", "W2"], "noop"),
            (dict(verdict="approve", recs=0), ["W1", "W2", "W3", "W4", "W6"], "approved"),
            (dict(verdict="approve", recs=2), ["W1", "W2", "W3", "W4", "W5", "W6"], "approved"),
            (dict(verdict="refine", recs=1), ["W1", "W2", "W3", "W4", "W5", "W6"], "approved"),
            (dict(verdict="reject", recs=0), ["W1", "W2", "W3", "W4"], "rejected"),
            (dict(verdict="reject", recs=1), ["W1", "W2", "W3", "W4", "W5"], "rejected"),
            (dict(verdict="approve", passed=False), ["W1", "W2", "W3", "W4", "W6"], "not_approved"),
        ]
        for kwargs, expected, outcome in cases:
            with self.subTest(**kwargs):
                ctx = make_ctx()
                wf, log = stub(ctx, **kwargs)
                run = run_synthesis_cycle(ctx, wf)
                self.assertEqual(log, expected)
                self.assertEqual(run["outcome"], outcome)

    def test_w0_ac2_w1_failure_is_non_fatal(self):
        ctx = make_ctx()
        wf, log = stub(ctx, fail_in="W1")
        run = run_synthesis_cycle(ctx, wf)
        self.assertEqual(log, ["W1", "W2", "W3", "W4", "W6"])
        self.assertEqual(run["outcome"], "approved")
        self.assertIn("failed", [op["outcome"] for op in run["operations"] if op["name"].startswith("W1")])
        self.assertTrue(run["discovery_limitations"])

    def test_w0_ac3_injected_failures_close_incomplete_and_protect_canonical(self):
        for where in ("W2", "W3", "W4", "W5", "W6"):
            with self.subTest(where=where):
                ctx = make_ctx()
                fsutil.write_text(ctx.repo.canonical, "APPROVED\n")
                wf, _ = stub(ctx, recs=1, fail_in=where)
                run = run_synthesis_cycle(ctx, wf)
                self.assertEqual(run["outcome"], "incomplete")
                self.assertIsNotNone(run["ended"])
                self.assertEqual(ctx.repo.canonical.read_text(), "APPROVED\n")
                self.assertFalse(any(p.get("integration_status") == "integrated" for p in ctx.state.papers.values()))
                self.assertFalse(ctx.repo.state_dir.joinpath(".lock").exists())

    def test_w0_ac4_reconcile_interrupted_version(self):
        ctx = make_ctx()
        ctx.state.versions["3"] = {"status": "evaluated", "history": []}
        wf, _ = stub(ctx, mode="noop")
        run_synthesis_cycle(ctx, wf)
        self.assertEqual(ctx.state.versions["3"]["status"], "incomplete")
        self.assertEqual(ctx.state.versions["3"]["abandoned_from"], "evaluated")

    def test_w0_ac7_rejection_recorded(self):
        ctx = make_ctx()
        wf, _ = stub(ctx, verdict="reject", recs=1)
        run_synthesis_cycle(ctx, wf)
        self.assertEqual(ctx.state.version(1)["status"], "rejected")
        self.assertEqual(ctx.state.version(1)["rejected_at"], "evaluation")
        self.assertIn("## Rejection record", ctx.repo.evaluation(1).read_text())
        self.assertFalse(ctx.repo.canonical.exists())

    def test_w0_ac8_run_record_contents(self):
        ctx = make_ctx()
        wf, _ = stub(ctx, recs=1)
        run = run_synthesis_cycle(ctx, wf)
        for key in ("run_id", "started", "ended", "mode", "version", "operations", "discovery_limitations", "outcome"):
            self.assertIn(key, run)
        names = [op["name"] for op in run["operations"]]
        self.assertEqual(names[:2], ["T0.2_reconcile", "W1_discover_assess_ingest"])
        self.assertIn("W6_validate_and_finalize", names)

    def test_concurrent_run_refused(self):
        ctx = make_ctx()
        with RunLock(ctx.repo.state_dir / ".lock"):
            wf, _ = stub(ctx)
            with self.assertRaises(RuntimeError):
                run_synthesis_cycle(ctx, wf)


if __name__ == "__main__":
    unittest.main()
