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
                             rf"d{AP}\s*{acc('après')}")
                       + rf"|{_START}(?:change\s+(?:de|la)\s+{_SONG}"
                       rf"|(?:(?:{_PLAY})\s*{_MOI}\s+)?une?\s+autre\s+{_SONG}){_END}"),
    "prev_explicit": c(_skip(rf"{acc('précédent')}e?", rf"d{AP}\s*avant")
                       + rf"|{_START}(?:(?:{_PLAY})\s*{_MOI}\s+)?(?:celle|celui)\s+"
                       rf"d{AP}\s*avant{_END}"),
    "nowplaying_explicit": c(
        rf"{_START}qui\s+joue(?:\s+(?:{acc('ça')}|cette\s+{acc('chanson')}"
        rf"|ce\s+(?:{acc('morceau')}|titre)|{acc('là')}|maintenant))*{_END}"
        # who sings, whose it is, what it is called
        rf"|{_START}(?:c{AP}?\s*est\s+de\s+qui|de\s+qui\s+(?:est|c{AP}?\s*est)"
        rf"|c{AP}?\s*est\s+qui|qui\s+est"
        rf"|comment\s+(?:{acc('ça')}\s+)?s{AP}?\s*appelle"
        rf"|(?:elle|il|{acc('ça')})\s+s{AP}?\s*appelle\s+comment"
        r"|quel\s+est\s+le\s+(?:titre|nom)(?:\s+de)?)"
        rf"(?:\s+(?:{acc('ça')}|qui\s+chante|cette\s+{acc('chanson')}|la\s+{acc('chanson')}"
        rf"|c(?:e|et)\s+(?:{acc('morceau')}|titre)|le\s+(?:{acc('morceau')}|titre)"
        rf"|l{AP}\s*artiste|le\s+(?:chanteur|groupe)|la\s+chanteuse|maintenant))?{_END}"),
    # The «ne» is required: spoken French drops it, and «mets Pas toi» is a
    # Goldman record. words_fr's _PAS already keeps «arrête pas» from stopping.
    "negated": c(rf"{_START}(?:je\s+|tu\s+)?n(?:e\s+|{AP}\s*)"
                 rf"(?:(?:la|le|l{AP}|les|me)\s*)?"
                 rf"(?:{_PLAY}|{acc('arrête')}s?|coupe|{acc('éteins')}|stoppe"
                 r"|passe|saute|veux|voudrais)\b.*\b(?:pas|plus|jamais)\b"),
    "vol_set": c(rf"{_START}(?:(?:(?:{_PLAY}|monte|pousse|baisse)\s*{_MOI}\s+"
                 rf"(?:(?:le\s+son|la\s+musique)\s+)?)?{_A}\s+(?P<at>mi|plein"
                 rf"|{acc('moitié')})[\s-]+volume"
                 rf"|(?P<half>mi|plein|{acc('moitié')}|demi)[\s-]volume"
                 r"|(?:le\s+)?volume\s+(?P<end>maximum|max|minimum)"
                 rf"|(?:{_PLAY}|monte|pousse|baisse)\s+(?:(?:le\s+son|la\s+musique)\s+)?"
                 rf"(?P<way>{_A}\s+fond|au\s+(?:maximum|max|minimum))){_END}"
                 rf"|{_START}(?:(?:{_PLAY}|{acc('règle')}|monte|augmente|remonte"
                 rf"|baisse|diminue|{acc('réduis')}|pousse)\s+)?"
                 rf"(?:(?:le\s+)?{_LOUD}\s+(?:{_A}|sur|au|jusqu{AP}?\s*(?:{_A}|au))\s+"
                 rf"(?P<to>{_LEVEL})|le\s+volume\s+(?P<level>\d+)"
                 rf"|(?<!\w\s)volume\s+(?P<bare>\d+))"
                 rf"(?:\s*%|\s+pour\s*cent)?{_END}"),
    # What it is set to was not read — see transport_it.py. «son» needs its
    # article: «mets son album» is a request.
    "vol_ask": c(rf"{_START}(?:(?:{_PLAY}|{acc('règle')})\s*{_MOI}\s+)?"
                 rf"(?:(?:le\s+(?:son|volume)|volume)\s+(?:{_A}|au|sur|jusqu{AP}?\s*\w+"
                 rf"|comme|plus|moins)\b.*|le\s+volume)$"),
    "choose_bare": c(rf"^(?:(?:(?:{_PLAY})\s*{_MOI}|choisis|prends)\s+)?"
                     rf"([^\W_]+){_END}"),
}
