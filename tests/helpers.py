"""Test doubles: in-memory literature sources and a scripted LLM with tunable judgments."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

from workflows.common.llm import ScriptedLLM
from workflows.common.repo import Repo
from workflows.common.sources import SourceError, record

FAKE_PDF = b"%PDF-1.4\n% test document\n"


def paper(arxiv_id: str, title: str, version: str = "v1", abstract: str | None = None, **kw) -> dict:
    return record(title=title, authors=["A. Author"], abstract=abstract or f"We study {title.lower()}.",
                  year=2024, published="2024-01-01", arxiv_id=arxiv_id, arxiv_version=version,
                  pdf_url=f"https://arxiv.org/pdf/{arxiv_id}{version}", publication_status="preprint",
                  source="fake", **kw)


class FakeSource:
    name = "fake"

    def __init__(self, records: list[dict]):
        self.records = records
        self.fail = False

    def search(self, query, limit, since=None):
        if self.fail:
            raise SourceError("source unreachable")
        return [dict(r) for r in self.records]


def fetch_pdf(url: str) -> bytes:
    return FAKE_PDF


def ids(pattern: str, text: str) -> list[str]:
    return re.findall(pattern, text)


def source_ids(text: str) -> list[str]:
    return re.findall(r'<source id="([^"]+)">', text)


class Script:
    """Knobs read by the scripted handlers. Mutate between runs to steer branches."""

    def __init__(self):
        self.verdict = "approve"
        self.findings: list[dict] = []            # W4 dimension-E findings
        self.triage = "implement"                 # W5 disposition for every recommendation
        self.validate = "yes"                     # W6 judgment for every criterion
        self.substantive = True                   # R5
        self.fail_on: str | None = None           # task name that raises

    def llm(self) -> ScriptedLLM:
        h = {name[2:]: getattr(self, name) for name in dir(self) if name.startswith("h_")}
        wrapped = {k: self._guard(k, f) for k, f in h.items()}
        return ScriptedLLM(wrapped)

    def _guard(self, task, f):
        def g(text):
            if self.fail_on == task:
                raise RuntimeError(f"injected failure in {task}")
            return f(text)
        return g

    # ---- W1 ----
    def h_w1_screen(self, t):
        items = re.findall(r"id=(\d+)\ntitle: (.*)", t)
        return {"items": [{"id": i, "possibly_relevant": "no" if "UNRELATED" in title else "yes", "reason": "r"}
                          for i, title in items]}

    def h_w1_assess(self, t):
        title = re.search(r"Title: (.*)", t).group(1)
        border = "BORDERLINE" in title
        return {"mi_relevancy_score": 5 if border else 8, "determination": "borderline" if border else "relevant",
                "contribution_types": ["empirical_mechanism"], "directness": 8, "mechanistic_specificity": 8,
                "scientific_utility": 7, "basis": f"studies internal mechanisms ({title})", "uncertainty": "none"}

    def h_r5_compare_versions(self, t):
        return {"substantive": self.substantive, "changes": [], "basis": "scripted"}

    # ---- R1 / W3 ----
    def h_r1_extract(self, t):
        m = re.search(r"Paper: (.*) \(([^,]+), (v\d+)\)", t)
        return {"context": {"research_questions": [], "assumptions": [], "models_checkpoints": ["GPT-2 small"],
                            "datasets_tasks": [], "methods": ["activation patching"]},
                "findings": [{"id": "f1", "statement": f"finding of {m.group(2)}", "kind": "empirical",
                              "conditions": "GPT-2 small", "quantitative": "", "locator": "§2",
                              "evidence_types": ["intervention"], "strength": "moderate", "status": "demonstrated",
                              "critique": ""}],
                "limitations": ["single model"], "negative_results": [], "alternative_explanations": [],
                "generalization_bounds": ["GPT-2 small only"], "relations": []}

    def h_w3_organize(self, t):
        pids = re.findall(r"^(\S+) \(", t, re.M)
        return {"sections": [{"title": "Mechanisms", "scope": "circuits", "paper_ids": pids, "subsections": []}],
                "rationale": "single theme"}

    def h_w3_compose_section(self, t):
        pids = [p for p in source_ids(t)]
        body = " ".join(f"Activation patching in GPT-2 small shows components implementing {p} [@{p}, §2]." for p in pids)
        return {"markdown": body, "omitted": []}

    def h_w3_relate(self, t):
        paths = re.findall(r"^- (.+?): ", t, re.M)
        target = next((p for p in paths if ">" in p), paths[0])
        return {"contributions": [{"finding_ids": ["f1"], "relation": "extends", "weight": "major",
                                   "target_section": target, "structural_fit": "fits", "new_section_title": "",
                                   "challenged_claim": "", "disagreement": {"nature": "none", "explanation": ""},
                                   "rationale": "extends existing finding"}]}

    def h_w3_integrate_section(self, t):
        body = re.search(r'<source id="section">\n(.*?)\n</source>', t, re.S).group(1)
        pids = [p for p in source_ids(t) if p != "section"]
        add = " ".join(f"Patching experiments in GPT-2 small show a further mechanism reported in {p} [@{p}, §2]." for p in pids)
        return {"markdown": (body + "\n\n" + add).strip(),
                "changes": [{"change": f"added {p}", "justification": "new evidence", "prior_knowledge_effect": "none"}
                            for p in pids]}

    # ---- R2 / R3 / W4 ----
    def h_r3_classify_changes(self, t):
        out = []
        for cid, kind in re.findall(r"id=(c\d+) kind=(\w+)", t):
            cls = {"added": "addition", "removed": "loss"}.get(kind, "refinement")
            out.append({"id": cid, "semantic_class": cls, "meaning_changed": True, "cosmetic": False,
                        "consequential": kind != "added", "explanation": "scripted"})
        return {"changes": out}

    def h_r2_check_support(self, t):
        out = []
        for cid, claim in re.findall(r"id=(k\d+) locator=[^:]*: (.*)", t):
            bad = "PROVES" in claim
            out.append({"id": cid, "verdict": "overstated" if bad else "supported",
                        "problem": "causal overstatement" if bad else ""})
        return {"claims": out}

    def h_r2_uncited(self, t):
        return {"sentences": [{"id": i, "needs_citation": False, "reason": ""} for i in ids(r"id=(u\d+)", t)]}

    def h_w4_coverage(self, t):
        return {"papers": [{"paper_id": p, "represented": "adequately", "missing": ""} for p in source_ids(t)]}

    def _dim(self, t):
        return {"assessment": "Scripted assessment.", "findings": []}

    h_w4_dim_A = h_w4_dim_B = h_w4_dim_D = _dim

    def h_w4_dim_E(self, t):
        return {"assessment": "Scripted overall assessment.", "findings": list(self.findings)}

    def h_w4_dim_C(self, t):
        return {"assessment": "Scripted preservation assessment.", "changes": [], "findings": []}

    def h_w4_consolidate(self, t):
        raw = json.loads(re.search(r'<source id="findings">\n(.*)\n</source>', t, re.S).group(1))
        return {"recommendations": [{"source_ids": [f["id"]], **{k: f[k] for k in
                ("affected_content", "problem", "rationale", "intended_fix", "severity")}} for f in raw]}

    def h_w4_verdict(self, t):
        return {"verdict": self.verdict, "justification": "scripted", "refinement_can_resolve": True}

    # ---- W5 / W6 ----
    def h_w5_triage(self, t):
        return {"dispositions": [{"id": i, "disposition": self.triage, "rationale": "scripted",
                                  "implications_for_approval": ""} for i in sorted(set(ids(r'"id": "(REC-\d+-\d+)"', t)))]}

    def h_w5_apply(self, t):
        cand = re.search(r'<source id="candidate">\n(.*?)\n</source>', t, re.S).group(1)
        recs = sorted(set(ids(r'"id": "(REC-\d+-\d+)"', t)))
        return {"markdown": cand.rstrip() + "\n\nThe evidence is limited to GPT-2 small [@" +
                re.search(r"\[@([^\],;]+)", cand).group(1) + "].\n",
                "applied": [{"id": r, "where": "end", "what": "added qualification"} for r in recs]}

    def h_w6_validate(self, t):
        from workflows.W6_validate_and_finalize.workflow_w6 import CRITERIA
        return {"criteria": [{"criterion": c, "passes": self.validate, "evidence": "scripted"} for c, _ in CRITERIA]}


def temp_repo() -> Repo:
    return Repo(Path(tempfile.mkdtemp(prefix="mi-synth-test-")))
