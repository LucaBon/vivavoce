"""Italian phrases for the transport that carry a play verb, and the volume by
number.

Beside the pack and folded into its ``PATTERNS`` by ``__init__.py``, for
``spoken_it.py``'s reason: German has no room left, and five languages with
the same keys belong in five files of the same shape.

**Why «explicit».** ``is_play`` switches the transport off, because after a
play verb «prossima» or «suona» is far more often part of a title. These are
the sentences where it is not, so they are read before that gate — and can be,
because each one is anchored to the WHOLE sentence: «metti la prossima
canzone» skips, «metti La prossima volta» is still a search.

**What may stand in front** is a closed list, as in ``words_fr._LEAD``: the
words it must never admit are the ones a title starts with.
"""

from __future__ import annotations

from .base import c
from .words_it import _LEAD, _PLAY

_SONG = r"(?:canzone|brano|traccia|pezzo)"
_THE = r"(?:la\s+|il\s+|lo\s+|al\s+|alla\s+)"


def _skip(adj, after):
    """«[metti] la <adj> canzone», «[metti] la canzone <adj>», «metti la
    <adj>», «rimetti quella di prima». Never the bare adjective after the verb: «metti Prossima»."""
    return (rf"^{_LEAD}(?:{_PLAY}\s+)?(?:{_THE}?{adj}\s+{_SONG}"
            rf"|{_THE}?{_SONG}\s+(?:{adj}|{after})|{_THE}{adj}"
            rf"|quell[ao]\s+{after})\s*$")


# A spoken level: digits, or up to three words the number tables must read.
_LEVEL = r"\d+|[^\W\d_]+(?:\s+[^\W\d_]+){0,2}?"
_PERCENT = r"(?:\s*%|\s+per\s*cento)?\s*$"

PATTERNS = {
    # «tra 30 minuti ferma la musica»: the delay before the verb, where
    # ``sleep`` does not look. The router arms the timer only when the delay
    # reads as one, so «tra poco ferma la musica» still pauses.
    "sleep_first": c(rf"^{_LEAD}(?:tra|fra)\s+(.+?),?\s+"
                     r"(?:(?:spegni|ferma)(?:ti)?|stop|smetti(?:la)?|basta"
                     r"|interrompi|pausa|metti(?:\s+\w+){0,2}\s+in\s+pausa)\b.*$"),
    # «cambia canzone» and «(metti) un'altra canzone» are skips too — see
    # ``mood_another`` in it.py, which leaves them out for that reason.
    "next_explicit": c(_skip(r"(?:prossim[ao]|successiv[ao]|seguente)", "dopo")
                       + rf"|^{_LEAD}(?:cambia\s+(?:la\s+|il\s+)?{_SONG}"
                       rf"|(?:{_PLAY}\s+)?un['’]?\s*altr[ao]\s+{_SONG}"
                       r"|passa\s+oltre)\s*$"),
    "prev_explicit": c(_skip(r"precedente", r"(?:di\s+)?prima")),
    # «suona» is a play verb and also how the question is asked.
    "nowplaying_explicit": c(
        rf"^{_LEAD}(?:chi|(?:che\s+)?cosa|che|quale)\b.{{0,20}}\bsuona(?:no)?"
        rf"(?:\s+(?:adesso|ora|qui|in\s+questo\s+momento"
        rf"|(?:quest[ao]|il|la)\s*{_SONG}?))?\s*$"
        # who sings, whose it is, what it is called
        rf"|^{_LEAD}(?:chi\s+(?:(?:è|e['’]?)\s+che\s+|la\s+)?(?:canta|sta\s+cantando)"
        r"|chi\s+(?:è|e['’]?)\s+(?:(?:il|la)\s+cantante|l['’]\s*artista|il\s+gruppo)"
        r"|di\s+chi\s+(?:è|e['’]?)|(?:com['’]?\s*è\s+che|come)\s+si\s+(?:chiama|intitola)"
        r"|qual\s*['’]?\s*(?:è|e['’]?)\s+il\s+titolo|che\s+(?:brano|pezzo)\s+(?:è|e['’]?))"
        rf"(?:\s+(?:adesso|ora|quest[ao]|quest[ao]\s+{_SONG}|la\s+canzone"
        rf"|il\s+(?:brano|pezzo)|(?:di|della)\s+(?:questa\s+)?{_SONG}|qui))?\s*$"),
    # Italian negates an imperative with the infinitive, a different word;
    # «non voglio sentire X» is the one that still carries a play verb.
    "negated": c(rf"^{_LEAD}non\s+(?:(?:mi|ci|ti)\s+)?(?:voglio|vorrei"
                 r"|\w*(?:mett|suon|riprodu|ferm|spegn|interromp)\w*"
                 r"|far\w*\s+(?:partire|sentire|ascoltare))\b"),
    # Without «a», only behind the article: «metti Volume 4» is a record.
    "vol_set": c(rf"^{_LEAD}(?:(?:{_PLAY}\s+)?al?\s+(?P<at>mezzo|met[aà]|massimo"
                 r"|minimo|tutto)\s+volume\s*$|(?P<half>mezzo|massimo|minimo)\s+volume\s*$"
                 r"|(?:alza|aumenta|abbassa|diminuisci)(?:l[oa])?\s+(?:al|a|di)\s+"
                 r"(?P<verb>massimo|minimo|met[aà]|\d+)\s*$)"
                 rf"|^{_LEAD}(?:(?:{_PLAY}|imposta|porta|regola|fissa|alza"
                 r"|aumenta|abbassa|diminuisci)\s+)?"
                 rf"(?:(?:il\s+)?volume\s+(?:al|a|su)\s+(?P<to>{_LEVEL})"
                 r"|volume\s+(?P<end>massimo|minimo)"
                 rf"|il\s+volume\s+(?P<level>\d+)|(?<!\w\s)volume\s+(?P<bare>\d+))"
                 rf"{_PERCENT}"),
    # What it is set to was not read: say so, and never search for it. The word
    # after it is a closed list: «metti Il volume delle tue bugie» is a song.
    "vol_ask": c(rf"^{_LEAD}(?:(?:{_PLAY}|imposta|porta|regola|fissa)\s+)?"
                 r"(?:(?:il\s+)?volume\s+(?:al?|all['’]|sul?|come|pi[uù]|meno"
                 r"|troppo)\b.*|il\s+volume)\s*$"),
    # A pick with no article, read only while a list is open.
    "choose_bare": c(rf"^(?:(?:{_PLAY}|scegli|prendi|voglio)\s+)?([^\W_]+[°]?)\s*$"),
}
