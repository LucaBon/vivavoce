"""French phrases for how the music plays — see ``everyday_it.py`` for why each
is the whole sentence, and why «mets Shuffle» is still a song.

«le son» belongs here in both directions: «coupe le son» was read as a stop
and «remets le son» as ▶, so the music paused for whoever wanted silence for a
phone call. «coupe la musique» still pauses — it is the music that is named.

``_END`` steps over «en boucle» (``words_fr._ADV``), which is why «mets Time en
boucle» plays *Time*. What is repeated here is what has no name: «cette
chanson», «l'album».
"""

from __future__ import annotations

from .base import c
from .words_fr import _A, _END, _LEAD, _MOI, _PLAY, AP, acc

_START = rf"^(?:(?:{_LEAD}|non)[,\s]+)*"
_SONG = rf"(?:{acc('chanson')}|{acc('morceau')}|titre|piste)"
_THIS = rf"(?:(?:cette|ce|la|le)\s+{_SONG}|{acc('ça')}|(?:celle|celui)[\s-]ci)"
_THIS_ONE = rf"(?:(?:cette|ce)\s+{_SONG}|{acc('ça')}|(?:celle|celui)[\s-]ci)"
_IT = rf"(?:\s*-\s*(?:la|le|{acc('ça')})|\s+(?:la|le))"
_LOTS = (rf"(?:tout(?:es\s+les\s+{acc('chansons')}|e\s+la\s+(?:playlist|file))?"
         rf"|(?:tous\s+)?les\s+(?:{acc('chansons')}|{acc('morceaux')}|titres)"
         rf"|la\s+(?:musique|playlist|file(?:\s+d{AP}\s*attente)?|liste)"
         rf"|l{AP}\s*album|le\s+disque)")
_PUT = (r"(?:(?:re)?m(?:ets|et)|(?:tu\s+(?:peux|pourrais)|(?:peux|pourrais)[\s-]tu)"
        r"\s+(?:re)?mettre)")
_ON = rf"(?:active|lance|{acc('démarre')}|m(?:ets|et))"
_OFF = (rf"(?:{acc('désactive')}|{acc('arrête')}|{acc('enlève')}|retire|coupe|annule"
        rf"|{acc('éteins')}|stoppe|stop)")
_RANDOM = (rf"(?:(?:la\s+)?lecture\s+{acc('aléatoire')}|(?:le\s+)?mode\s+(?:{acc('aléatoire')}"
           rf"|shuffle)"
           rf"|l{AP}\s*{acc('aléatoire')}|le\s+shuffle)")
_LOOP = (rf"(?:(?:la\s+)?{acc('répétition')}|la\s+boucle|le\s+repeat"
         rf"|(?:le\s+)?mode\s+(?:{acc('répétition')}|boucle))")
_IN_LOOP = rf"en\s+(?:boucle|{acc('répétition')}|repeat|loop)"
_SOUND = rf"(?:le\s+(?:son|volume)|l{AP}\s*audio)"
_MUTE = r"(?:la\s+sourdine|le\s+(?:mode\s+)?(?:muet|silencieux|mute))"
_BEGIN = (rf"(?:(?:depuis\s+le|du|au|{acc('dès')}\s+le|{_A}\s+partir\s+du)\s+"
          rf"(?:{acc('début')}|commencement)|{_A}\s+{acc('zéro')})")
_AGAIN = rf"(?:recommence|reprends|repars|{acc('redémarre')})"
_FAVS = (rf"(?:aux|{_A}\s+(?:mes|la\s+liste\s+des)|dans\s+(?:mes|les)|parmi\s+(?:mes|les)|en)\s+"
         rf"(?:favoris?|{acc('préférés')}|{acc('préférées')}|coups\s+de\s+{acc('cœur')})")
_KEEP = rf"(?:r?ajoute|{_PUT}|sauvegarde|enregistre|garde)"

