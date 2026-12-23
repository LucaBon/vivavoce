"""The tracks a turn had no time to queue, queued after its reply.

An LMS takes a queue one track at a time, and Spotify costs a second round
trip per track for its url: an artist's twenty tracks are up to forty calls,
and a book has as many files as its publisher liked. On a slow server that
does not fit in one spoken turn. The first track is playing by then, so the
answer is not "I cannot reach the hi-fi" — which is what running out of time
used to say — and it is not a queue cut short without a word either: the rest
is appended from a thread, outside the turn's budget.

The one thing that thread must never do is add an old queue's tracks to a new
one. Every command of ours that replaces a player's queue says so first
(:meth:`QueueTails.replaced`), under the same lock the thread holds while it
sends a track, so nothing of the old queue can land after it. A queue replaced
from another app in those few seconds is not seen; its tracks are appended
behind what was started there.
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Dict, List

from .errors import PlayerError, PlayerRefused

#: How much of a turn, in seconds, is kept for what comes after the queueing:
#: asking the player whether the audio really started, who is playing (the
#: kid-safe second look), and a book's jump to its resume point. Tracks still
#: to queue when only this is left are queued after the reply.
TURN_RESERVE = 4.0


class _Queue:
    """One player's queue: a lock, and how many times we have replaced it."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.replacements = 0


class QueueTails:
    """Shared by every shallow copy of a client, like the breaker: the command
    that replaces a queue usually comes from another clone."""

    def __init__(self) -> None:
        self._queues: Dict[Any, _Queue] = {}
        self.threads: List[threading.Thread] = []

    def _queue(self, player: Any) -> _Queue:
        return self._queues.setdefault(player, _Queue())   # atomic under the GIL

    def replaced(self, player: Any) -> None:
        """This player's queue is about to be replaced: whatever was still
        being added to the old one stops here."""
        queue = self._queue(player)
        with queue.lock:
            queue.replacements += 1

    def finish(self, player: Any, entries: List[Any],
               prepare: Callable[[Any], Any], add: Callable[[Any], Any]) -> None:
        """Append ``entries`` to ``player``'s queue from a thread. ``prepare``
        turns one into what ``add`` sends (or ``None`` to skip it), and is
        called without the lock: it only reads."""
        queue = self._queue(player)
        mine = queue.replacements

        def run() -> None:
            for entry in entries:
                try:
                    ready = prepare(entry)
                    if ready is None:
                        continue
                    with queue.lock:
                        if queue.replacements != mine:
                            return
                        add(ready)
                except PlayerRefused:
                    continue        # that track only; the server is there
                except PlayerError:
                    return          # nobody left to tell, and music is playing

        thread = threading.Thread(target=run, name="queue-tail", daemon=True)
        self.threads = [t for t in self.threads if t.is_alive()] + [thread]
        thread.start()
