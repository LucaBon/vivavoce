"""Italian phrases for how the music plays: shuffle, repeat, mute, start over,
favourites, help. Folded into the pack by ``__init__.py``, one file per
language.

**Every pattern is the whole sentence**, so it can be read before the play
verbs: «metti in ordine casuale» was looked for as a title, and found one.
**After a play verb the bare word is still a title** — «metti Shuffle», «metti
Mute», «metti Da capo» — so there each pattern wants the thing it acts on
(«questa canzone da capo») or the preposition («in ordine casuale»). THIS
song, not THE song: «metti la canzone Da capo» is how one insists on a title.

**The negated forms are the "off" ones**: «non mischiare più», «smetti di
ripetere», which would otherwise reach the pause.
"""

from __future__ import annotations

from .base import c
from .words_it import _LEAD, _PLAY

_SONG = r"(?:canzone|brano|traccia|pezzo)"
_THIS_ONE = rf"quest[ao](?:\s+{_SONG})?"
_THIS = rf"(?:{_THIS_ONE}|(?:la|il)\s+{_SONG})"
_LOTS = (r"(?:(?:tutt[ei]\s+)?(?:le\s+canzoni|i\s+brani|i\s+pezzi)|tutto|tutta?\s+la\s+coda"
         r"|la\s+(?:musica|coda|playlist)|l['’]\s*album|il\s+disco)")
_OFF = r"(?:disattiva|disabilita|togli|leva|spegni|annulla|ferma)"
_ON = r"(?:attiva|abilita|accendi|avvia)"
_RANDOM = (r"(?:(?:la\s+)?riproduzione\s+casuale|l['’]\s*ordine\s+casuale"
           r"|(?:la\s+)?modalit[aà]\s+(?:casuale|shuffle)|(?:lo\s+)?shuffle)")
_LOOP = r"(?:(?:la\s+)?ripetizione|(?:il\s+)?(?:repeat|loop))"
_SOUND = r"(?:l['’]\s*audio|il\s+(?:suono|sonoro|volume))"
_START = r"(?:da\s*c+apo|dall['’]\s*inizio|dal\s+principio)"
_FAVS = r"(?:ai|nei|tra\s+i|fra\s+i)\s+(?:miei\s+)?preferiti"
_CAN = r"(?:puoi|potresti)"
_KEEP = (r"(?:aggiungi|metti|salva|inserisci|memorizza"
         rf"|{_CAN}\s+(?:aggiunger|metter|salvar|inserir)e?)")

