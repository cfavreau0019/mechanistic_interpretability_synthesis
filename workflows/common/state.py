"""Persistent state shared by all workflows (sketch: `state`).

One JSON document, written atomically. Every mutation made through the helpers
below is also appended to the current run's event log (X5 provenance).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any

CANDIDATE_STATUSES = ("accepted", "accepted_provisional", "rejected", "deferred", "failed")
VERSION_STATUSES = ("draft", "evaluated", "refined", "approved", "rejected", "incomplete")
IN_PROGRESS_VERSION_STATUSES = ("draft", "evaluated", "refined")


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def atomic_write_text(path: Path, text: str) -> None:
    """Write via temp file + rename so a crash never leaves a half-written file (X1)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _empty() -> dict[str, Any]:
    return {"schema": 1, "candidates": {}, "papers": {}, "versions": {}, "runs": [], "extractions": {}}


class State:
    """Thin wrapper over the state document. Callers mutate through helpers, then `save()`."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict[str, Any] = (
            json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else _empty()
        )
        self.run: dict[str, Any] | None = None

    # ---- persistence -------------------------------------------------
    def save(self) -> None:
        atomic_write_text(self.path, json.dumps(self.data, indent=2, sort_keys=True, ensure_ascii=False))

    # ---- sections ----------------------------------------------------
    @property
    def candidates(self) -> dict[str, dict]:
        return self.data["candidates"]

    @property
    def papers(self) -> dict[str, dict]:
        return self.data["papers"]

    @property
    def versions(self) -> dict[str, dict]:
        return self.data["versions"]

    @property
    def runs(self) -> list[dict]:
        return self.data["runs"]

    @property
    def extractions(self) -> dict[str, str]:
        return self.data["extractions"]

    @property
    def is_first_execution(self) -> bool:
        """No prior run has been recorded (used by W1 to add foundational literature)."""
        return not any(r is not self.run for r in self.runs)

    # ---- runs (T0.1, T0.10) -----------------------------------------
    def open_run(self) -> dict:
        self.run = {
            "run_id": f"run-{now().replace(':', '').replace('-', '')}-{uuid.uuid4().hex[:6]}",
            "started": now(),
            "ended": None,
            "mode": None,
            "version": None,
            "operations": [],
            "limitations": [],
            "events": [],
            "outcome": None,
        }
        self.runs.append(self.run)
        return self.run

    def record_operation(self, op: str, outcome: str, detail: str = "") -> None:
        if self.run is not None:
            self.run["operations"].append({"op": op, "outcome": outcome, "detail": detail, "at": now()})

    def record_limitation(self, text: str) -> None:
        if self.run is not None and text not in self.run["limitations"]:
            self.run["limitations"].append(text)

    def event(self, kind: str, **details: Any) -> None:
        """Provenance record for a state change (X5)."""
        if self.run is not None:
            self.run["events"].append({"at": now(), "kind": kind, **details})

    # ---- versions ----------------------------------------------------
    def version(self, n: int) -> dict | None:
        return self.versions.get(str(n))

    def set_version_status(self, n: int, status: str, **fields: Any) -> dict:
        if status not in VERSION_STATUSES:
            raise ValueError(f"unknown version status {status!r}")
        rec = self.versions.setdefault(str(n), {"number": n, "history": []})
        rec.update(fields)
        rec["status"] = status
        rec["history"].append({"status": status, "at": now(), "run": self.run and self.run["run_id"]})
        self.event("version_status", version=n, status=status)
        return rec

    def approved_versions(self) -> list[dict]:
        return sorted(
            (v for v in self.versions.values() if v.get("status") == "approved"),
            key=lambda v: v["number"],
        )

    # ---- papers ------------------------------------------------------
    def set_integration(self, paper_id: str, status: str, version: int | None = None) -> None:
        p = self.papers[paper_id]
        p["integration_status"] = status
        p["integrated_version"] = version if status == "integrated" else p.get("integrated_version")
        self.event("integration_status", paper=paper_id, status=status, version=version)
