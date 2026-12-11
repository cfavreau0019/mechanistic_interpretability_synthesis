"""Repository layout and naming conventions (spec §3)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Repo:
    root: Path

    @property
    def papers(self) -> Path:
        return self.root / "papers"

    @property
    def summary(self) -> Path:
        return self.root / "summary"

    @property
    def state_dir(self) -> Path:
        return self.root / "state"

    @property
    def cache(self) -> Path:
        return self.root / ".cache"

    @property
    def config_file(self) -> Path:
        return self.root / "config" / "system.json"

    # --- summary artifacts (§3.2) ---
    @property
    def canonical(self) -> Path:
        return self.summary / "research_summary.md"

    def candidate(self, n: int, refined: bool = False) -> Path:
        return self.summary / f"research_summary_version{n}{'b' if refined else ''}.md"

    def evaluation(self, n: int) -> Path:
        return self.summary / f"evaluation_version{n}.md"

    # --- state-side artifacts ---
    def evaluation_json(self, n: int) -> Path:
        return self.state_dir / "evaluations" / f"version{n}.json"

    def synthesis_notes(self, n: int) -> Path:
        return self.state_dir / "synthesis_notes" / f"version{n}.json"

    def extraction(self, paper_id: str, version: str) -> Path:
        return self.state_dir / "extractions" / f"{paper_id}@{version}.json"

    def paper_dir(self, paper_id: str) -> Path:
        return self.papers / paper_id

    def cached_pdf(self, paper_id: str, version: str) -> Path:
        return self.cache / "pdf" / f"{paper_id}@{version}.pdf"


VERSION_FILE_RE = re.compile(r"^research_summary_version(\d+)(b?)\.md$")


def numbers_in_summary_dir(repo: Repo) -> set[int]:
    """Every version number present on disk, used so N is never reused (T2.5)."""
    found: set[int] = set()
    if repo.summary.exists():
        for p in repo.summary.iterdir():
            m = VERSION_FILE_RE.match(p.name) or re.match(r"^evaluation_version(\d+)\.md$", p.name)
            if m:
                found.add(int(m.group(1)))
    return found


def make_paper_id(arxiv_id: str | None, doi: str | None, s2_id: str | None) -> str:
    if arxiv_id:
        return "arxiv_" + re.sub(r"[^0-9A-Za-z.]+", "_", arxiv_id)
    if doi:
        return "doi_" + re.sub(r"[^0-9A-Za-z.]+", "_", doi.lower()).strip("_")
    if s2_id:
        return "s2_" + re.sub(r"[^0-9A-Za-z]+", "", s2_id)
    raise ValueError("a work needs at least one persistent identifier")
