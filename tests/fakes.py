"""Offline fakes for the reasoner and the literature sources, plus helpers to build a temporary repository."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

from workflows.common import config as config_mod
from workflows.common.context import Ctx
from workflows.common.paths import Repo
from workflows.common.sources import SourceError, Work
from workflows.common.state import State

DOC_RE = re.compile(r'<document label="([^"]*)">\n(.*)\n</document>', re.S)


def docs(content: list[dict]) -> dict[str, str]:
    out = {}
    for b in content:
        if b.get("type") == "text":
            for m in DOC_RE.finditer(b["text"]):
                out[m.group(1)] = m.group(2)
    return out


def doc_json(content, prefix):
    for label, body in docs(content).items():
        if label.startswith(prefix):
            return json.loads(body)
    return None


def doc_text(content, prefix):
    return next((body for label, body in docs(content).items() if label.startswith(prefix)), None)


def all_text(content) -> str:
    return "\n".join(b.get("text", "") for b in content)


class FakeReasoner:
    """Task-keyed canned behaviour; individual tests override handlers via `handlers[task] = fn`."""

    def __init__(self, scores: dict[str, int] | None = None):
        self.calls: list[tuple[str, list[dict]]] = []
        self.scores = scores or {}
        self.handlers = {
            "T1.8.screen": self._assess, "T1.8.assess": self._assess,
            "R5.compare_versions": lambda c: {"changes": [], "substantive": False, "summary": "editorial only"},
            "R1.extract": self._extract,
            "T3.1.organize": self._organize, "T3.2.compose": self._compose,
            "T3.4.relate": self._relate, "T3.5.disagreement": lambda c: {
                "nature": "different_conditions", "explanation": "x", "suggested_framing": "y"},
            "T3.6.integrate": self._integrate, "T3.7.place": lambda c: {"placements": []},
            "R2.check_support": self._support, "R2.uncited": lambda c: {"uncited": []},
            "R3.classify_changes": lambda c: {"claim_changes": [
                {"before": "", "after": "new claim", "section_before": "", "section_after": "Core findings",
                 "change_class": "addition", "consequential": True, "note": "added"}]},
            "T4.2.coverage": lambda c: {"represented": "(no passage cites this paper)" not in all_text(c),
                                        "missing_contributions": [], "misrepresentations": [], "note": ""},
            "T4.3.contribution": self._dim, "T4.4.placement": self._dim, "T4.6.structure": self._dim,
            "T4.5.preservation": lambda c: {"assessment": "Prior knowledge preserved.", "changes": [], "issues": []},
            "T4.7-9.overall": lambda c: {"overall_assessment": "Sound.", "recommendations": [], "verdict": "approve",
                                         "verdict_rationale": "No consequential issues."},
            "T5.1.triage": lambda c: {"dispositions": [{"id": r["id"], "disposition": "implement", "rationale": "ok",
                                                        "precludes_approval": False}
                                                       for r in doc_json(c, "recommendations")]},
            "T5.2.apply": self._apply,
            "T6.2.validate": lambda c: {"criteria": [{"id": f"C{i}", "satisfied": True, "evidence": "ok"}
                                                     for i in range(1, 8)]},
        }

    def json(self, task, system, content, schema, effort="high"):
        self.calls.append((task, content))
        if task not in self.handlers:
            raise AssertionError(f"unexpected reasoner task {task}")
        return self.handlers[task](content)

    def tasks(self) -> list[str]:
        return [t for t, _ in self.calls]

    # ---- default behaviours ----
    def _assess(self, c):
        title = re.search(r"Title: (.*)", all_text(c)).group(1)
        s = self.scores.get(title, 8)
        return {"mi_relevancy_score": s, "determination": "relevant" if s >= 7 else "not_relevant",
                "basis": "fake", "contribution_types": ["empirical_mechanism"], "mechanistic_specificity": "",
                "adjacent_field_distinction": "", "uncertainty": "low"}

    def _extract(self, c):
        key = re.search(r"Citation key: (\S+)", all_text(c)).group(1)
        return {"research_context": {"questions": ["q"], "assumptions": [], "models": ["GPT-2 small"],
                                     "datasets_tasks": ["IOI"], "methods": ["activation patching"]},
                "findings": [{"id": "F1", "statement": f"Finding of {key}", "kind": "empirical",
                              "quantitative": "", "conditions": "GPT-2 small", "locator": "§4",
                              "evidence_types": ["intervention"], "evidence_strength": "moderate",
                              "status": "demonstrated", "critical_note": ""}],
                "limitations": ["single model"], "negative_results": [], "confounds_and_alternatives": [],
                "generalization_bounds": ["GPT-2 small only"], "relations": [], "contribution_summary": key}

    def _organize(self, c):
        ids = [d["paper_id"] for d in doc_json(c, "paper digests")]
        return {"sections": [{"heading": "Core findings", "scope": "all", "paper_ids": ids}], "rationale": "fake"}

    def _compose(self, c):
        papers = doc_json(c, "papers for this section")
        return {"markdown": "\n\n".join(f"In GPT-2 small, a circuit was identified [@{p['paper_id']}, §4]."
                                        for p in papers), "not_represented": []}

    def _relate(self, c):
        heading = re.search(r"^## (.+)$", doc_text(c, "current summary"), re.M).group(1)
        return {"contributions": [{"finding_ids": ["F1"], "summary": "s", "relation": "extends", "weight": "moderate",
                                   "target_section": heading, "challenged_claim": "", "challenged_keys": [],
                                   "placement_note": ""}]}

    def _integrate(self, c):
        body = doc_text(c, "current section")
        items = doc_json(c, "contributions to integrate")
        add = "\n\n".join(f"This was extended in further work [@{i['paper_id']}, §4]." for i in items)
        return {"markdown": body.rstrip() + "\n\n" + add + "\n",
                "changes": [{"kind": "extended", "description": "d", "justification": "j",
                             "keys": [i["paper_id"] for i in items]}]}

    def _support(self, c):
        claims = doc_json(c, "claims citing")
        return {"checks": [{"index": x["index"], "support": "supported", "issue": "none", "explanation": ""}
                           for x in claims]}

    def _dim(self, c):
        return {"assessment": "Assessment text.", "issues": []}

    def _apply(self, c):
        cand = doc_text(c, "candidate")
        recs = doc_json(c, "recommendations to implement")
        return {"markdown": cand.rstrip() + "\n\nA clarification was added [@" +
                re.search(r"\[@([^,\]]+)", cand).group(1) + "].\n",
                "applied": [{"id": r["id"], "change": "clarified", "location": "Core findings"} for r in recs]}


def work(n: int, version: int = 1, title: str | None = None, **kw) -> Work:
    arxiv = f"2401.{n:05d}"
    fields = dict(title=title or f"Paper number {n}", authors=[f"Author {n}"], year=2024,
                  abstract=f"Abstract of paper {n}.", arxiv_id=arxiv, arxiv_version=version,
                  publication_status="preprint", pdf_url=f"https://arxiv.org/pdf/{arxiv}v{version}",
                  landing_url=f"https://arxiv.org/abs/{arxiv}v{version}", source="arxiv")
    fields.update(kw)
    return Work(**fields)


class FakeSources:
    names = ("arxiv",)

    def __init__(self, works: list[Work] | None = None, licence: str | None = "cc-by"):
        self.works = list(works or [])
        self.licence = licence
        self.fail_search: set[str] = set()
        self.no_pdf: set[str] = set()
        self.calls: list[str] = []

    def search(self, source, query, since, limit):
        self.calls.append(f"search:{source}")
        if source in self.fail_search:
            raise SourceError(f"{source} down")
        out = []
        for w in self.works:
            c = Work.from_dict(w.to_dict())
            c.found_via = f"search:{source}:{query}"
            out.append(c)
        return out

    def lookup_arxiv(self, arxiv_id):
        return next((Work.from_dict(w.to_dict()) for w in self.works if w.arxiv_id == arxiv_id), None)

    def expand(self, work, limit):
        return []

    def get_pdf(self, work, max_bytes):
        if work.arxiv_id in self.no_pdf:
            return None
        return f"%PDF-1.4 fake {work.arxiv_id} v{work.arxiv_version}".encode()

    def get_license(self, work):
        return self.licence

    def get_bibtex(self, work):
        return f"@misc{{{work.arxiv_id}, title={{{work.title}}}}}"


def make_ctx(root: Path | None = None, reasoner=None, sources=None, **config_overrides) -> Ctx:
    root = Path(root or tempfile.mkdtemp(prefix="mi-test-"))
    repo = Repo(root)
    cfg = config_mod.load(None)
    cfg["discovery"].update(queries=["q"], sources=["arxiv"], seed_works=[])
    for k, v in config_overrides.items():
        cfg[k] = v
    return Ctx(repo, State(repo.state_dir / "state.json"), reasoner or FakeReasoner(), sources or FakeSources(), cfg)
