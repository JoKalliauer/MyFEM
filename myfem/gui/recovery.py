# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-27

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-27 11:20 CET: Claude Opus 5.6: Keeps unsaved scripts for the next start after a crash

"""Copies of unsaved scripts, which are offered after a crash.

Each window has a copy and a lock file of its own. The lock of a program that has crashed
is free, so its copy is found, while the copies of other open windows are left alone.
"""

import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QLockFile


@dataclass(frozen=True)
class UnsavedScript:
    """A script that was not saved when MyFEM ended."""

    text: str
    script: Path | None  # File of the script, or None if it was never saved
    new_model: bool
    time: float  # seconds since 1970


def _lock(file: Path) -> QLockFile:
    lock = QLockFile(str(file.with_suffix(".lock")))
    # Only the end of the other program makes a lock invalid, not its age.
    lock.setStaleLockTime(0)
    return lock


class RecoveryFile:
    """The copy of the unsaved script of one window."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._file = folder / f"{uuid.uuid4().hex}.json"
        self._own_lock: QLockFile | None = None

    def write(self, text: str, script: Path | None, new_model: bool) -> None:
        """Replace the copy; raises OSError if that is not possible."""
        self._folder.mkdir(parents=True, exist_ok=True)
        if self._own_lock is None:
            lock = _lock(self._file)
            if not lock.tryLock(0):
                raise OSError(f"Could not write to {self._folder}")
            self._own_lock = lock
        content = {
            "text": text,
            "script": str(script) if script else None,
            "new_model": new_model,
        }
        # A crash while writing must not destroy the previous copy.
        partial = self._file.with_suffix(".partial")
        partial.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        os.replace(partial, self._file)

    def remove(self) -> None:
        """Delete the copy, because the script is saved or not wanted anymore."""
        if self._own_lock is None:
            return
        _delete(self._file)
        self._own_lock.unlock()
        self._own_lock = None

    def left_behind(self) -> list[Path]:
        """Return the copies of programs that have crashed, the newest first."""
        found = []
        for file in self._folder.glob("*.json"):
            if file == self._file:
                continue
            lock = _lock(file)
            if lock.tryLock(0):
                lock.unlock()
                found.append((file.stat().st_mtime, file))
        return [file for _, file in sorted(found, reverse=True)]


def read_copy(file: Path) -> UnsavedScript | None:
    """Return the script in a copy, or None if it cannot be read."""
    try:
        content = json.loads(file.read_text(encoding="utf-8"))
        script = content["script"]
        return UnsavedScript(
            str(content["text"]),
            Path(script) if script else None,
            bool(content["new_model"]),
            file.stat().st_mtime,
        )
    except OSError, ValueError, KeyError, TypeError:
        return None


def delete_copy(file: Path) -> None:
    """Delete the copy of a program that has crashed."""
    _delete(file)
    file.with_suffix(".lock").unlink(missing_ok=True)


def _delete(file: Path) -> None:
    for suffix in (".json", ".partial"):
        try:
            file.with_suffix(suffix).unlink(missing_ok=True)
        except OSError:
            continue  # Another program reads it; it is only offered once more.
