"""W2_establish_synthesis_baseline: deterministic choice of mode, baseline, input set and N."""
from __future__ import annotations

from dataclasses import dataclass, field

from workflows.common.repo import Repo
from workflows.common.state import State

ACCEPTED = ("accepted", "accepted_provisional")


class BaselineError(RuntimeError):
    """The latest approved version cannot be determined consistently."""


@dataclass
class Baseline:
    mode: str                                   # initial | incremental | noop
    baseline: dict | None = None                # {"number": N, "file": "summary/..."}
    input_set: list[str] = field(default_factory=list)
    n: int | None = None
    restored: bool = False
    notes: list[str] = field(default_factory=list)


def run(repo: Repo, state: State) -> Baseline:
    notes: list[str] = []

    # T2.1 locate latest approved version
    approved = state.approved_versions()
    latest = approved[-1] if approved else None
    baseline = None
    if latest:
        rel = latest.get("approved_file")
        if not rel or not (repo.root / rel).exists():
            raise BaselineError(f"approved version {latest['number']} has no readable file ({rel!r})")
        baseline = {"number": latest["number"], "file": rel}

    # T2.2 check canonical integrity; T2.3 restore without re-synthesis
    restored = False
    if baseline:
        want = repo.read(repo.root / baseline["file"])
        have = repo.read(repo.canonical) if repo.canonical.exists() else None
        if have != want:
            repo.write(repo.canonical, want)
            restored = True
            why = "missing" if have is None else "did not match the latest approved version"
            notes.append(f"research_summary.md {why}; restored from {baseline['file']}")
            state.event("canonical_restored", source=baseline["file"], reason=why)
    elif repo.canonical.exists():
        notes.append("research_summary.md exists but state records no approved version; left untouched "
                     "(not treated as a baseline)")

    accepted = sorted(pid for pid, p in state.papers.items()
                      if state.candidates.get(pid, {}).get("status") in ACCEPTED)
    if baseline is None:
        mode, input_set = "initial", accepted
    else:
        mode = "incremental"
        # T2.4 unintegrated: pending (new + substantive revisions, marked by W1) and inputs of failed,
        # rejected or incomplete cycles (which W6 never marked integrated, so they are still pending).
        input_set = [pid for pid in accepted if state.papers[pid].get("integration_status") != "integrated"]
    if not input_set:
        mode = "noop"

    n = None
    if mode != "noop":                                                         # T2.5 never reuse N
        used = {int(k) for k in state.versions} | repo.existing_version_numbers()
        n = max(used, default=0) + 1
    return Baseline(mode, baseline, input_set if mode != "noop" else [], n, restored, notes)
