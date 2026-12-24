"""The transport step of the routing: pause, resume, skip, volume, the sleep
timer and "what is playing" — everything that acts on the player in front of
it and looks for no music.

Out of ``intents.py`` because of the size ratchet in
``tests/test_packaging.py``, along a seam that was already there: it is step 1
of that table, whole, and nothing in it depends on where music comes from. A
mixin over :class:`router.Router`, like the other steps.
"""

from __future__ import annotations

import actions
from messages import msg
from parsing import _parse_minutes, _starts_like_duration
from spans import spoken_level


class TransportIntents:
    """Step 1 of :meth:`intents.IntentTable._route`."""

    def _route_transport(self, t: str, P: dict, is_play: bool):
        """The reply for a transport command, or ``None`` when ``t`` is not
        one and routing goes on. The order is load-bearing, as in the table
        this came out of, and each place that needs it says so."""
        # 1) transport & info (source-independent). The sleep timer goes first:
        # «spegni/stop tra 30 minuti» contains transport words, but only counts
        # when its tail really parses as a duration — which is also why it is
        # NOT gated on is_play: «metti in pausa tra 30 minuti» carries a play
        # verb, and used to reach pause_explicit and pause the music at once.
        # The duration requirement is the guard a title needs.
        if not is_play and P["sleep_cancel"].search(t):
            return (self._unable("sleep_timer", say="no_sleep_timer")
                    or actions.cancel_sleep(self.lms))
        # Both orders: «ferma la musica tra 30 minuti», and the delay first,
        # «tra 30 minuti ferma la musica» — which paused at once.
        delays = [m.group(1) for m in (P["sleep"].search(t),
                                       P["sleep_first"].match(t)) if m]
        for delay in delays:
            minutes = _parse_minutes(delay)
            if minutes:
                return (self._unable("sleep_timer", say="no_sleep_timer")
                        or actions.set_sleep(self.lms, minutes))
        # A HALF-READ duration is not a pause. Every sleep pattern carries a
        # stop verb and the word that introduces a delay, and every one of
        # those verbs is also what ``pause_explicit`` looks for — so a delay
        # that parsed to nothing fell straight through to it and stopped the
        # music on the spot. «Metti in pausa tra un'ora e mezza» paused at
        # once, and so did «in anderthalb Stunden»: the loudest possible
        # answer to a request that the house be left alone for ninety minutes.
        #
        # ``_starts_like_duration`` and not merely "the sleep pattern matched",
        # and the difference is the whole of the fix. In four of the five
        # languages the preposition that introduces the delay is the bare one
        # that also introduces a ROOM — «pause in the kitchen», «stopp in der
        # Küche», «arrête dans la cuisine» — and the room is only stripped
        # earlier when multi-room is installed AND the name resolves to a real
        # player. On a free build, or with a room nobody has, suppressing the
        # pause on any unreadable tail left the most ordinary command in the
        # app doing nothing whatsoever. So the tail has to have STARTED as a
        # duration: a kitchen pauses, «due ore e un quarto» does not.
        half_read_duration = any(map(_starts_like_duration, delays))
        if not half_read_duration and (
                P["pause_explicit"].search(t)
                or (not is_play and P["pause"].search(t))):
            return actions.pause(self.lms)
        # The whole sentence is a skip or a question, play verb and all: «metti
        # la prossima canzone», «cosa suona adesso». Read before the gate for
        # the reason pause_explicit is — see lang/transport_it.py.
        if P["next_explicit"].match(t):
            return actions.next_track(self.lms)
        if P["prev_explicit"].match(t):
            return actions.previous_track(self.lms)
        if P["nowplaying_explicit"].match(t):
            return actions.now_playing(self.lms)
        # Bare "play" is a resume even though "play" is also a play verb.
        if P["resume_explicit"].match(t) or (not is_play and P["resume"].search(t)):
            return actions.resume(self.lms)
        if not is_play and P["next"].search(t):
            return actions.next_track(self.lms)
        if not is_play and P["prev"].search(t):
            return actions.previous_track(self.lms)
        # A level before a direction: «alza il volume a 30» names both, and
        # one notch up is not what it asked. What reads as no level («volume
        # come prima») goes on, to the honest answer of ``vol_ask`` below.
        m = P["vol_set"].match(t)
        level = spoken_level(next(filter(None, m.groups()))) if m else None
        if level is not None:
            return actions.set_volume(self.lms, level)
        # The loose forms («più forte», "louder") name no control, so a title
        # can be one: they only count when nothing asked to play something.
        if P["vol_up"].search(t) or (not is_play and P["vol_up_loose"].search(t)):
            return actions.change_volume(self.lms, "up")
        if P["vol_down"].search(t) or (not is_play and P["vol_down_loose"].search(t)):
            return actions.change_volume(self.lms, "down")
        # It names the volume as the thing to change, and nothing above could
        # read what to change it to. Never a song: «metti il volume al
        # massimo» went looking for one and played it.
        if P["vol_ask"].match(t):
            return actions.ActionResult(msg("volume_range"), ok=False)
        # Gated by is_play so a title like "What Is This Feeling" still plays.
        if not is_play and P["nowplaying"].search(t):
            return actions.now_playing(self.lms)
        return None
