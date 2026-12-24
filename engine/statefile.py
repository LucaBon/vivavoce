"""Reading and replacing a small state file while others are using it.

On Linux and macOS a file can be replaced while somebody reads it: the reader
keeps the old one. Windows may refuse either side with ``PermissionError`` — a
save because the file is open, a read because it is being replaced. Both
refusals lasted a moment and both did damage: the save was lost, and the read
came back as the default, which for these files means no PIN and no licence.

So reads and replacements inside this process take turns, and a refusal from
outside it (an antivirus, a backup) is waited out for a moment. Anywhere but
Windows a ``PermissionError`` is a real answer and is raised at once.
"""

from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from typing import Callable, ContextManager, Iterator, TypeVar

T = TypeVar("T")

REFUSALS_PASS = os.name == "nt"
# A read is behind every request, so a file that is really forbidden must not
# cost much; a save happens rarely and is worth waiting for.
READ_PATIENCE = 0.25
REPLACE_PATIENCE = 2.0
_PAUSE = 0.005

_turn = threading.Condition()
_reading = 0        # reads under way
_replacing = 0      # replacements under way or waiting


@contextmanager
def _read_turn() -> Iterator[None]:
    """Many reads at once, none while a replacement is waiting: requests that
    keep reading would otherwise hold a save back for good."""
    global _reading
    with _turn:
        _turn.wait_for(lambda: not _replacing)
        _reading += 1
    try:
        yield
    finally:
        with _turn:
            _reading -= 1
            _turn.notify_all()


@contextmanager
def _replace_turn() -> Iterator[None]:
    """After the reads under way. The writers are already one at a time."""
    global _replacing
    with _turn:
        _replacing += 1
        _turn.wait_for(lambda: not _reading)
    try:
        yield
    finally:
        with _turn:
            _replacing -= 1
            _turn.notify_all()


def _patiently(step: Callable[[], T], turn: Callable[[], ContextManager[None]],
               patience: float) -> T:
    deadline = time.monotonic() + patience
    while True:
        try:
            with turn():
                return step()
        except PermissionError:
            if not REFUSALS_PASS or time.monotonic() >= deadline:
                raise
        time.sleep(_PAUSE)


def read_text(path: str) -> str:
    """The whole content of ``path``. Raises like ``open`` does."""
    def step() -> str:
        with open(path, encoding="utf-8") as f:
            return f.read()
    return _patiently(step, _read_turn, READ_PATIENCE)


def replace(tmp: str, path: str) -> None:
    """``os.replace``, for a ``path`` that may be open somewhere."""
    _patiently(lambda: os.replace(tmp, path), _replace_turn, REPLACE_PATIENCE)
