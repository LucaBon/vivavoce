"""German phrases for the transport that carry a play verb, and the volume by
number. See ``transport_it.py`` for why each is anchored to the whole
sentence, and why that lets it run before the ``is_play`` gate."""

from __future__ import annotations

from .base import c
from .words_de import _LEAD

_PLAY = (r"(?:spiel(?:e|en)?|leg(?:e)?|mach(?:e)?|starte?|h(?:ö|oe)r(?:e)?"
         r"|ich\s+(?:will|m(?:ö|oe)chte))")
_SONG = r"(?:lied|song|st(?:ü|ue)ck|titel|track)"


def _skip(adj):
    """«spiel das nächste Lied», «mach das nächste Lied an», «spiel den
    nächsten». The noun or the article has to be there."""
    return (rf"^{_LEAD}(?:{_PLAY}\s+)?(?:mir\s+)?"
            rf"(?:(?:d(?:as|en|ie|er)\s+)?{adj}\w*\s+{_SONG}"
            rf"|d(?:as|en|ie|er)\s+{adj}\w*)"
            r"(?:\s+(?:an|auf|ab|h(?:ö|oe)ren))?\s*$")


_LEVEL = r"\d+|[^\W\d_]+(?:[\s-]+[^\W\d_]+){0,2}?"
_LOUD = r"(?:lautst(?:ä|ae)rke|volumen)"

PATTERNS = {
    # The delay said before the verb — see transport_it.py.
    "sleep_first": c(rf"^{_LEAD}in\s+(.+?),?\s+(?:bitte\s+)?(?:(?:die|das|den)\s+)?"
                     r"(?:stopp?\w*|pausier\w*|pause|h(?:ö|oe)r\w*\s+auf"
                     r"|(?:mach|schalt)\w*\b.*\baus|aufh(?:ö|oe)ren"
                     r"|(?:musik|radio|anlage)\s+(?:aus\w*|stopp\w*))\b.*$"),
    "next_explicit": c(_skip(r"n(?:ä|ae)chst")
                       + rf"|^{_LEAD}(?:(?:wechs(?:el|le)\s+(?:das|den)\s+{_SONG})"
                       rf"|(?:{_PLAY}\s+)?(?:mal\s+)?(?:ein(?:en)?\s+)?ander(?:es|en|er)\s+"
                       rf"{_SONG}(?:\s+(?:an|auf|h(?:ö|oe)ren))?)\s*$"),
    # «das letzte Lied» is not here: it may be the album's last.
    "prev_explicit": c(_skip(r"(?:vorherig|vorig)")
                       + rf"|^{_LEAD}(?:{_PLAY}\s+)?(?:das\s+{_SONG}\s+davor"
                       rf"|(?:das|das\s+{_SONG})\s+von\s+(?:vorhin|eben))\s*$"),
    "nowplaying_explicit": c(
        rf"^{_LEAD}(?:wer|was|welche[sr]?\s+{_SONG})\s+spiel(?:t|st\s+du)"
        rf"(?:\s+(?:das|gerade|jetzt|da|hier|diese[sn]?|den))*(?:\s+{_SONG})?\s*$"
        # who sings, whose it is, what it is called
        rf"|^{_LEAD}(?:von\s+wem\s+(?:ist|stammt)|wie\s+hei(?:ß|ss)t"
        rf"|wessen\s+{_SONG}\s+ist|wer\s+ist|welche[sr]?\s+{_SONG}\s+ist)"
        rf"\s+(?:das|d(?:er|ie)\s+(?:s(?:ä|ae)nger(?:in)?|band|interpret(?:in)?"
        rf"|k(?:ü|ue)nstler(?:in)?|gruppe)|(?:das|der|diese[rs]?)(?:\s+{_SONG})?)"
        r"(?:\s+(?:hier|gerade|jetzt|da))?\s*$"),
    # Only the split stops, whose negator sits inside the verb. «spiel nicht
    # X» stays a search: «Nicht von dieser Welt» is a record.
    "negated": c(rf"^{_LEAD}(?:(?:mach|schalt)\w*\b.*\bnicht\s+aus"
                 r"|h(?:ö|oe)r\w*\b.*\bnicht\s+auf(?:\s+zu\s+\w+)?"
                 r"|(?:stopp?\w*|pausier\w*)\b.*\bnicht"
                 r"|(?:.*\s)?nicht\s+(?:stopp\w*|anhalten|aufh(?:ö|oe)ren"
                 r"|aus(?:machen|schalten)|pausieren))\s*$"),
    "vol_set": c(rf"^{_LEAD}(?:(?:(?:stell|setz|mach|dreh|spiel)(?:e)?\s+"
                 r"(?:(?:die\s+musik|das|es)\s+)?)?(?:auf|mit)\s+"
                 rf"(?P<at>(?:halbe|volle|maximale|minimale)r?)\s+{_LOUD}"
                 rf"|(?P<half>halbe|volle|maximale|minimale)\s+{_LOUD}"
                 rf"|(?:die\s+)?{_LOUD}\s+(?P<end>halb|voll|maximal|minimal|maximum))\s*$"
                 rf"|^{_LEAD}(?:(?:stell(?:e)?|setz(?:e)?|mach(?:e)?|dreh(?:e)?"
                 rf"|regel|regle)\s+)?(?:(?:die\s+|das\s+)?{_LOUD}\s+(?:aufs?|bis|zum?)\s+"
                 rf"(?P<to>{_LEVEL})|(?:die\s+|das\s+){_LOUD}\s+(?P<level>\d+)"
                 rf"|(?<!\w\s){_LOUD}\s+(?P<bare>\d+))(?:\s*%|\s+prozent)?"
                 r"(?:\s+(?:hoch|runter|rauf|herunter|stellen|setzen))?\s*$"),
    # What it is set to was not read — see transport_it.py.
    "vol_ask": c(rf"^{_LEAD}(?:(?:stell|setz|mach|dreh|regel|regle)(?:e)?\s+)?"
                 rf"(?:die\s+|das\s+)?{_LOUD}\s+(?:aufs?|bis|zum?|wie|so)\b.*$"),
    "choose_bare": c(rf"^(?:(?:{_PLAY}|nimm|w(?:ä|ae)hl(?:e)?)\s+)?([^\W_]+)\s*$"),
}
