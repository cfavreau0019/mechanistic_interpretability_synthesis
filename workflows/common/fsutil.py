"""Atomic file writes (rule X1: a failed operation never leaves a half-written artifact)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def _atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def write_text(path: Path, text: str) -> None:
    _atomic(Path(path), text.encode("utf-8"))


def write_bytes(path: Path, data: bytes) -> None:
    _atomic(Path(path), data)


def write_json(path: Path, obj) -> None:
    _atomic(Path(path), (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))


def read_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def append_text(path: Path, text: str) -> None:
    """Append a section to an existing file atomically (read, extend, replace)."""
    path = Path(path)
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if current and not current.endswith("\n"):
        current += "\n"
    write_text(path, current + text)


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()