PATTERNS = {
    "shuffle_off": c(rf"{_START}(?:{_OFF}\s+{_RANDOM}"
                     rf"|{acc('arrête')}\s+de\s+{acc('mélanger')}(?:\s+{_LOTS})?"
                     rf"|(?:ne\s+)?{acc('mélange')}\s+(?:plus|pas)(?:\s+{_LOTS})?"
                     rf"|(?:{_PLAY})\s*{_MOI}\s+{_LOTS}\s+dans\s+l{AP}\s*ordre){_END}"),
    "shuffle_on": c(rf"{_START}(?:{_ON}\s+{_RANDOM}|shuffle|{acc('aléatoire')}|(?:lecture"
                    rf"|mode)\s+{acc('aléatoire')}"
                    rf"|(?:(?:{_PLAY})\s*{_MOI}\s+)?(?:{_LOTS}\s+)?en\s+(?:mode\s+|lecture\s+)?(?:{acc('aléatoire')}|shuffle)"
                    rf"|(?:{_PLAY})\s*{_MOI}\s+{_LOTS}\s+(?:au\s+hasard|dans\s+le\s+{acc('désordre')})"
                    rf"|{acc('mélange')}(?:{_IT}|\s+{_LOTS})?){_END}"),
    "repeat_off": c(rf"{_START}(?:{_OFF}\s+{_LOOP}"
                    rf"|{acc('arrête')}\s+de\s+{acc('répéter')}(?:\s+(?:{_LOTS}|{_THIS}))?"
                    rf"|(?:ne\s+)?{acc('répète')}\s+(?:plus|pas)(?:\s+(?:{_LOTS}|{_THIS}))?"
                    rf"|plus\s+de\s+{acc('répétition')}){_END}"),
    "repeat_all": c(rf"{_START}(?:{acc('répète')}\s+{_LOTS}|{_ON}\s+{_LOOP}"
                    rf"|(?:{_PLAY})\s*{_MOI}\s+{_LOTS}\s+{_IN_LOOP}){_END}"),
    "repeat_one": c(rf"{_START}(?:{acc('répète')}(?:{_IT}|\s+{_THIS})?"
                    rf"|(?:(?:{_PLAY})\s*(?:{_MOI}\s+{_THIS}|{_IT}|{_MOI})\s+)?{_IN_LOOP}){_END}"),
    "unmute": c(rf"{_START}(?:{_PUT}\s+(?:le\s+son|l{AP}\s*audio)|remets?\s+le\s+volume"
                rf"|(?:(?:r)?allume|active|{acc('réactive')}|{acc('rétablis')}|redonne|rends)\s*{_MOI}\s+{_SOUND}"
                rf"|{_OFF}\s+{_MUTE}){_END}"),
    "mute": c(rf"{_START}(?:{_OFF}\s+{_SOUND}|muet|silence|sourdine|mute"
              rf"|(?:active|{_PUT})\s+{_MUTE}"
              rf"|{_PUT}\s*(?:{_IT}|\s+(?:le\s+son|la\s+musique))?\s+en\s+(?:mode\s+)?(?:sourdine|muet|silencieux|mute)"
              rf"){_END}"),
    "restart": c(rf"{_START}(?:{_AGAIN}(?:{_IT}|\s+{_THIS})?\s+{_BEGIN}"
                 rf"|(?:{_PLAY})\s*(?:{_IT}|{_MOI}\s+{_THIS_ONE})\s+{_BEGIN}"
                 rf"|(?:remets?|rejoue|relance)\s+{_THIS}\s+{_BEGIN}|(?:encore\s+)?(?:depuis\s+le|du)\s+{acc('début')}"
                 rf"|(?:recommence|rejoue|relance|remets?)(?:{_IT}|\s+cette\s+{acc('chanson')}|\s+ce\s+(?:{acc('morceau')}|titre))"
                 rf"|(?:reviens|retourne|retour)\s+au\s+{acc('début')}(?:\s+(?:de\s+la\s+{acc('chanson')}|du\s+(?:{acc('morceau')}|titre)))?"
                 rf"){_END}"),
    "favorite_add": c(rf"{_START}(?:{_KEEP}(?:{_IT}|\s+{_THIS})?\s+{_FAVS}"
                      rf"|j{AP}\s*(?:aime|adore)(?:\s+(?:bien|beaucoup))?\s+{_THIS}[,\s]+(?:et\s+)?"
                      rf"(?:garde|sauvegarde|enregistre|ajoute){_IT}"
                      rf"|(?:sauvegarde|enregistre)(?:{_IT}|\s+(?:cette\s+{acc('chanson')}|ce\s+(?:{acc('morceau')}|titre)))){_END}"),
    "favorite_other": c(rf"{_START}{_KEEP}\s+.+\s+{_FAVS}{_END}"),
    "help": c(rf"{_START}(?:aide(?:[\s-]+moi)?|help|au\s+secours|{_A}\s+l{AP}\s*aide"
              rf"|qu{AP}?\s*est[\s-]?ce\s+que\s+tu\s+(?:sais|peux)\s+faire|que\s+(?:sais|peux)[\s-]tu\s+faire"
              rf"|tu\s+(?:sais|peux)\s+faire\s+quoi|qu{AP}?\s*est[\s-]?ce\s+que\s+je\s+peux\s+(?:te\s+)?(?:dire|demander|faire)"
              rf"|que\s+puis[\s-]je\s+(?:te\s+)?(?:dire|demander|faire)|quelles\s+sont\s+les\s+commandes"
              rf"|comment\s+{acc('ça')}\s+marche){_END}"),
}
