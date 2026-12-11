"""W2_establish_synthesis_baseline: decide mode, baseline, input set and version number (spec §6.1)."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..common import fsutil
from ..common.context import Ctx, WorkflowError
from ..common.paths import numbers_in_summary_dir


@dataclass
class Baseline:
    mode: str                               # initial | incremental | noop
    baseline: dict | None = None            # {"n": int, "file": str} of the latest approved version
    input_set: list[dict] = field(default_factory=list)  # [{"paper_id", "version"}]
    n: int | None = None
    restored_canonical: bool = False


def establish_synthesis_baseline(ctx: Ctx) -> Baseline:
    st, repo = ctx.state, ctx.repo

    # T2.1 locate_latest_approved_version (state is authoritative: see common/ARCHITECTURE.md)
    latest = st.latest_approved()
    restored = False
    if latest:
        n, fname = latest
        approved_path = repo.summary / fname
        if not approved_path.exists():
            raise WorkflowError(f"state records {fname} as approved but the file is missing")
        approved = approved_path.read_text(encoding="utf-8")
        # T2.2 check_canonical_summary_integrity
        canonical_ok = repo.canonical.exists() and repo.canonical.read_text(encoding="utf-8") == approved
        if not canonical_ok:
            # T2.3 restore_canonical_from_approved_version (no re-synthesis)
            fsutil.write_text(repo.canonical, approved)
            restored = True
            st.log_op("T2.3_restore_canonical", "ok", f"restored from {fname}")

    if not latest:
        mode, base = "initial", None
        input_ids = sorted(pid for pid, p in st.papers.items()
                           if st.candidates.get(pid, {}).get("status") in ("accepted", "accepted_provisional"))
    else:
        mode, base = "incremental", {"n": latest[0], "file": latest[1]}
        # T2.4 collect_unintegrated_papers: pending covers new, substantive revisions and inputs of failed cycles
        input_ids = [pid for pid in st.pending_papers()
                     if st.candidates.get(pid, {}).get("status") in ("accepted", "accepted_provisional")]

    input_set = [{"paper_id": pid, "version": st.papers[pid]["current_version"]} for pid in input_ids]
    if not input_set:
        return Baseline("noop", base, [], None, restored)

    # T2.5 allocate_next_version_number (never reused: state and files both consulted)
    n = max(st.used_numbers() | numbers_in_summary_dir(repo) | {0}) + 1
    return Baseline(mode, base, input_set, n, restored)
