"""Full cycles through the real workflows with offline fakes (W0-AC1, AC5, AC6; §11 acceptance 1-8)."""
import unittest

from tests.fakes import FakeReasoner, FakeSources, make_ctx, work
from workflows.W0_run_synthesis_cycle.workflow_w0 import run_synthesis_cycle


class EndToEnd(unittest.TestCase):
    def test_initial_then_noop_then_incremental(self):
        sources = FakeSources([work(1), work(2), work(3, title="Benchmark of chatbots")])
        reasoner = FakeReasoner(scores={"Benchmark of chatbots": 1})
        ctx = make_ctx(reasoner=reasoner, sources=sources)

        run = run_synthesis_cycle(ctx)
        self.assertEqual(run["outcome"], "approved", ctx.state.runs[-1]["operations"])
        self.assertEqual(run["mode"], "initial")
        repo, st = ctx.repo, ctx.state
        self.assertTrue(repo.canonical.exists())
        self.assertEqual(repo.canonical.read_text(), repo.candidate(1).read_text())
        self.assertTrue(repo.evaluation(1).exists())
        self.assertEqual(st.candidates["arxiv_2401.00003"]["status"], "rejected")
        self.assertEqual({p["integration_status"] for p in st.papers.values()}, {"integrated"})
        self.assertNotIn("arxiv_2401.00003", st.papers)

        # unchanged inputs → noop, no new artifacts (W0-AC5, §10)
        before = sorted(p.name for p in repo.summary.iterdir())
        run2 = run_synthesis_cycle(ctx)
        self.assertEqual(run2["outcome"], "noop")
        self.assertEqual(before, sorted(p.name for p in repo.summary.iterdir()))
        self.assertEqual(len(list(repo.papers.iterdir())), 2)

        # a new paper → incremental version 2 built on version 1
        sources.works.append(work(4))
        run3 = run_synthesis_cycle(ctx)
        self.assertEqual((run3["mode"], run3["version"], run3["outcome"]), ("incremental", 2, "approved"))
        v2 = repo.candidate(2).read_text()
        self.assertIn("[@arxiv_2401.00004", v2)
        for pid in ("arxiv_2401.00001", "arxiv_2401.00002"):
            self.assertIn(f"[@{pid}", v2)  # prior knowledge preserved
        self.assertEqual(repo.canonical.read_text(), v2)
        self.assertIn("## Differences from the previous approved summary", repo.evaluation(2).read_text())


if __name__ == "__main__":
    unittest.main()
