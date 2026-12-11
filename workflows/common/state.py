"""Persistent state kept between runs (sketch `state` block; spec §4, §10).

One JSON document, saved atomically. Mutations happen in memory; callers decide when to `save()`.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import fsutil

SCHEMA_VERSION = 1
IN_PROGRESS = ("draft", "evaluated", "refined")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _empty() -> dict:
    return {"schema_version": SCHEMA_VERSION, "candidates": {}, "papers": {}, "versions": {}, "runs": [],
            "extractions": {}}


class State:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = fsutil.read_json(self.path) or _empty()
        for key, value in _empty().items():
            self.data.setdefault(key, value)

    # ---- collections -------------------------------------------------------
    @property
    def candidates(self) -> dict:
        return self.data["candidates"]

    @property
    def papers(self) -> dict:
        return self.data["papers"]

    @property
    def versions(self) -> dict:
        return self.data["versions"]

    @property
    def runs(self) -> list:
        return self.data["runs"]

    @property
    def extractions(self) -> dict:
        return self.data["extractions"]

    def save(self) -> None:
        fsutil.write_json(self.path, self.data)

    # ---- versions ------------------------------------------------------------
    def version(self, n: int) -> dict:
        return self.versions[str(n)]

    def latest_approved(self) -> tuple[int, str] | None:
        """(N, approved file name) of the highest-numbered approved version (T2.1)."""
        approved = [(int(n), v["approved_file"]) for n, v in self.versions.items() if v.get("status") == "approved"]
        return max(approved) if approved else None

    def used_numbers(self) -> set[int]:
        return {int(n) for n in self.versions}

    def set_version_status(self, n: int, status: str, **fields) -> None:
        v = self.versions.setdefault(str(n), {})
        v["status"] = status
        v.setdefault("history", []).append({"status": status, "at": now(), "run_id": self.current_run_id()})
        v.update(fields)

    # ---- candidates and papers -------------------------------------------------
    def set_candidate_status(self, paper_id: str, status: str, note: str = "") -> None:
        c = self.candidates[paper_id]
        c["status"] = status
        c.setdefault("history", []).append({"status": status, "at": now(), "run_id": self.current_run_id(),
                                            "note": note})

    def pending_papers(self) -> list[str]:
        return sorted(pid for pid, p in self.papers.items() if p.get("integration_status") == "pending")

    # ---- runs ----------------------------------------------------------------
    def open_run(self) -> dict:
        run = {"run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6],
               "started": now(), "ended": None, "mode": None, "version": None, "operations": [],
               "discovery_limitations": [], "outcome": "open"}
        self.runs.append(run)
        return run

    def current_run(self) -> dict | None:
        return self.runs[-1] if self.runs and self.runs[-1].get("outcome") == "open" else None

    def current_run_id(self) -> str | None:
        run = self.current_run()
        return run["run_id"] if run else None

    def log_op(self, name: str, outcome: str, detail: str = "") -> None:
        run = self.current_run()
        if run is not None:
            run["operations"].append({"name": name, "outcome": outcome, "detail": detail, "at": now()})

    def add_limitation(self, text: str) -> None:
        run = self.current_run()
        if run is not None and text not in run["discovery_limitations"]:
            run["discovery_limitations"].append(text)

    def last_successful_discovery(self) -> str | None:
        for run in reversed(self.runs):
            for op in run.get("operations", []):
                if op["name"] == "W1_discover_assess_ingest" and op["outcome"] == "ok":
                    return run["started"]
        return None


class RunLock:
    """Exclusive lock preventing concurrent executions (not addressed by the sketch; minimal safe choice)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.fd = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RuntimeError(f"another run holds {self.path}; delete it only if no run is active") from exc
        os.write(self.fd, f"pid={os.getpid()} at={now()}\n".encode())
        return self

    def __exit__(self, *exc):
        os.close(self.fd)
        os.remove(self.path)
        return False
