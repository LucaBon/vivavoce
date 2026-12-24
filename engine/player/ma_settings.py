"""How a MusicAssistant player plays, rather than what: shuffle, repeat, mute,
and whether its volume can be moved at all.

A mixin over :class:`~player.musicassistant.MusicAssistantClient`, beside
``ma_library`` and for the same reason. Command and argument names were read
off ``music-assistant/server`` (branches ``stable`` and ``dev``) on 2026-12-24:
``controllers/player_queues/controller.py`` for the queue's two,
``controllers/players/volume.py`` for the mute, and ``volume_control`` off the
``Player`` of ``music-assistant/models``.
"""

from __future__ import annotations

import time
from typing import Any, Dict

#: How long a reading of "has this player a volume" is trusted.
VOLUME_LOCK_TTL = 60.0


class MusicAssistantSettings:
    """The settings half of the client. ``self._volume_locks`` is the client's."""

    def shuffle(self, on: bool = True) -> Any:
        """Shuffle the queue. Refused by a queue in dynamic mode, which is
        always shuffled."""
        return self._call("player_queues/shuffle", queue_id=self._queue_id(),
                          shuffle_enabled=bool(on))

    def repeat(self, mode: str) -> Any:
        """``"one"``, ``"all"`` or ``"off"`` — the server's own three words."""
        return self._call("player_queues/repeat", queue_id=self._queue_id(),
                          repeat_mode=mode)

    def repeat_mode(self) -> str:
        """The queue's ``repeat_mode``: ``"off"`` when not said."""
        queue = self._dict("player_queues/get", queue_id=self._queue_id())
        return str(queue.get("repeat_mode") or "off")

    def mute(self, on: bool = True) -> Any:
        """Silence the player without stopping it. Refused by a player that
        has no mute of its own."""
        return self._call("players/cmd/volume_mute", player_id=self.player_id,
                          muted=bool(on))

    def volume_fixed(self) -> bool:
        """Whether this player has no volume to move (``volume_control`` is
        "none"). A round trip only when no status was read in the last
        :data:`VOLUME_LOCK_TTL` seconds — an open page reads one every five."""
        fixed, until = self._volume_locks.get(self.player_id, (False, 0.0))
        if until > time.monotonic():
            return fixed
        return self._note_volume(self._dict("players/get",
                                            player_id=self.player_id))

    def _note_volume(self, player: Dict[str, Any]) -> bool:
        fixed = player.get("volume_control") == "none"
        self._volume_locks[self.player_id] = (
            fixed, time.monotonic() + VOLUME_LOCK_TTL)
        return fixed