PATTERNS = {
    "shuffle_off": c(rf"^{_LEAD}(?:{_OFF}\s+{_RANDOM}|basta\s+(?:shuffle|mischiare)"
                     rf"|(?:shuffle|riproduzione\s+casuale)\s+(?:off|spent[ao])"
                     rf"|(?:smetti\s+di|non)\s+(?:mischiare|mescolare)(?:\s+{_LOTS})?(?:\s+pi[uù])?"
                     rf"|(?:ri)?metti\s+(?:{_LOTS}\s+in\s+ordine(?:\s+normale)?|in\s+ordine\s+normale))\s*$"),
    "shuffle_on": c(rf"^{_LEAD}(?:{_ON}\s+{_RANDOM}|(?:shuffle|riproduzione\s+casuale)(?:\s+on)?"
                    rf"|{_PLAY}\s+(?:la\s+riproduzione\s+casuale|riproduzione\s+casuale|lo\s+shuffle)"
                    rf"|(?:{_PLAY}\s+)?(?:{_LOTS}\s+)?in\s+(?:ordine\s+casuale"
                    r"|mod(?:o|alit[aà])\s+(?:casuale|shuffle)|riproduzione\s+casuale|shuffle)"
                    rf"|{_PLAY}\s+{_LOTS}\s+a\s+caso"
                    rf"|(?:mischia|mescola)(?:l[aei])?(?:\s+{_LOTS})?)\s*$"),
    "repeat_off": c(rf"^{_LEAD}(?:{_OFF}\s+{_LOOP}|(?:ripetizione|repeat|loop)\s+(?:off|spent[ao])"
                    rf"|(?:smetti\s+di|non|basta)\s+ripeter(?:e|l[ao])(?:\s+(?:{_THIS}|{_LOTS}))?"
                    r"(?:\s+pi[uù])?)\s*$"),
    "repeat_all": c(rf"^{_LEAD}(?:ripeti\s+{_LOTS}|{_ON}\s+{_LOOP}"
                    rf"|{_PLAY}\s+{_LOTS}\s+in\s+(?:loop|ripetizione|repeat))\s*$"),
    "repeat_one": c(rf"^{_LEAD}(?:ripeti(?:l[ao])?(?:\s+{_THIS})?(?:\s+(?:ancora|sempre"
                    rf"|all['’]\s*infinito))?"
                    rf"|(?:{_PLAY}\s+(?:{_THIS_ONE}\s+)?|mettil[ao]\s+)?in\s+(?:loop|ripetizione|repeat))\s*$"),
    "unmute": c(rf"^{_LEAD}(?:{_OFF}\s+(?:il\s+)?(?:muto|mute)|smuta"
                rf"|(?:riattiva|riaccendi|rimetti|ridammi|ripristina)\s+{_SOUND}"
                r"|(?:attiva|accendi|metti)\s+l['’]\s*audio)\s*$"),
    # «metti muto» and not «metti Mute»: the second is a title.
    "mute": c(rf"^{_LEAD}(?:muto|mute|silenzio|fai\s+silenzio|ammutolisci"
              rf"|(?:metti(?:l[ao])?|attiva|{_CAN}\s+metter(?:e|l[ao]))\s+(?:(?:in|su|a|il)\s+)?muto"
              r"|metti(?:l[ao])?\s+in\s+(?:mute|silenzioso)"
              r"|silenzia(?:l[ao]|ti)?(?:\s+(?:tutto|la\s+(?:musica|radio)|lo\s+stereo"
              rf"|l['’]\s*impianto|{_SOUND}))?"
              rf"|(?:togli|leva|spegni|disattiva|stacca|azzera)\s+{_SOUND})\s*$"),
    "restart": c(rf"^{_LEAD}(?:(?:ricomincia|riparti|riprendi|inizia|comincia)(?:l[ao])?"
                 rf"(?:\s+{_THIS})?\s+{_START}|ricomincia(?:l[ao]|\s+{_THIS})"
                 rf"|{_PLAY}\s+{_THIS_ONE}\s+{_START}|{_PLAY}\s+dall['’]\s*inizio"
                 rf"|(?:ri)?mettil[ao]\s+{_START}|rimetti(?:l[ao]|\s+questa(?:\s+{_SONG})?)"
                 rf"|(?:di\s+nuovo\s+)?{_START}"
                 rf"|torna\s+all['’]\s*inizio(?:\s+(?:della\s+canzone|del\s+(?:brano|pezzo)))?)\s*$"),
    "favorite_add": c(rf"^{_LEAD}(?:{_KEEP}(?:mi)?(?:l[ao])?(?:\s+{_THIS})?\s+{_FAVS}"
                      rf"|(?:mi\s+piace(?:\s+{_THIS})?[,\s]+)?salval[ao]|salva\s+{_THIS})\s*$"),
    # Naming another one: said, not searched for — «metti Time nei preferiti»
    # would play it.
    "favorite_other": c(rf"^{_LEAD}{_KEEP}\s+.+\s+{_FAVS}\s*$"),
    "help": c(rf"^{_LEAD}(?:aiuto|aiutami|help|(?:che\s+)?cosa\s+(?:sai|puoi)\s+fare"
              rf"|che\s+sai\s+fare"
              r"|(?:che\s+)?cosa\s+(?:ti\s+)?posso\s+(?:dir(?:e|ti)|chieder(?:e|ti)|fare)"
              r"|(?:quali|che)\s+(?:sono\s+i\s+)?comandi(?:\s+(?:hai|conosci|capisci|ci\s+sono))?"
              r"|come\s+funzion[ai])\s*$"),
}
