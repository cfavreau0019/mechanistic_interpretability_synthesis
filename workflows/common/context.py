"""Execution context passed to every workflow, plus the shared error type."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import config as config_mod
from .paths import Repo
from .reasoner import Reasoner
from .sources import Sources
from .state import State


class WorkflowError(Exception):
    """An expected, recorded failure of a workflow or task."""


@dataclass
class Ctx:
    repo: Repo
    state: State
    reasoner: Reasoner
    sources: Sources
    config: dict

    def effort(self, task: str) -> str:
        return self.config["effort"].get(task, "high")


def build(root: Path, reasoner: Reasoner | None = None, sources: Sources | None = None) -> Ctx:
    repo = Repo(Path(root).resolve())
    cfg = config_mod.load(repo.config_file)
    state = State(repo.state_dir / "state.json")
    if reasoner is None:
        from .reasoner import ClaudeReasoner
        reasoner = ClaudeReasoner(repo.state_dir / "llm_calls.jsonl", model=cfg["model"])
    if sources is None:
        sources = Sources(categories=cfg["discovery"]["arxiv_categories"])
    return Ctx(repo, state, reasoner, sources, cfg)
