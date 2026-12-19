"""Repository layout and artifact naming (SPECIFICATION §3)."""
from __future__ import annotations

import re
from pathlib import Path

from .state import State, atomic_write_text

_VERSION_FILE = re.compile(r"^research_summary_version(\d+)(b?)\.md$")
_EVAL_FILE = re.compile(r"^evaluation_version(\d+)\.md$")


class Repo:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.papers_dir = self.root / "papers"
        self.summary_dir = self.root / "summary"
        self.state_dir = self.root / "state"
        self.cache_dir = self.root / "cache"  # never committed: non-redistributable full texts

    # ---- summary artifacts -----------------------------------------
    @property
    def canonical(self) -> Path:
        return self.summary_dir / "research_summary.md"

    def candidate_file(self, n: int, refined: bool = False) -> Path:
        return self.summary_dir / f"research_summary_version{n}{'b' if refined else ''}.md"

    def evaluation_file(self, n: int) -> Path:
        return self.summary_dir / f"evaluation_version{n}.md"

    def notes_file(self, n: int) -> Path:
        return self.state_dir / "synthesis_notes" / f"version{n}.json"

    def existing_version_numbers(self) -> set[int]:
        nums: set[int] = set()
        if self.summary_dir.exists():
            for f in self.summary_dir.iterdir():
                m = _VERSION_FILE.match(f.name) or _EVAL_FILE.match(f.name)
                if m:
                    nums.add(int(m.group(1)))
        return nums

    # ---- papers -----------------------------------------------------
    def paper_dir(self, paper_id: str) -> Path:
        return self.papers_dir / paper_id

    def cache_pdf(self, paper_id: str, version: str) -> Path:
        return self.cache_dir / paper_id / f"{version or 'v0'}.pdf"

    def paper_pdf(self, paper_id: str, version: str) -> Path | None:
        """Full text for reading: repository copy if redistributable, else local cache."""
        for p in (self.paper_dir(paper_id) / "versions" / (version or "v0") / "paper.pdf",
                  self.cache_pdf(paper_id, version)):
            if p.exists():
                return p
        return None

    # ---- state ------------------------------------------------------
    def load_state(self) -> State:
        return State(self.state_dir / "state.json")

    def write(self, path: Path, text: str) -> None:
        atomic_write_text(path, text)

    def read(self, path: Path) -> str:
        return Path(path).read_text(encoding="utf-8")
