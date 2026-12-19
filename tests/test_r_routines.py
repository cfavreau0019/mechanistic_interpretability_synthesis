"""R1, R2, R3, R5 against the deterministic parts of their EVALUATION_CRITERIA."""
import unittest

from tests.fakes import FakeSources, make_ctx, work
from workflows.common.context import WorkflowError
from workflows.R1_extract_paper_knowledge.workflow_r1 import extract_paper_knowledge
from workflows.R2_verify_claims_and_citations.workflow_r2 import verify_claims_and_citations
from workflows.R3_compare_summaries.workflow_r3 import compare_summaries
from workflows.R4_archive_paper.workflow_r4 import archive_paper
from workflows.R5_compare_paper_versions.workflow_r5 import compare_paper_versions

P1 = "arxiv_2401.00001"


def corpus(ctx, *ns, pdf=True):
    for n in ns:
        archive_paper(ctx, work(n), {"provisional": not pdf}, "new", b"%PDF x" if pdf else None)


class R1(unittest.TestCase):
    def test_r1_ac7_reuse_by_version(self):
        ctx = make_ctx()
        corpus(ctx, 1)
        a = extract_paper_knowledge(ctx, P1, "v1")
        b = extract_paper_knowledge(ctx, P1, "v1")
        self.assertEqual(a, b)
        self.assertEqual(ctx.reasoner.tasks().count("R1.extract"), 1)
        archive_paper(ctx, work(1, version=2), {}, "revised_version", b"%PDF y", {"old_version": "v1", "substantive": True})
        extract_paper_knowledge(ctx, P1, "v2")
        self.assertEqual(ctx.reasoner.tasks().count("R1.extract"), 2)
        self.assertTrue(ctx.repo.extraction(P1, "v1").exists())

    def test_r1_ac8_abstract_only_is_provisional_and_nothing_is_an_error(self):
        src = FakeSources()
        src.no_pdf.add("2401.00001")
        ctx = make_ctx(sources=src)
        archive_paper(ctx, work(1), {}, "new", None)
        ex = extract_paper_knowledge(ctx, P1)
        self.assertEqual((ex["basis"], ex["provisional"]), ("metadata", True))
        archive_paper(ctx, work(2, abstract=""), {}, "new", None)
        src.no_pdf.add("2401.00002")
        with self.assertRaises(WorkflowError):
            extract_paper_knowledge(ctx, "arxiv_2401.00002")


SUMMARY = """# T

## Circuits
Induction heads implement copying in two-layer models [@arxiv_2401.00001, §3]. Name movers were found [@arxiv_9999.99999].

## Methods
Patching localises behaviour [@arxiv_2401.00002; @arxiv_2401.00001, Fig. 2].
"""


class R2(unittest.TestCase):
    def test_r2_ac1_ac6_ac8_unresolved_citations_located_and_read_only(self):
        ctx = make_ctx()
        corpus(ctx, 1, 2)
        text = SUMMARY
        rep = verify_claims_and_citations(ctx, text, "s", check_support=False)
        self.assertEqual([u["key"] for u in rep["unresolved_citations"]], ["arxiv_9999.99999"])
        self.assertEqual(rep["unresolved_citations"][0]["section"], "Circuits")
        self.assertEqual(text, SUMMARY)
        self.assertEqual(ctx.reasoner.calls, [])

    def test_r2_support_grouped_per_source_problems_and_skip(self):
        ctx = make_ctx()
        corpus(ctx, 1, 2)
        ctx.reasoner.handlers["R2.check_support"] = lambda c: {"checks": [
            {"index": 0, "support": "not_supported", "issue": "overgeneralization", "explanation": "only 2-layer"}]}
        rep = verify_claims_and_citations(ctx, SUMMARY, "s")
        self.assertEqual(ctx.reasoner.tasks().count("R2.check_support"), 2)  # one call per cited source
        self.assertTrue(all(p["issue"] == "overgeneralization" for p in rep["problems"]))
        self.assertTrue(rep["unchecked"])  # claims with no verdict are reported, never counted as verified
        first = "Induction heads implement copying in two-layer models [@arxiv_2401.00001, §3]."
        ctx.reasoner.calls.clear()
        verify_claims_and_citations(ctx, SUMMARY, "s", skip_sentences={first})
        claims = [c for t, c in ctx.reasoner.calls if t == "R2.check_support"]
        self.assertFalse(any(first in str(c) for c in claims))


A = """## Circuits
Induction heads copy tokens in small models [@k1].

Name movers exist in GPT-2 [@k2].

## Methods
Patching localises behaviour [@k3].
"""
B_MOVED = """## Circuits
Induction heads copy tokens in small models [@k1].

## Methods
Patching localises behaviour [@k3].

Name movers exist in GPT-2 [@k2].

SAEs find features [@k4].
"""


class R3(unittest.TestCase):
    def test_r3_ac1_ac2_moved_not_lost_and_additions(self):
        ctx = make_ctx()
        d = compare_summaries(ctx, A, B_MOVED, "a", "b")
        t = d["textual"]
        self.assertEqual(len(t["moved"]), 1)
        self.assertEqual(t["removed"], [])
        self.assertEqual([x["text"] for x in t["added"]], ["SAEs find features [@k4]."])
        self.assertIn("R3.classify_changes", ctx.reasoner.tasks())

    def test_r3_no_change_no_model_call_and_provisional_flag(self):
        ctx = make_ctx()
        self.assertEqual(compare_summaries(ctx, A, A, "a", "b")["claim_changes"], [])
        self.assertEqual(ctx.reasoner.calls, [])
        ctx.reasoner.handlers["R3.classify_changes"] = lambda c: {"claim_changes": [
            {"before": "x", "after": "", "section_before": "Circuits", "section_after": "", "change_class": "loss",
             "consequential": True, "note": ""}]}
        d = compare_summaries(ctx, A, B_MOVED.replace("Name movers exist in GPT-2 [@k2].\n\n", ""), "a", "b")
        self.assertTrue(d["claim_changes"][0]["provisional"])


class R5(unittest.TestCase):
    def test_r5_ac5_uncomparable_is_conservative_and_labelled(self):
        src = FakeSources()
        src.no_pdf.add("2401.00001")
        ctx = make_ctx(sources=src)
        archive_paper(ctx, work(1, abstract=""), {}, "new", None)
        out = compare_paper_versions(ctx, P1, "v1", work(1, version=2, abstract=""), None)
        self.assertEqual((out["basis"], out["substantive"]), ("none", True))
        self.assertEqual(ctx.reasoner.calls, [])

    def test_r5_editorial_only_is_not_substantive(self):
        ctx = make_ctx()
        corpus(ctx, 1)
        out = compare_paper_versions(ctx, P1, "v1", work(1, version=2), b"%PDF v2")
        self.assertEqual((out["basis"], out["substantive"]), ("full_text", False))


if __name__ == "__main__":
    unittest.main()
