"""English phrases for the transport that carry a play verb, and the volume by
number. See ``transport_it.py`` for why each is anchored to the whole
sentence, and why that lets it run before the ``is_play`` gate."""

from __future__ import annotations

from .base import c
from .words_en import _LEAD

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
    "next_explicit": c(_skip(r"(?:next|following)")
                       + rf"|^{_LEAD}(?:change\s+(?:the\s+)?(?:song|track|tune)"
                       rf"|(?:{_PLAY}\s+)?(?:another|a\s+different)\s+(?:song|track|tune)"
                       r"(?:\s+on)?)\s*$"),
    "prev_explicit": c(_skip(r"previous")
                       + rf"|^{_LEAD}(?:{_PLAY}\s+)?the\s+(?:one|song|track)\s+before"
                       r"(?:\s+(?:this|that)(?:\s+one)?)?\s*$"),
    "nowplaying_explicit": c(
        rf"^{_LEAD}who(?:'?s|\s+is)?\s+(?:plays?|playing|singing)"
        rf"(?:\s+(?:this|that|the|now))?(?:\s+{_SONG})?(?:\s+now)?\s*$"
        # who sings, whose it is, what it is called
        rf"|^{_LEAD}(?:who(?:['’]?s|\s+is)\s+the\s+(?:singer|artist|band)"
        r"|who\s+(?:sang|made|wrote)|whose\s+(?:song|track|music)\s+is"
        r"|what(?:['’]?s|\s+is)\s+(?:the\s+(?:name|title)(?:\s+of)?|it\s+called))"
        rf"(?:\s+(?:this|that|the|it))?(?:\s+{_SONG})?(?:\s+called)?\s*$"
        rf"|^{_LEAD}what(?:['’]?s|\s+is)\s+(?:this|that)(?:\s+{_SONG})?\s+called\s*$"),
    # The negated verb is the verb itself, so "don't play Time" played it and
    # "don't stop the music" stopped it. "play Don't Stop Me Now" does not
    # start here, and a bare title is still a pick while a list is open.
    "negated": c(rf"^{_LEAD}(?:i\s+)?(?:don['’]?t|do\s+not|never)\s+(?:you\s+)?"
                 r"(?:(?:want|like)\b|(?:play|put|start|stop|pause|halt|skip"
                 r"|resume|continue|turn|listen)\b)"),
    # "play Volume 4" is a record, so no play verb here but "put" — or with
    # "at" in front: "play it at full volume".
    "vol_set": c(rf"^{_LEAD}(?:"
                 r"(?:(?:play|turn|put|set|crank)\s+(?:(?:it|the\s+music)\s+)?"
                 r"(?:up\s+|down\s+)?)?(?:to|at|on)\s+(?P<at>half|full|max(?:imum)?"
                 r"|min(?:imum)?)\s+volume"
                 r"|(?P<half>half|full|max(?:imum)?|min(?:imum)?)\s+volume"
                 r"|(?:the\s+)?volume\s+(?P<end>half|full|max(?:imum)?|min(?:imum)?)"
                 r"|(?:turn|crank)\s+(?:it|the\s+(?:music|volume|sound))\s+"
                 r"(?P<way>all\s+the\s+way\s+(?:up|down))|"
                 r"(?:(?:set|turn|put|bring|raise|increase|lower|decrease|reduce"
                 rf"|change)\s+)?(?:(?:up|down)\s+)?(?:the\s+)?{_SOUND}"
                 rf"(?:\s+level)?(?:\s+(?:up|down))?\s+(?:to|at|on)\s+(?P<to>{_LEVEL})"
                 r"|(?:set|turn|put)\s+(?:the\s+)?volume\s+(?:on\s+)?(?P<level>\d+)"
                 rf"|volume\s+(?P<bare>\d+)){_PERCENT}"),
    # What it is set to was not read — see transport_it.py.
    "vol_ask": c(rf"^{_LEAD}(?:(?:set|turn|put|bring|change|make|adjust)\s+"
                 r"(?:the\s+volume\b.*|volume\s+(?:to|at)\b.*)"
                 r"|(?:the\s+)?volume\s+(?:to|at)\b.*)\s*$"),
    "choose_bare": c(rf"^(?:(?:{_PLAY}|choose|pick)\s+)?([^\W_]+)\s*$"),
}
