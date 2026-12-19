"""R4 against EVALUATION_CRITERIA R4-AC1, AC3, AC5, AC6, AC7."""
import json
import unittest

from tests.fakes import FakeSources, make_ctx, work
from workflows.R4_archive_paper.workflow_r4 import archive_paper

ASSESS = {"mi_relevancy_score": 8, "provisional": False}


class Archive(unittest.TestCase):
    def test_open_licence_stores_pdf_and_records_everything(self):
        ctx = make_ctx(sources=FakeSources(licence="cc-by"))
        meta = archive_paper(ctx, work(1), ASSESS, "new", b"%PDF data")
        d = ctx.repo.paper_dir("arxiv_2401.00001")
        self.assertEqual((d / "v1" / "paper.pdf").read_bytes(), b"%PDF data")
        self.assertTrue((d / "citation.bib").read_text().startswith("@"))
        self.assertEqual(json.loads((d / "relevance" / "v1.json").read_text()), ASSESS)
        rec = meta["versions"]["v1"]
        self.assertIn("code_and_data", rec["missing"])
        self.assertIn("third_party_resources", rec["missing"])
        self.assertEqual(ctx.state.papers["arxiv_2401.00001"]["current_version"], "v1")

    def test_restricted_or_unknown_licence_stores_link_only(self):
        for licence in (None, "publisher-specific"):
            with self.subTest(licence=licence):
                ctx = make_ctx(sources=FakeSources(licence=licence))
                meta = archive_paper(ctx, work(1), ASSESS, "new", b"%PDF data")
                self.assertFalse((ctx.repo.paper_dir("arxiv_2401.00001") / "v1" / "paper.pdf").exists())
                self.assertIn("arxiv.org/abs", meta["versions"]["v1"]["access_note"])
                self.assertIn("pdf", meta["versions"]["v1"]["missing"])

    def test_revision_extends_directory_and_is_idempotent(self):
        ctx = make_ctx()
        archive_paper(ctx, work(1), ASSESS, "new", b"%PDF one")
        r5 = {"old_version": "v1", "substantive": True}
        archive_paper(ctx, work(1, version=2), ASSESS, "revised_version", b"%PDF two", r5)
        d = ctx.repo.paper_dir("arxiv_2401.00001")
        self.assertEqual((d / "v1" / "paper.pdf").read_bytes(), b"%PDF one")
        self.assertEqual((d / "v2" / "paper.pdf").read_bytes(), b"%PDF two")
        meta = json.loads((d / "metadata.json").read_text())
        self.assertEqual(sorted(meta["versions"]), ["v1", "v2"])
        snapshot = (d / "metadata.json").read_text()
        archive_paper(ctx, work(1, version=2), ASSESS, "revised_version", b"%PDF two", r5)
        self.assertEqual(snapshot, (d / "metadata.json").read_text())
        self.assertEqual(len(ctx.state.papers["arxiv_2401.00001"]["revision_links"]), 1)

    def test_resource_links_from_author_text_are_official(self):
        ctx = make_ctx()
        w = work(1, comments="Code: https://github.com/org/repo.")
        meta = archive_paper(ctx, w, ASSESS, "new", None)
        self.assertEqual(meta["versions"]["v1"]["resources"][0]["url"], "https://github.com/org/repo")
        self.assertEqual(meta["versions"]["v1"]["resources"][0]["provenance"], "official")

    def test_failure_before_metadata_leaves_no_recorded_archive(self):
        class Broken(FakeSources):
            def get_bibtex(self, w):
                raise OSError("disk full")
        ctx = make_ctx(sources=Broken())
        with self.assertRaises(OSError):
            archive_paper(ctx, work(1), ASSESS, "new", b"%PDF")
        self.assertFalse((ctx.repo.paper_dir("arxiv_2401.00001") / "metadata.json").exists())
        self.assertNotIn("arxiv_2401.00001", ctx.state.papers)


if __name__ == "__main__":
    unittest.main()
