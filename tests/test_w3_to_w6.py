"""W3, W4, W5, W6 against the deterministic parts of their EVALUATION_CRITERIA."""
import unittest
from unittest import mock

from tests.fakes import FakeSources, all_text, make_ctx, work
from workflows.common import fsutil
from workflows.common.context import WorkflowError
from workflows.W1_discover_assess_ingest.workflow_w1 import discover_assess_ingest
from workflows.W2_establish_synthesis_baseline.workflow_w2 import establish_synthesis_baseline
from workflows.W3_synthesize_candidate.workflow_w3 import synthesize_candidate
from workflows.W4_evaluate_candidate.workflow_w4 import evaluate_candidate
from workflows.W5_refine_candidate.workflow_w5 import refine_candidate
from workflows.W6_validate_and_finalize.workflow_w6 import validate_and_finalize

P1, P2, P3 = "arxiv_2401.00001", "arxiv_2401.00002", "arxiv_2401.00003"
RECS = [{"id": "R-1", "affected_content": "Core findings", "problem": "unclear", "rationale": "r",
         "intended_fix": "clarify", "severity": "minor", "kind": "clarity"},
        {"id": "R-2", "affected_content": "Core findings", "problem": "overstated", "rationale": "r",
         "intended_fix": "hedge", "severity": "consequential", "kind": "evidence"}]


def ingest(ctx):
    ctx.state.open_run()
    discover_assess_ingest(ctx)
    return establish_synthesis_baseline(ctx)


def synthesized(n=2, setup=None):
    ctx = make_ctx(sources=FakeSources([work(i) for i in range(1, n + 1)]))
    if setup:
        setup(ctx)
    base = ingest(ctx)
    notes = synthesize_candidate(ctx, base)
    return ctx, base, notes


def approved_cycle():
    ctx, base, _ = synthesized()
    evaluate_candidate(ctx, base)
    validate_and_finalize(ctx, base)
    return ctx


def with_recs(ctx):
    ctx.reasoner.handlers["T4.7-9.overall"] = lambda c: {"overall_assessment": "x", "recommendations": RECS,
                                                         "verdict": "refine", "verdict_rationale": "fixable"}


class W3(unittest.TestCase):
    def test_w3_ac1_ac8_only_version_files_and_complete_notes(self):
        ctx, base, notes = synthesized()
        self.assertEqual(sorted(p.name for p in ctx.repo.summary.iterdir()), ["research_summary_version1.md"])
        for key in ("input_papers", "not_represented", "structural_limitations", "structural_changes", "guard_flags"):
            self.assertIn(key, notes)
        self.assertEqual(ctx.state.version(1)["status"], "draft")
        self.assertEqual(ctx.state.version(1)["files"]["candidate"], "research_summary_version1.md")

    def test_w3_ac2_uncited_input_is_reported(self):
        def setup(ctx):
            ctx.reasoner.handlers["T3.2.compose"] = lambda c: {"markdown": f"Only one paper [@{P1}].",
                                                               "not_represented": []}
        _, _, notes = synthesized(setup=setup)
        self.assertEqual([x["paper_id"] for x in notes["not_represented"]], [P2])

    def test_w3_ac5_incremental_preserves_baseline_and_flags_citation_loss(self):
        ctx = approved_cycle()
        baseline_bytes = ctx.repo.candidate(1).read_bytes()
        ctx.sources.works.append(work(3))
        ctx.reasoner.handlers["T3.6.integrate"] = lambda c: {
            "markdown": f"Rewritten section citing only the new paper [@{P3}].",
            "changes": [{"kind": "extended", "description": "d", "justification": "", "keys": [P3]}]}
        base = ingest(ctx)
        self.assertEqual((base.mode, base.n), ("incremental", 2))
        notes = synthesize_candidate(ctx, base)
        self.assertEqual(ctx.repo.candidate(1).read_bytes(), baseline_bytes)
        self.assertEqual(notes["guard_flags"][0]["keys"], [P1, P2])


