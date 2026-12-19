"""End-to-end scenarios for W0 and the workflows it calls (scripted LLM, in-memory sources).

Each test names the acceptance criteria it evidences.
"""
import json
import unittest

from tests.helpers import FakeSource, Script, fetch_pdf, paper, temp_repo
from workflows.W0_run_synthesis_cycle import workflow_w0 as W0

P1 = paper("2401.00001", "Induction heads in small transformers")
P2 = paper("2401.00002", "Sparse autoencoder features in GPT-2")
P_OFF = paper("2401.00003", "UNRELATED image compression codec")
P_BORDER = paper("2401.00004", "BORDERLINE behavioural probing study")
P3 = paper("2402.00005", "A circuit for indirect object identification")


def run(repo, script, src):
    return W0.run(repo, script.llm(), {"fake": src}, fetch_pdf=fetch_pdf)


def files(repo):
    return sorted(p.relative_to(repo.root).as_posix() for p in repo.root.rglob("*")
                  if p.is_file() and "state" not in p.parts and "cache" not in p.parts)


class CycleTests(unittest.TestCase):
    def setUp(self):
        self.repo = temp_repo()
        self.script = Script()
        self.src = FakeSource([P1, P2, P_OFF, P_BORDER])

    def state(self):
        return self.repo.load_state()

    def test_initial_cycle_approves_and_integrates(self):  # W0-AC1, W1-AC4/7/9, W2-AC1, W6-AC5/6/8
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "approved:summary/research_summary_version1.md")
        self.assertEqual(r["mode"], "initial")
        st = self.state()
        status = {pid: c["status"] for pid, c in st.candidates.items()}
        self.assertEqual(status, {"arxiv-2401.00001": "accepted", "arxiv-2401.00002": "accepted",
                                  "arxiv-2401.00003": "rejected", "arxiv-2401.00004": "deferred"})
        self.assertTrue(st.candidates["arxiv-2401.00003"]["assessment"]["provisional"])
        self.assertEqual({p: v["integration_status"] for p, v in st.papers.items()},
                         {"arxiv-2401.00001": "integrated", "arxiv-2401.00002": "integrated"})
        canonical = self.repo.read(self.repo.canonical)
        self.assertEqual(canonical, self.repo.read(self.repo.candidate_file(1)))
        self.assertEqual(st.version(1)["status"], "approved")
        self.assertEqual(st.version(1)["approved_file"], "summary/research_summary_version1.md")
        report = self.repo.read(self.repo.evaluation_file(1))
        for heading in ("## A.", "## B.", "## C.", "## D.", "## E.", "## Verdict", "## Final validation (W6)"):
            self.assertIn(heading, report)
        ops = [o["op"] for o in r["operations"]]
        self.assertEqual(ops, ["W1", "W2", "W3", "W4", "W6"])

    def test_rerun_without_new_literature_is_noop(self):  # W0-AC5, W1-AC3, W2-AC1, X4
        run(self.repo, self.script, self.src)
        before = files(self.repo)
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "noop")
        self.assertEqual(files(self.repo), before)
        self.assertEqual(len(self.state().runs), 2)
        self.assertEqual([o["op"] for o in r["operations"]], ["W1", "W2"])

    def test_incremental_refine_produces_b_and_approves_it(self):  # W0-AC1, W3-AC5, W5-AC1/5, W6-AC1/2
        run(self.repo, self.script, self.src)
        self.src.records.append(P3)
        self.script.verdict = "refine"
        self.script.findings = [{"affected_content": "Mechanisms", "problem": "missing qualification",
                                 "rationale": "scope", "intended_fix": "add scope", "severity": "consequential"}]
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["mode"], "incremental")
        self.assertEqual(r["outcome"], "approved:summary/research_summary_version2b.md")
        st = self.state()
        self.assertEqual(st.version(2)["input_papers"], ["arxiv-2402.00005"])
        v1 = self.repo.read(self.repo.candidate_file(1))
        v2 = self.repo.read(self.repo.candidate_file(2))
        self.assertTrue(all(line in v2 for line in v1.splitlines() if line.strip()), "baseline content preserved")
        self.assertTrue(self.repo.candidate_file(2).exists() and self.repo.candidate_file(2, True).exists())
        self.assertEqual(self.repo.read(self.repo.canonical), self.repo.read(self.repo.candidate_file(2, True)))
        report = self.repo.read(self.repo.evaluation_file(2))
        self.assertIn("## Comparison with the previous approved summary", report)
        self.assertIn("## Refinement dispositions (W5)", report)
        self.assertIn("### Refined vs original candidate", report)
        self.assertIn("### Refined vs previous approved", report)
        self.assertEqual(st.papers["arxiv-2402.00005"]["integrated_version"], 2)

    def test_reject_keeps_previous_canonical_and_pending(self):  # W0-AC1/6/7, sketch T0.7 on reject (I1)
        run(self.repo, self.script, self.src)
        canonical = self.repo.read(self.repo.canonical)
        self.src.records.append(P3)
        self.script.verdict = "reject"
        self.script.findings = [{"affected_content": "x", "problem": "fabricated result", "rationale": "r",
                                 "intended_fix": "f", "severity": "consequential"}]
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "rejected_at_evaluation:v2")
        self.assertEqual([o["op"] for o in r["operations"]], ["W1", "W2", "W3", "W4", "W5"])
        st = self.state()
        self.assertEqual(st.version(2)["status"], "rejected")
        self.assertEqual(st.version(2)["stage"], "evaluation")
        self.assertEqual(self.repo.read(self.repo.canonical), canonical)
        self.assertEqual(st.papers["arxiv-2402.00005"]["integration_status"], "pending")
        self.assertIn("rejected at evaluation", self.repo.read(self.repo.evaluation_file(2)))
        # the next run retries with the same input and a fresh version number (sketch Q5)
        self.script.verdict, self.script.findings = "approve", []
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["version"], 3)
        self.assertEqual(self.state().version(3)["input_papers"], ["arxiv-2402.00005"])

    def test_initial_reject_leaves_no_canonical(self):  # W0-AC6, W6-AC7
        self.script.verdict = "reject"
        run(self.repo, self.script, self.src)
        self.assertFalse(self.repo.canonical.exists())

    def test_validation_failure_is_not_approved(self):  # W6-AC7, T6.7
        self.script.validate = "no"
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "not_approved:v1")
        st = self.state()
        self.assertEqual((st.version(1)["status"], st.version(1)["stage"]), ("rejected", "validation"))
        self.assertFalse(self.repo.canonical.exists())
        self.assertTrue(all(p["integration_status"] == "pending" for p in st.papers.values()))

    def test_w1_failure_is_non_fatal(self):  # W0-AC2, W1-AC2
        run(self.repo, self.script, self.src)
        st = self.state()
        st.papers["arxiv-2401.00002"]["integration_status"] = "pending"   # simulate work left pending
        st.save()
        self.src.fail = True
        r = run(self.repo, self.script, self.src)
        self.assertTrue(any("search failed" in l for l in r["limitations"]))
        self.assertEqual(r["mode"], "incremental")
        self.assertEqual(self.state().version(2)["input_papers"], ["arxiv-2401.00002"])

    def test_injected_failure_is_contained_and_reconciled(self):  # W0-AC3/4, X1
        run(self.repo, self.script, self.src)
        canonical = self.repo.read(self.repo.canonical)
        self.src.records.append(P3)
        self.script.fail_on = "w4_dim_B"
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "incomplete")
        st = self.state()
        self.assertEqual(st.version(2)["status"], "incomplete")
        self.assertEqual(self.repo.read(self.repo.canonical), canonical)
        self.assertEqual(st.papers["arxiv-2402.00005"]["integration_status"], "pending")
        self.assertTrue(self.repo.candidate_file(2).exists(), "partial candidate kept as history")
        self.script.fail_on = None
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["version"], 3, "version numbers are never reused")
        self.assertEqual(r["outcome"], "approved:summary/research_summary_version3.md")

    def test_interrupted_run_is_reconciled(self):  # W0-AC4 (process killed mid-cycle)
        run(self.repo, self.script, self.src)
        st = self.state()
        st.set_version_status(2, "draft", run_id="run-dead", input_papers=["arxiv-2401.00001"])
        st.save()
        r = run(self.repo, self.script, self.src)
        st = self.state()
        self.assertEqual(st.version(2)["status"], "incomplete")
        self.assertEqual(r["outcome"], "noop")

    def test_run_record_is_sufficient(self):  # W0-AC8
        r = run(self.repo, self.script, self.src)
        for key in ("mode", "version", "operations", "limitations", "outcome", "events", "started", "ended"):
            self.assertIn(key, r)
        self.assertTrue(any(e["kind"] == "version_status" for e in r["events"]))

    def test_canonical_restored_when_deleted(self):  # W2-AC3
        run(self.repo, self.script, self.src)
        text = self.repo.read(self.repo.canonical)
        self.repo.canonical.unlink()
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "noop")
        self.assertEqual(self.repo.read(self.repo.canonical), text)

    def test_revision_reintegrated_only_if_substantive(self):  # W1-AC8/9, R5
        run(self.repo, self.script, self.src)
        self.src.records[0] = paper("2401.00001", P1["title"], version="v2")
        self.script.substantive = False
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["outcome"], "noop")
        st = self.state()
        meta = json.loads((self.repo.paper_dir("arxiv-2401.00001") / "metadata.json").read_text())
        self.assertEqual(sorted(meta["versions"]), ["v1", "v2"])
        self.assertEqual(meta["versions"]["v2"]["revision_of"], "v1")
        self.src.records[0] = paper("2401.00001", P1["title"], version="v3")
        self.script.substantive = True
        r = run(self.repo, self.script, self.src)
        self.assertEqual(r["mode"], "incremental")
        self.assertEqual(self.state().version(2)["input_papers"], ["arxiv-2401.00001"])


if __name__ == "__main__":
    unittest.main()
