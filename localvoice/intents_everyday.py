"""Shuffle, repeat, mute, start over, favourites and help: whole sentences
that name no music.

Read before the queue, the moods and the play verbs, because every one of them
can carry a play verb («metti in ordine casuale») and used to be looked for as
a title. What makes that safe is in ``lang/everyday_it.py``: each pattern is
the whole sentence, and after a play verb it wants more than the bare word —
«metti Shuffle» is still a song.
"""

from __future__ import annotations

import actions
from conversation import cannot
from messages import msg
from player.errors import PlayerError

#: (pattern, capability, "cannot" reply, action), the "off" ones first: "stop
#: shuffling" carries both words. The capability is asked by ``_unable``.
_EVERYDAY = (
    ("shuffle_off", "shuffle", "no_shuffle", lambda r: actions.shuffle(r.lms, False)),
    ("shuffle_on", "shuffle", "no_shuffle", lambda r: r._shuffle_on()),
    ("repeat_off", "repeat", "no_repeat", lambda r: actions.repeat(r.lms, "off")),
    ("repeat_all", "repeat", "no_repeat", lambda r: actions.repeat(r.lms, "all")),
    ("repeat_one", "repeat", "no_repeat", lambda r: actions.repeat(r.lms, "one")),
    ("unmute", "mute", "no_mute", lambda r: actions.unmute(r.lms)),
    ("mute", "mute", "no_mute", lambda r: actions.mute(r.lms)),
    ("restart", "seek", "no_seek", lambda r: actions.restart(r.lms)),
    ("favorite_add", "favorites_add", "no_favorites_add", lambda r: r._add_favorite()),
    ("favorite_other", "favorites_add", "no_favorites_add",
     lambda r: actions.ActionResult(msg("favorite_only_current"), ok=False)),
)


class EverydayIntents:
    """Step 0a' of :meth:`intents.IntentTable._route`."""

    def _route_everyday(self, t: str, P: dict):
        """The reply for one of these sentences, or ``None`` when ``t`` is
        not one. A row of an open list that is called what was said («Help!»)
        is picked instead, as for the negated sentences."""
        for key, needs, cannot_say, act in _EVERYDAY:
            if P[key].match(t):
                return (self._pick_by_name(t, P)
                        or self._unable(needs, say=cannot_say) or act(self))
        if P["help"].match(t):
            return self._pick_by_name(t, P) or actions.what_to_say(self.lms)
        return None

    def _our_book(self) -> bool:
        """Whether this player is on an audiobook Vivavoce put there: its
        files are no favourites (their address carries the shelf's key), and
        its chapters are not to be shuffled."""
        return self.books is not None and self.books.now_playing(self.lms) is not None

    def _unless_a_book(self, act):
        try:
            if self._our_book():
                return cannot("not_for_books")
        except PlayerError:
            return actions.unreachable()
        return act()

    def _shuffle_on(self):
        return self._unless_a_book(lambda: actions.shuffle(self.lms, True))

    def _add_favorite(self):
        return self._unless_a_book(
            lambda: actions.add_favorite(self.lms, guard=self._guard))
