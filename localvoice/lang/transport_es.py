"""Spanish phrases for the transport that carry a play verb, and the volume by
number. See ``transport_it.py`` for why each is anchored to the whole
sentence, and why that lets it run before the ``is_play`` gate."""

from __future__ import annotations

from .base import c
from .words_es import _END, _L, _LEAD, _PLAY, _V_DOWN, _V_OFF, _V_UP, acc

_START = rf"^(?:(?:{_LEAD}|no)[,\s]+)*"
_SONG = rf"(?:{acc('canción')}|tema|pista)"


def _skip(adj, after):
    """«pon la siguiente canción», «pon la siguiente», «pon la canción de
    antes». Never «pon la canción Anterior»: naming what it is comes before a
    title, and is how a record called like a command is asked for in this pack
    (tests/test_spanish.py). Without the verb, ``prev`` reads it as a skip."""
    return (rf"{_START}(?:(?:{_PLAY})\s+)?"
            rf"(?:{_L}?{adj}\s+{_SONG}|{_L}?{_SONG}\s+{after}|{_L}{adj}){_END}")


_LEVEL = r"\d+|[^\W\d_]+(?:\s+[^\W\d_]+){0,2}?"
_LOUD = r"(?:volumen|sonido)"

PATTERNS = {
    # The delay said before the verb — see transport_it.py.
    "sleep_first": c(rf"{_START}(?:dentro\s+de|en)\s+(.+?),?\s+"
                     rf"(?:{_V_OFF}|{acc('pon')}\w*\b.*\ben\s+pausa)\b.*$"),
    "next_explicit": c(_skip(rf"(?:siguiente|{acc('próxima')}|{acc('próximo')})",
                             rf"de\s+{acc('después')}")),
    "prev_explicit": c(_skip(r"(?:anterior|previa)", r"de\s+antes")),
    # «toca» is a play verb and also who is playing.
    "nowplaying_explicit": c(
        rf"{_START}{acc('quién')}\s+toca(?:\s+(?:esto|ahora"
        rf"|est[ea]\s+{_SONG}))*{_END}"),
    # The negated imperative is a different word («no pongas»), and «no quiero
    # escuchar X» is anchored out of the play steps; what reached one was the
    # radio and the favourites, whose verbs are searched for anywhere.
    "negated": c(rf"^(?:{_LEAD}[,\s]+)*no\s+(?:(?:me|lo|la|nos)\s+)?"
                 r"(?:pong\w*|reproduz\w*|toques|escuches|pares|apagues|quites"
                 rf"|detengas|quiero|{acc('quería')})\b"),
    "vol_set": c(rf"{_START}(?:(?:{_PLAY}|ajusta|{_V_UP}|{_V_DOWN})\s+)?"
                 rf"(?:(?:el\s+)?{_LOUD}\s+(?:al|a|en|hasta(?:\s+el)?)\s+"
                 rf"(?P<to>{_LEVEL})|el\s+volumen\s+(?P<level>\d+)"
                 rf"|(?<!\w\s)volumen\s+(?P<bare>\d+))"
                 rf"(?:\s*%|\s+por\s*ciento)?{_END}"),
    "choose_bare": c(rf"^(?:(?:{_PLAY}|elige|escoge|quiero)\s+)?([^\W_]+){_END}"),
}
