"""What is playing, and the commands that change it.

A mixin over ``LMSClient``, next to ``lms_feed`` and ``lms_library`` and named
like ``ma_transport`` on the MusicAssistant side, because it is the same job:
the verbs the engine speaks through ``PlayerTransport`` (play, pause, volume,
seek, the queue) and the reading that says what came of them.

Split out of ``engine/lms.py``; nothing moved changed.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

from .errors import PlayerError, PlayerRefused
from .lms_services import _as_float, _as_int
from .queue_tail import TURN_RESERVE

#: How long a reading of "is the volume fixed" is trusted. It is a setting of
#: the player, changed once in its life; the minute is for whoever is changing
#: it right now.
VOLUME_LOCK_TTL = 60.0

#: ``playlist repeat``: 0 stops at the end, 1 repeats the song, 2 the playlist.
_REPEAT = {"off": "0", "one": "1", "all": "2"}


class LMSTransport:
    """The playback half of :class:`~lms.LMSClient`."""

    def now_playing_info(self) -> Optional[Dict[str, Any]]:
        """The queue head plus the transport ``mode`` (play/pause/stop), the
        queue position and the elapsed seconds.

        The mode matters: ``status - 1`` returns the current queue entry
        whatever the player is doing, so without it a stopped player answered
        "now playing X" about a song nobody could hear. Position and elapsed
        matter for the same reason one floor up: they are what tells a queue
        that is playing from one that is walking through itself failing every
        track (``engine/playback.py``). LMS spells the index as a string.

        ``connected`` is False only when LMS says so: a player it has not heard
        from takes a queue and plays none of it, and that silence belongs to
        the player, not to the service the queue came from.
        """
        res = self.command("status", "-", "1", "tags:aAlNu")
        self._note_volume(res)
        loop = res.get("playlist_loop") or []
        if not loop:
            return None
        item = loop[0]
        # Remote with no length is a live stream: the title is the song going
        # by, the address is the station, and saving one as the other is wrong.
        live = bool(_as_int(res.get("remote"))) and not _as_float(res.get("duration"))
        return {"title": item.get("title"), "artist": item.get("artist"),
                "album": item.get("album"), "url": None if live else item.get("url"),
                "mode": res.get("mode"), "index": _as_int(res.get("playlist_cur_index")),
                "elapsed": _as_float(res.get("time")),
                "connected": res.get("player_connected") is None
                or _as_int(res.get("player_connected")) != 0}

    def status_info(self) -> Dict[str, Any]:
        """Player status for the web now-playing panel.

        Returns mode (play/pause/stop), current track metadata, elapsed and
        total seconds, and where the artwork lives: ``artwork`` is either an
        LMS-relative path (local tracks: ``/music/<coverid>/cover.jpg``) or
        the absolute URL the streaming plugin reported (``artwork_url``).
        """
        res = self.command("status", "-", "1", "tags:aAlKcdJ")
        fixed = self._note_volume(res)
        loop = res.get("playlist_loop") or []
        item = loop[0] if loop else {}

        # LMS reports a muted player as a negative "mixer volume".
        raw_volume = res.get("mixer volume")
        try:
            volume = max(0, min(100, int(float(raw_volume))))
        except (TypeError, ValueError):
            volume = None

        artwork = item.get("artwork_url")
        if artwork and not artwork.startswith(("http://", "https://", "/")):
            artwork = "/" + artwork  # LMS a volte omette lo slash iniziale
        if not artwork:
            cover_id = item.get("coverid") or item.get("artwork_track_id")
            if cover_id:
                artwork = f"/music/{cover_id}/cover.jpg"
            elif item:
                # Fallback: la copertina del brano corrente del player, che
                # l'LMS sa risolvere sia per tracce locali sia in streaming.
                artwork = f"/music/current/cover.jpg?player={self.player_id}"

        def _num(value: Any) -> Optional[float]:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        return {
            "mode": res.get("mode") or "stop",
            "title": item.get("title"),
            "artist": item.get("artist"),
            "album": item.get("album"),
            "duration": _num(item.get("duration") or res.get("duration")),
            "elapsed": _num(res.get("time")),
            "artwork": artwork,
            "volume": volume,
            "volume_fixed": fixed,
        }

    def _note_volume(self, status: Dict[str, Any]) -> bool:
        """Whether a ``status`` reply says the player's volume is fixed, and
        remembered for :meth:`volume_fixed`.

        Read in LMS 9.1's ``Slim/Control/Queries.pm``: ``use_volume_control``
        is 0 when the volume control is not active, ``digital_volume_control``
        is 0 when the digital output is fixed; the first already weighs the
        second. An LMS that sends neither says nothing, and nothing changes.
        """
        said = status.get("use_volume_control")
        if said is None:
            said = status.get("digital_volume_control")
        fixed = said is not None and _as_float(said) == 0
        self._volume_locks[self.player_id] = (
            fixed, time.monotonic() + VOLUME_LOCK_TTL)
        return fixed

    def volume_fixed(self) -> bool:
        """Whether moving this player's volume does nothing. Costs a round
        trip only when no ``status`` has been read in the last
        :data:`VOLUME_LOCK_TTL` seconds — an open page reads one every five."""
        fixed, until = self._volume_locks.get(self.player_id, (False, 0.0))
        if until > time.monotonic():
            return fixed
        return self._note_volume(self.command("status", "-", "1", "tags:a"))

    # -- playback / controls ----------------------------------------------
    def play_url(self, url: str, title: Optional[str] = None) -> Dict[str, Any]:
        """Play a direct URL (e.g. a track ``tidal://<id>.flc``) on the player.
        ``title``: what the queue shows for a remote file until the LMS has
        streamed it and read its tags (see :meth:`play_tracks`)."""
        return self.command("playlist", "play", url, *([title] if title else []))

    def play_browse_item(self, item_id: str) -> Dict[str, Any]:
        """Play a browseable app-feed node (album/playlist) by its OPML id."""
        return self.command(self.service.tag, "playlist", "play", f"item_id:{item_id}")

    def add_url(self, url: str, title: Optional[str] = None) -> Dict[str, Any]:
        return self.command("playlist", "add", url, *([title] if title else []))

    def insert_url(self, url: str) -> Dict[str, Any]:
        """Queue a track to play right after the current one ("play next")."""
        return self.command("playlist", "insert", url)

    def add_browse_item(self, item_id: str) -> Dict[str, Any]:
        """Queue a browseable app-feed node (album/playlist) at the end."""
        return self.command(self.service.tag, "playlist", "add", f"item_id:{item_id}")

    def insert_browse_item(self, item_id: str) -> Dict[str, Any]:
        """Queue a browseable app-feed node to play right after the current one."""
        return self.command(self.service.tag, "playlist", "insert", f"item_id:{item_id}")

    def _entry_url(self, entry: Any) -> Optional[str]:
        """The play url of a :meth:`artist_tracks` row (or of a bare url)."""
        if isinstance(entry, str):
            return entry
        url = entry.get("url")
        if url:
            return url
        item_id = entry.get("item_id")
        return self.track_url(item_id) if item_id else None

    def play_tracks(self, tracks: List[Any], mode: str = "play") -> None:
        """Play the first playable entry (replacing the queue) then enqueue the
        rest; or ``add`` them all at the end, or ``insert`` them after the
        current track — last one first, because each insert lands right after
        the current track, in front of the one before it.

        An entry is a url, or a row from :meth:`artist_tracks` — which may
        carry ``item_id`` instead of ``url``. Ids are resolved one at a time,
        so the music starts after a single extra round trip rather than after
        all twenty.

        An entry may carry a ``queue_title``, sent with its URL: a remote
        file the LMS has not streamed yet has no tags read, and the queue
        shows it as «Unknown» until it plays — every chapter still to come of
        an audiobook, found on the hi-fi. Once it plays, its own tags win.
        Not ``title``: the rows of :meth:`artist_tracks` already carry one,
        and a streaming plugin's own metadata is not this code's to
        override.

        Raises only while nothing has been sent. Once the first track has
        started, a track the server refuses is skipped, a server that stops
        answering ends the queue where it got to, and a turn running out of
        time has the rest queued after its reply (``player/queue_tail.py``):
        none of the three is a hi-fi that cannot be reached."""
        first, then = {
            "play": (self.play_url, self.add_url),
            "add": (self.add_url, self.add_url),
            "insert": (self._insert_ready, self._insert_ready)}[mode]
        entries = iter((tracks or [])[::-1] if mode == "insert" else tracks or [])
        for entry in entries:
            ready = self._queueable(entry)
            if ready is not None:
                first(*ready)
                break
        for entry in entries:
            if self._turn_left() < TURN_RESERVE:
                self._tails.finish(self.player_id, [entry, *entries],
                                   self._queueable, lambda r: then(*r))
                return
            try:
                ready = self._queueable(entry)
                if ready is not None:
                    then(*ready)
            except PlayerRefused:
                continue
            except PlayerError:
                return

    def _insert_ready(self, url: str, _title: Optional[str] = None) -> Any:
        return self.insert_url(url)

    def _queueable(self, entry: Any) -> Optional[Tuple[str, Optional[str]]]:
        """``(url, queue title)`` for an entry of :meth:`play_tracks`, or
        ``None`` when it has nothing to play."""
        url = self._entry_url(entry)
        if not url:
            return None
        return url, entry.get("queue_title") if isinstance(entry, dict) else None

    def pause(self) -> Dict[str, Any]:
        return self.command("pause", "1")

    def resume(self) -> Dict[str, Any]:
        return self.command("pause", "0")

    def next_track(self) -> Dict[str, Any]:
        return self.command("playlist", "index", "+1")

    def previous_track(self) -> Dict[str, Any]:
        return self.command("playlist", "index", "-1")

    def volume(self, delta: int) -> Dict[str, Any]:
        sign = "+" if delta >= 0 else "-"
        return self.command("mixer", "volume", f"{sign}{abs(int(delta))}")

    def volume_set(self, value: int) -> Dict[str, Any]:
        """Set the player volume to an absolute 0-100 level."""
        return self.command("mixer", "volume", str(max(0, min(100, int(value)))))

    def mute(self, on: bool = True) -> Dict[str, Any]:
        """Silence the player without stopping it, or bring the sound back.
        LMS does it by fading the volume, so a fixed volume may ignore it."""
        return self.command("mixer", "muting", "1" if on else "0")

    def shuffle(self, on: bool = True) -> Dict[str, Any]:
        """Shuffle the queue by song. A setting of the player: it stays on
        for whatever is played next, until it is turned off."""
        return self.command("playlist", "shuffle", "1" if on else "0")

    def repeat(self, mode: str) -> Dict[str, Any]:
        """Repeat ``"one"`` track, the queue (``"all"``) or nothing (``"off"``)."""
        return self.command("playlist", "repeat", _REPEAT[mode])

    def repeat_mode(self) -> str:
        """What :meth:`repeat` last set, by anyone: ``"off"`` when not said."""
        said = str(self.command("status", "-", "1", "tags:a").get("playlist repeat"))
        return next((mode for mode, n in _REPEAT.items() if n == said), "off")

    def sleep(self, seconds: int) -> Dict[str, Any]:
        """Stop playback after ``seconds`` (LMS native sleep timer); 0 cancels."""
        return self.command("sleep", str(max(0, int(seconds))))

    def seek(self, seconds: float) -> Dict[str, Any]:
        """Jump to an absolute position (seconds) in the current track."""
        return self.command("time", str(max(0, int(seconds))))

    def clear_queue(self) -> Dict[str, Any]:
        """Empty the play queue and stop playback."""
        return self.command("playlist", "clear")

    def queue_upcoming(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Up to ``limit`` tracks queued after the currently playing one, in
        play order.

        ``status - N tags:a`` is documented to start the listing at the
        current song (``playlist_loop[0]`` is the now-playing track, the LMS
        convention already relied on by :meth:`now_playing_info`/
        :meth:`status_info`); the rest of the loop is what plays next.
        """
        res = self.command("status", "-", str(max(0, limit) + 1), "tags:a")
        loop = res.get("playlist_loop") or []
        return [
            {"title": t.get("title"), "artist": t.get("artist")}
            for t in loop[1 : limit + 1] if t.get("title")
        ]

