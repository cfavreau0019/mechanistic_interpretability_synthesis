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


def make_reasoner(cfg: dict, log_path: Path, kind: str | None = None) -> Reasoner:
    kind = kind or cfg["reasoner"]
    if kind == "claude_code":
        from .claude_code import ClaudeCodeReasoner
        cc = cfg["claude_code"]
        return ClaudeCodeReasoner(log_path, model=cc["model"], executable=cc["executable"], timeout_s=cc["timeout_s"])
    if kind == "api":
        from .reasoner import ClaudeReasoner
        return ClaudeReasoner(log_path, model=cfg["model"])
    raise ValueError(f"unknown reasoner {kind!r} (expected 'claude_code' or 'api')")


def build(root: Path, reasoner: Reasoner | None = None, sources: Sources | None = None,
          reasoner_kind: str | None = None) -> Ctx:
    repo = Repo(Path(root).resolve())
    cfg = config_mod.load(repo.config_file)
    state = State(repo.state_dir / "state.json")
    if reasoner is None:
        reasoner = make_reasoner(cfg, repo.state_dir / "llm_calls.jsonl", reasoner_kind)
    if sources is None:
        sources = Sources(categories=cfg["discovery"]["arxiv_categories"])
    return Ctx(repo, state, reasoner, sources, cfg)
