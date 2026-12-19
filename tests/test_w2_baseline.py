"""W2 against EVALUATION_CRITERIA W2-AC1..AC6."""
import unittest

from tests.fakes import make_ctx
from workflows.common import fsutil
from workflows.W2_establish_synthesis_baseline.workflow_w2 import establish_synthesis_baseline


def add_paper(ctx, pid, status="accepted", integration="pending"):
    ctx.state.candidates[pid] = {"identity": {}, "status": status}
    if status.startswith("accepted"):
        ctx.state.papers[pid] = {"current_version": "v1", "integration_status": integration, "versions": ["v1"]}


def approve(ctx, n, refined=False, text="approved"):
    name = ctx.repo.candidate(n, refined).name
    fsutil.write_text(ctx.repo.summary / name, text)
    ctx.state.versions[str(n)] = {"status": "approved", "approved_file": name}


class DecisionTable(unittest.TestCase):
    def test_no_approved_with_papers_is_initial_with_all_accepted(self):
        ctx = make_ctx()
        add_paper(ctx, "a", integration="integrated")
        add_paper(ctx, "b")
        add_paper(ctx, "c", status="rejected")
        b = establish_synthesis_baseline(ctx)
        self.assertEqual((b.mode, b.n, b.baseline), ("initial", 1, None))
        self.assertEqual([x["paper_id"] for x in b.input_set], ["a", "b"])

    def test_no_approved_no_papers_is_noop(self):
        self.assertEqual(establish_synthesis_baseline(make_ctx()).mode, "noop")

    def test_approved_with_pending_is_incremental_with_exactly_pending(self):
        ctx = make_ctx()
        approve(ctx, 1)
        fsutil.write_text(ctx.repo.canonical, "approved")
        add_paper(ctx, "old", integration="integrated")
        add_paper(ctx, "new")
        b = establish_synthesis_baseline(ctx)
        self.assertEqual((b.mode, b.n, b.baseline), ("incremental", 2, {"n": 1, "file": "research_summary_version1.md"}))
        self.assertEqual([x["paper_id"] for x in b.input_set], ["new"])

    def test_approved_nothing_pending_is_noop_without_writes(self):
        ctx = make_ctx()
        approve(ctx, 1)
        fsutil.write_text(ctx.repo.canonical, "approved")
        add_paper(ctx, "old", integration="integrated")
        before = sorted(p.name for p in ctx.repo.summary.iterdir())
        b = establish_synthesis_baseline(ctx)
        self.assertEqual((b.mode, b.n), ("noop", None))
        self.assertEqual(before, sorted(p.name for p in ctx.repo.summary.iterdir()))


class Details(unittest.TestCase):
    def test_w2_ac2_latest_approved_ignores_later_unapproved_and_resolves_b(self):
        ctx = make_ctx()
        approve(ctx, 1)
        approve(ctx, 2, refined=True, text="v2b")
        ctx.state.versions["3"] = {"status": "rejected"}
        ctx.state.versions["4"] = {"status": "incomplete"}
        add_paper(ctx, "p")
        b = establish_synthesis_baseline(ctx)
        self.assertEqual(b.baseline, {"n": 2, "file": "research_summary_version2b.md"})
        self.assertEqual(b.n, 5)  # W2-AC5: never reuses 3 or 4

    def test_w2_ac3_restores_canonical_without_new_version(self):
        ctx = make_ctx()
        approve(ctx, 1, text="the approved text\n")
        fsutil.write_text(ctx.repo.canonical, "tampered\n")
        b = establish_synthesis_baseline(ctx)
        self.assertTrue(b.restored_canonical)
        self.assertEqual(ctx.repo.canonical.read_text(), "the approved text\n")
        self.assertEqual(b.mode, "noop")
        ctx.repo.canonical.unlink()
        self.assertTrue(establish_synthesis_baseline(ctx).restored_canonical)

    def test_w2_ac5_number_on_disk_not_in_state_is_not_reused(self):
        ctx = make_ctx()
        fsutil.write_text(ctx.repo.candidate(7), "orphan")
        add_paper(ctx, "p")
        self.assertEqual(establish_synthesis_baseline(ctx).n, 8)


if __name__ == "__main__":
    unittest.main()
