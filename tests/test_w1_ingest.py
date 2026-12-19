"""W1 (with R4/R5 integration) against EVALUATION_CRITERIA W1-AC2..AC4, AC7..AC9 and R5-AC1."""
import unittest

from tests.fakes import FakeReasoner, FakeSources, make_ctx, work
from workflows.common.sources import Work
from workflows.W1_discover_assess_ingest.workflow_w1 import discover_assess_ingest

P1 = "arxiv_2401.00001"


def run_open(ctx):
    ctx.state.open_run()
    return discover_assess_ingest(ctx)


class Discovery(unittest.TestCase):
    def test_w1_ac2_source_failure_recorded_and_others_continue(self):
        src = FakeSources([work(1)])
        ctx = make_ctx(sources=src)
        ctx.config["discovery"]["sources"] = ["semantic_scholar", "arxiv"]
        src.fail_search.add("semantic_scholar")
        run_open(ctx)
        lims = ctx.state.current_run()["discovery_limitations"]
        self.assertTrue(any("semantic_scholar" in l for l in lims))
        self.assertTrue(any("laboratory" in l for l in lims))
        self.assertEqual(ctx.state.candidates[P1]["status"], "accepted")

    def test_w1_ac3_cross_identifier_duplicates_and_idempotent_rerun(self):
        published = Work(title="Paper number 1", authors=["Author 1"], year=2024, doi="10.1/abc",
                         s2_id="S1", source="semantic_scholar", publication_status="unknown")
        src = FakeSources([work(1), published])
        ctx = make_ctx(sources=src)
        res = run_open(ctx)
        self.assertEqual(list(ctx.state.candidates), [P1])
        self.assertEqual(res["counts"].get("duplicate"), 1)
        dirs = sorted(p.name for p in ctx.repo.papers.iterdir())
        calls = len(ctx.reasoner.calls)
        res2 = run_open(ctx)
        self.assertEqual(sorted(p.name for p in ctx.repo.papers.iterdir()), dirs)
        self.assertEqual(len(ctx.reasoner.calls), calls)  # nothing re-assessed
        self.assertEqual(res2["counts"].get("known_unchanged"), 2)


class Assessment(unittest.TestCase):
    def test_w1_ac4_provisional_iff_no_full_text(self):
        src = FakeSources([work(1), work(2)])
        src.no_pdf.add("2401.00002")
        ctx = make_ctx(sources=src)
        run_open(ctx)
        self.assertFalse(ctx.state.candidates[P1]["assessment"]["provisional"])
        a2 = ctx.state.candidates["arxiv_2401.00002"]["assessment"]
        self.assertTrue(a2["provisional"])
        self.assertEqual(ctx.state.candidates["arxiv_2401.00002"]["status"], "accepted_provisional")
        for key in ("mi_relevancy_score", "determination", "basis", "contribution_types", "uncertainty"):
            self.assertIn(key, a2)

    def test_screen_rejection_skips_full_text_and_is_provisional(self):
        ctx = make_ctx(sources=FakeSources([work(1, title="Chatbot benchmark")]),
                       reasoner=FakeReasoner(scores={"Chatbot benchmark": 1}))
        run_open(ctx)
        c = ctx.state.candidates[P1]
        self.assertEqual(c["status"], "rejected")
        self.assertTrue(c["assessment"]["provisional"])
        self.assertNotIn("T1.8.assess", ctx.reasoner.tasks())
        self.assertNotIn(P1, ctx.state.papers)

    def test_w1_ac7_failure_status_and_deferred_requeued(self):
        src = FakeSources([work(1, title="Borderline")])
        reasoner = FakeReasoner(scores={"Borderline": 6})
        ctx = make_ctx(sources=src, reasoner=reasoner)
        run_open(ctx)
        self.assertEqual(ctx.state.candidates[P1]["status"], "deferred")
        reasoner.scores["Borderline"] = 9  # e.g. rubric or field boundary changed
        run_open(ctx)
        self.assertEqual(ctx.state.candidates[P1]["status"], "accepted")
        self.assertEqual(ctx.state.papers[P1]["integration_status"], "pending")

        def boom(c):
            raise OSError("network dropped")
        reasoner.handlers["T1.8.screen"] = boom
        src.works.append(work(5))
        run_open(ctx)
        self.assertEqual(ctx.state.candidates["arxiv_2401.00005"]["status"], "failed")
        self.assertIn("network dropped", ctx.state.candidates["arxiv_2401.00005"]["failure"])


class Revisions(unittest.TestCase):
    def setUp(self):
        self.src = FakeSources([work(1)])
        self.ctx = make_ctx(sources=self.src)
        run_open(self.ctx)
        self.ctx.state.papers[P1]["integration_status"] = "integrated"
        self.src.works[0] = work(1, version=2)

    def test_w1_ac8_non_substantive_revision_archived_not_pending(self):
        run_open(self.ctx)
        tasks = self.ctx.reasoner.tasks()
        self.assertIn("R5.compare_versions", tasks)
        p = self.ctx.state.papers[P1]
        self.assertEqual(p["versions"], ["v1", "v2"])
        self.assertEqual(p["integration_status"], "integrated")
        self.assertEqual(p["revision_links"][0]["from"], "v1")
        self.assertTrue((self.ctx.repo.paper_dir(P1) / "v1" / "paper.pdf").exists())  # R5-AC1

    def test_w1_ac9_substantive_revision_pending(self):
        self.ctx.reasoner.handlers["R5.compare_versions"] = lambda c: {
            "changes": [{"kind": "result_changed", "description": "Table 2 corrected", "old_locator": "T2",
                         "new_locator": "T2", "affected_claim": "accuracy"}], "substantive": True, "summary": "s"}
        run_open(self.ctx)
        p = self.ctx.state.papers[P1]
        self.assertEqual((p["integration_status"], p["pending_reason"]), ("pending", "substantive revision"))


if __name__ == "__main__":
    unittest.main()
