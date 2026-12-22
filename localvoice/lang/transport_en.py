"""English phrases for the transport that carry a play verb, and the volume by
number. See ``transport_it.py`` for why each is anchored to the whole
sentence, and why that lets it run before the ``is_play`` gate."""

from __future__ import annotations

from .base import c

_LEAD = r"(?:(?:ok(?:ay)?|now|and|no|hey|please)[,\s]+)*"
_PLAY = r"(?:play|put\s+on|put|start|i\s+want\s+to\s+(?:hear|listen\s+to))"
_SONG = r"(?:song|track|tune|one)"


def _skip(adj):
    # «last» is not "previous": "play the last song" may mean the album's.
    return (rf"^{_LEAD}(?:{_PLAY}\s+)?(?:the\s+)?{adj}(?:\s+{_SONG})?"
            r"(?:\s+on)?\s*$")


_LEVEL = r"\d+|[^\W\d_]+(?:[\s-]+[^\W\d_]+){0,2}?"
_PERCENT = r"(?:\s*%|\s+per\s*cent)?\s*$"
_SOUND = r"(?:volume|music|sound|it)"

PATTERNS = {
    # The delay said before the verb — see transport_it.py.
    "sleep_first": c(rf"^{_LEAD}in\s+(.+?),?\s+(?:please\s+)?"
                     r"(?:stop|pause|halt|sleep|(?:turn|switch|shut)\b.*\b(?:off|down)"
                     r"|put\b.*\bon\s+pause)\b.*$"),
    "next_explicit": c(_skip(r"(?:next|following)")),
    "prev_explicit": c(_skip(r"previous")),
    "nowplaying_explicit": c(
        rf"^{_LEAD}who(?:'?s|\s+is)?\s+(?:plays?|playing|singing)"
        rf"(?:\s+(?:this|that|the|now))?(?:\s+{_SONG})?(?:\s+now)?\s*$"),
    # The negated verb is the verb itself, so "don't play Time" played it and
    # "don't stop the music" stopped it. "play Don't Stop Me Now" does not
    # start here, and a bare title is still a pick while a list is open.
    "negated": c(rf"^{_LEAD}(?:i\s+)?(?:don['’]?t|do\s+not|never)\s+(?:you\s+)?"
                 r"(?:(?:want|like)\b|(?:play|put|start|stop|pause|halt|skip"
                 r"|resume|continue|turn|listen)\b)"),
    # "play Volume 4" is a record, so no play verb here but "put".
    "vol_set": c(rf"^{_LEAD}(?:"
                 r"(?:(?:set|turn|put|bring|raise|increase|lower|decrease|reduce"
                 rf"|change)\s+)?(?:(?:up|down)\s+)?(?:the\s+)?{_SOUND}"
                 rf"(?:\s+level)?(?:\s+(?:up|down))?\s+(?:to|at)\s+(?P<to>{_LEVEL})"
                 r"|(?:set|turn|put)\s+(?:the\s+)?volume\s+(?:on\s+)?(?P<level>\d+)"
                 rf"|volume\s+(?P<bare>\d+)){_PERCENT}"),
    "choose_bare": c(rf"^(?:(?:{_PLAY}|choose|pick)\s+)?([^\W_]+)\s*$"),
}