class W4(unittest.TestCase):
    def test_w4_ac1_ac3_report_layout_initial(self):
        ctx, base, _ = synthesized()
        r = evaluate_candidate(ctx, base)
        report = ctx.repo.evaluation(1).read_text()
        order = ["## Reviewed versions and literature", "## Differences from the previous approved summary",
                 "## Coverage of input literature", "## Claim and citation verification", "## A.", "## B.", "## C.",
                 "## D.", "## E.", "## Recommendations", "## Verdict"]
        self.assertEqual(sorted(order, key=report.index), order)
        self.assertIn("Not applicable (initial synthesis)", report)
        self.assertIn(P1, report)
        self.assertEqual((r["verdict"], ctx.state.version(1)["status"]), ("approve", "evaluated"))
        self.assertNotIn("R3.classify_changes", ctx.reasoner.tasks())

    def test_w4_ac8_guard_turns_verification_failure_into_recommendation(self):
        ctx, base, _ = synthesized()
        ctx.reasoner.handlers["R2.check_support"] = lambda c: {"checks": [
            {"index": 0, "support": "not_supported", "issue": "overstated_causality", "explanation": "probe only"}]}
        r = evaluate_candidate(ctx, base)
        self.assertEqual(r["verdict"], "refine")
        self.assertTrue(any(x["id"].startswith("R-V") for x in r["recommendations"]))
        self.assertTrue(r["verdict_guard"])

    def test_w4_refine_without_recommendations_is_rejected_as_inconsistent(self):
        ctx, base, _ = synthesized()
        ctx.reasoner.handlers["T4.7-9.overall"] = lambda c: {"overall_assessment": "x", "recommendations": [],
                                                             "verdict": "refine", "verdict_rationale": "?"}
        with self.assertRaises(WorkflowError):
            evaluate_candidate(ctx, base)

    def test_w4_ac9_synthesis_notes_not_given_to_reviewer(self):
        ctx, base, _ = synthesized()
        notes = fsutil.read_json(ctx.repo.synthesis_notes(1))
        notes["organization_rationale"] = "SYNTHESIZER-PRIVATE-JUSTIFICATION"
        fsutil.write_json(ctx.repo.synthesis_notes(1), notes)
        evaluate_candidate(ctx, base)
        self.assertFalse(any("SYNTHESIZER-PRIVATE" in all_text(c) for _, c in ctx.reasoner.calls))


class W5(unittest.TestCase):
    def setUp(self):
        self.ctx, self.base, _ = synthesized()
        with_recs(self.ctx)
        evaluate_candidate(self.ctx, self.base)
        self.vn = self.ctx.repo.candidate(1).read_bytes()

    def triage(self, mapping):
        self.ctx.reasoner.handlers["T5.1.triage"] = lambda c: {"dispositions": [
            {"id": k, "disposition": v, "rationale": "evidence", "precludes_approval": v != "implement"}
            for k, v in mapping.items()]}

    def test_w5_ac1_ac2_ac5_ac7_partial_implementation(self):
        self.triage({"R-1": "implement", "R-2": "reject"})
        out = refine_candidate(self.ctx, self.base)
        self.assertEqual(out["refined_file"], "research_summary_version1b.md")
        self.assertEqual([d["disposition"] for d in out["dispositions"]], ["implement", "reject"])
        self.assertEqual(self.ctx.repo.candidate(1).read_bytes(), self.vn)
        self.assertIn("## Refinement dispositions (W5)", self.ctx.repo.evaluation(1).read_text())
        self.assertEqual(self.ctx.state.version(1)["status"], "refined")

    def test_w5_selected_but_not_applied_becomes_infeasible_and_no_b(self):
        self.triage({"R-1": "implement", "R-2": "implement"})
        self.ctx.reasoner.handlers["T5.2.apply"] = lambda c: {"markdown": "x", "applied": []}
        out = refine_candidate(self.ctx, self.base)
        self.assertIsNone(out["refined_file"])
        self.assertEqual({d["disposition"] for d in out["dispositions"]}, {"infeasible"})
        self.assertFalse(self.ctx.repo.candidate(1, refined=True).exists())

    def test_w5_nothing_implemented_no_apply_call(self):
        self.triage({"R-1": "defer", "R-2": "reject"})
        out = refine_candidate(self.ctx, self.base)
        self.assertIsNone(out["refined_file"])
        self.assertNotIn("T5.2.apply", self.ctx.reasoner.tasks())


