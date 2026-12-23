"""French phrases for the transport that carry a play verb, and the volume by
number. See ``transport_it.py`` for why each is anchored to the whole
sentence, and why that lets it run before the ``is_play`` gate."""

from __future__ import annotations

from .base import c
from .words_fr import _A, _END, _L, _LEAD, _MOI, _PLAY, AP, acc

_START = rf"^(?:(?:{_LEAD}|non)[,\s]+)*"
_SONG = rf"(?:{acc('chanson')}|{acc('morceau')}|titre|piste)"


def _skip(adj, after):
    """«mets la chanson suivante», «mets le prochain morceau», «mets la
    suivante». Never the bare adjective after the verb."""
    return (rf"{_START}(?:(?:{_PLAY})\s*{_MOI}\s+)?"
            rf"(?:{_L}?{adj}\s+{_SONG}|{_L}?{_SONG}\s+(?:{adj}|{after})"
            rf"|{_L}{adj}){_END}")


_LEVEL = r"\d+|[^\W\d_]+(?:[\s-]+[^\W\d_]+){0,3}?"
_LOUD = r"(?:volume|son)"

PATTERNS = {
    # The delay said before the verb — see transport_it.py.
    "sleep_first": c(rf"{_START}dans\s+(.+?),?\s+"
                     rf"(?:{acc('arrête')}[sz]?|{acc('arrêter')}|{acc('éteins')}|coupe"
                     rf"|{acc('stoppe')}|stop|pause"
                     rf"|m(?:ets|et)\b.*\ben\s+pause)\b.*$"),
    "next_explicit": c(_skip(r"(?:suivante?|prochaine?)",
                             rf"d{AP}\s*{acc('après')}")),
    "prev_explicit": c(_skip(rf"{acc('précédent')}e?", rf"d{AP}\s*avant")),
    "nowplaying_explicit": c(
        rf"{_START}qui\s+joue(?:\s+(?:{acc('ça')}|cette\s+{acc('chanson')}"
        rf"|ce\s+(?:{acc('morceau')}|titre)|{acc('là')}|maintenant))*{_END}"),
    # The «ne» is required: spoken French drops it, and «mets Pas toi» is a
    # Goldman record. words_fr's _PAS already keeps «arrête pas» from stopping.
    "negated": c(rf"{_START}(?:je\s+|tu\s+)?n(?:e\s+|{AP}\s*)"
                 rf"(?:(?:la|le|l{AP}|les|me)\s*)?"
                 rf"(?:{_PLAY}|{acc('arrête')}s?|coupe|{acc('éteins')}|stoppe"
                 r"|passe|saute|veux|voudrais)\b.*\b(?:pas|plus|jamais)\b"),
    "vol_set": c(rf"{_START}(?:(?:{_PLAY}|{acc('règle')}|monte|augmente|remonte"
                 rf"|baisse|diminue|{acc('réduis')}|pousse)\s+)?"
                 rf"(?:(?:le\s+)?{_LOUD}\s+(?:{_A}|sur|jusqu{AP}?\s*{_A})\s+"
                 rf"(?P<to>{_LEVEL})|le\s+volume\s+(?P<level>\d+)"
                 rf"|(?<!\w\s)volume\s+(?P<bare>\d+))"
                 rf"(?:\s*%|\s+pour\s*cent)?{_END}"),
    "choose_bare": c(rf"^(?:(?:(?:{_PLAY})\s*{_MOI}|choisis|prends)\s+)?"
                     rf"([^\W_]+){_END}"),
}