class W6(unittest.TestCase):
    def test_w6_ac5_ac6_ac8_promotion_and_integration(self):
        ctx, base, _ = synthesized()
        evaluate_candidate(ctx, base)
        out = validate_and_finalize(ctx, base)
        self.assertTrue(out["passed"])
        self.assertEqual(ctx.repo.canonical.read_bytes(), ctx.repo.candidate(1).read_bytes())
        self.assertEqual({p["integration_status"] for p in ctx.state.papers.values()}, {"integrated"})
        self.assertEqual(ctx.state.version(1)["approved_file"], "research_summary_version1.md")
        self.assertEqual(len(out["criteria"]), 7)
        self.assertIn("## Final validation (W6)", ctx.repo.evaluation(1).read_text())

    def test_w6_ac1_ac2_refined_target_reverified(self):
        ctx, base, _ = synthesized()
        with_recs(ctx)
        evaluate_candidate(ctx, base)
        refine_candidate(ctx, base)
        n_r2 = ctx.reasoner.tasks().count("R2.uncited")
        out = validate_and_finalize(ctx, base)
        self.assertEqual(out["target"], "research_summary_version1b.md")
        self.assertIn("R3.classify_changes", ctx.reasoner.tasks())
        self.assertEqual(ctx.reasoner.tasks().count("R2.uncited"), n_r2 + 1)
        self.assertIn("diff_vs_candidate", out["reverification"]["diffs"])

    def test_w6_ac4_ac7_seeded_regression_fails_safely(self):
        ctx, base, _ = synthesized()
        with_recs(ctx)
        evaluate_candidate(ctx, base)
        ctx.reasoner.handlers["T5.2.apply"] = lambda c: {
            "markdown": "## Core findings\nA new unsupported claim [@arxiv_0000.00000].\n",
            "applied": [{"id": "R-1", "change": "c", "location": "l"}, {"id": "R-2", "change": "c", "location": "l"}]}
        refine_candidate(ctx, base)
        out = validate_and_finalize(ctx, base)
        self.assertFalse(out["passed"])
        c2 = next(c for c in out["criteria"] if c["id"] == "C2")
        self.assertTrue(c2["guard_failures"])
        self.assertFalse(ctx.repo.canonical.exists())  # initial: nothing becomes canonical
        self.assertEqual(ctx.state.version(1)["rejected_at"], "validation")
        self.assertEqual({p["integration_status"] for p in ctx.state.papers.values()}, {"pending"})

    def test_w6_ac9_precluding_recommendation_blocks_approval(self):
        ctx, base, _ = synthesized()
        with_recs(ctx)
        evaluate_candidate(ctx, base)
        ctx.reasoner.handlers["T5.1.triage"] = lambda c: {"dispositions": [
            {"id": "R-1", "disposition": "implement", "rationale": "", "precludes_approval": False},
            {"id": "R-2", "disposition": "defer", "rationale": "later", "precludes_approval": True}]}
        refine_candidate(ctx, base)
        out = validate_and_finalize(ctx, base)
        self.assertFalse(out["passed"])
        self.assertTrue(next(c for c in out["criteria"] if c["id"] == "C7")["guard_failures"])

    def test_w6_crash_between_state_and_file_is_repaired_by_w2(self):
        ctx, base, _ = synthesized()
        evaluate_candidate(ctx, base)
        real = fsutil.write_text

        def failing(path, text):
            if path == ctx.repo.canonical:
                raise OSError("crash")
            return real(path, text)
        with mock.patch.object(fsutil, "write_text", side_effect=failing):
            with self.assertRaises(OSError):
                validate_and_finalize(ctx, base)
        self.assertEqual(ctx.state.version(1)["status"], "approved")
        self.assertFalse(ctx.repo.canonical.exists())
        b = establish_synthesis_baseline(ctx)
        self.assertTrue(b.restored_canonical)
        self.assertEqual(ctx.repo.canonical.read_bytes(), ctx.repo.candidate(1).read_bytes())


if __name__ == "__main__":
    unittest.main()
