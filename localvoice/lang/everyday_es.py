"""Spanish phrases for how the music plays — see ``everyday_it.py`` for why
each is the whole sentence, and why «pon Shuffle» is still a song.

«el sonido» belongs here in both directions, as «le son» does in French:
«quita el sonido» paused the music. «quita la música» still does. «silencia»
is here too, whatever follows it: it asks for silence, not for a stop.
"""

from __future__ import annotations

from .base import c
from .words_es import _CL, _END, _LEAD, _PLAY, acc

_START = rf"^(?:(?:{_LEAD}|no)[,\s]+)*"
_SONG = rf"(?:{acc('canción')}|tema|pista)"
_THIS = rf"(?:(?:esta|este|la|el)\s+{_SONG}|est[aeo])"
#: «pon la canción En silencio» insists on a title: after the verb, THIS one.
_THIS_ONE = rf"(?:est[ae]\s+{_SONG}|est[aeo])"
_CAN = rf"(?:puedes|{acc('podrías')})"
_LOTS = (rf"(?:todo|(?:todas\s+las|las|mis)\s+canciones|(?:todos\s+)?los\s+temas"
         rf"|(?:toda\s+)?la\s+(?:{acc('música')}|cola|lista(?:\s+de\s+{acc('reproducción')})?|playlist)"
         rf"|el\s+(?:{acc('álbum')}|disco))")
_ON = rf"(?:{acc('activa')}{_CL}|{acc('pon')}{_CL}|enciende{_CL})"
_OFF = (rf"(?:{acc('desactiva')}{_CL}|{acc('quita')}{_CL}|{acc('apaga')}{_CL}|{acc('para')}"
        rf"|cancela{_CL})")
_RANDOM = (rf"(?:(?:el\s+)?modo\s+(?:aleatorio|shuffle)|(?:la\s+)?{acc('reproducción')}\s+aleatoria"
           r"|el\s+(?:aleatorio|shuffle))")
_LOOP = rf"(?:(?:la\s+|el\s+modo\s+)?{acc('repetición')}|el\s+(?:bucle|repeat|loop))"
_IN_LOOP = rf"en\s+(?:bucle|{acc('repetición')}|repeat|loop)"
_SOUND = r"el\s+(?:sonido|volumen|audio)"
_BEGIN = r"(?:(?:desde|por)\s+el\s+(?:principio|comienzo|inicio)|desde\s+cero)"
_PONLA = rf"(?:{acc('pon')}|{acc('reproduce')}|{acc('toca')})(?:me|nos)?l[ao]"
_FAVS = r"(?:a|en|entre)\s+(?:mis\s+|los\s+)?(?:favoritos|preferidos)"
_KEEP = (rf"(?:{acc('añade')}|{acc('agrega')}|{acc('guarda')}|{acc('mete')}|{acc('pon')}"
         rf"|{acc('incluye')}|{_CAN}\s+(?:{acc('añadir')}|agregar|guardar|meter|poner)){_CL}")

PATTERNS = {
    "shuffle_off": c(rf"{_START}(?:{_OFF}\s+{_RANDOM}|deja\s+de\s+(?:mezclar"
                     rf"|barajar)(?:\s+{_LOTS})?"
                     rf"|(?:no\s+)?(?:mezcles|barajes)(?:\s+{acc('más')})?(?:\s+{_LOTS})?(?:\s+{acc('más')})?"
                     rf"|(?:{_PLAY})\s+(?:{_LOTS}\s+en\s+orden(?:\s+normal)?|en\s+orden\s+normal)){_END}"),
    "shuffle_on": c(rf"{_START}(?:{_ON}\s+{_RANDOM}|shuffle|aleatorio|modo\s+aleatorio"
                    rf"|{acc('reproducción')}\s+aleatoria"
                    rf"|(?:(?:{_PLAY})\s+)?(?:{_LOTS}\s+)?en\s+(?:modo\s+|orden\s+)?(?:aleatorio|shuffle)"
                    rf"|(?:{_PLAY})\s+{_LOTS}\s+al\s+azar"
                    rf"|(?:{acc('mezcla')}|{acc('baraja')}){_CL}(?:\s+{_LOTS})?){_END}"),
    "repeat_off": c(rf"{_START}(?:{_OFF}\s+{_LOOP}|deja\s+de\s+repetir(?:l[ao])?(?:\s+(?:{_LOTS}"
                    rf"|{_THIS}))?"
                    rf"|(?:no\s+)?(?:l[ao]\s+)?repitas(?:\s+{acc('más')})?(?:\s+(?:{_LOTS}|{_THIS}))?(?:\s+{acc('más')})?){_END}"),
    "repeat_all": c(rf"{_START}(?:{acc('repite')}\s+{_LOTS}|{_ON}\s+{_LOOP}"
                    rf"|(?:{_PLAY})\s+{_LOTS}\s+{_IN_LOOP}){_END}"),
    "repeat_one": c(rf"{_START}(?:{acc('repite')}{_CL}(?:\s+{_THIS})?"
                    rf"|(?:(?:{_PLAY})\s+(?:{_THIS_ONE}\s+)?)?{_IN_LOOP}){_END}"),
    "unmute": c(rf"{_START}(?:vuelve\s+a\s+(?:poner|activar|encender){_CL}\s+{_SOUND}"
                rf"|(?:{acc('pon')}|{acc('activa')}|enciende|devuelve|recupera|restaura){_CL}\s+el\s+(?:sonido|audio)"
                rf"|reactiva\s+{_SOUND}|{_OFF}\s+el\s+(?:silencio|mute|modo\s+silencio)|desmutea|desilencia){_END}"),
    # «pon En silencio» may be a title: with the verb, the thing is named.
    "mute": c(rf"{_START}(?:silencio|mute|mutea{_CL}|enmudece|(?:en\s+)?modo\s+silencio"
              rf"|{acc('silencia')}{_CL}(?:\s+(?:todo|la\s+(?:{acc('música')}|radio)|{_SOUND}))?"
              rf"|(?:{_PONLA}|{_CAN}\s+ponerl[ao]|(?:{acc('pon')}|{_CAN}\s+poner){_CL}\s+(?:la\s+{acc('música')}|{_SOUND}))\s+en\s+(?:silencio|mute|modo\s+silencio)"
              rf"|(?:{acc('quita')}|{acc('apaga')}|corta|{acc('para')}|{acc('detén')}|{acc('desactiva')}){_CL}\s+{_SOUND}){_END}"),
    "restart": c(rf"{_START}(?:(?:empieza|comienza|reinicia|arranca"
                 rf"|{acc('repite')}){_CL}(?:\s+{_THIS})?\s+"
                 rf"(?:de\s+nuevo\s+|otra\s+vez\s+)?{_BEGIN}|reinicia{_CL}(?:\s+{_THIS})?"
                 rf"|(?:{_PLAY})\s+{_THIS_ONE}\s+(?:de\s+nuevo\s+|otra\s+vez\s+)?{_BEGIN}"
                 rf"|{_PONLA}\s+(?:de\s+nuevo\s+|otra\s+vez\s+)?{_BEGIN}"
                 rf"|(?:otra\s+vez\s+|de\s+nuevo\s+)?{_BEGIN}|vuelve\s+a\s+empezar(?:\s+(?:{_THIS}|{_BEGIN}))?"
                 rf"|vuelve\s+a\s+poner(?:l[ao]|\s+est[ae]\s+{_SONG})"
                 rf"|vuelve\s+al\s+(?:principio|comienzo|inicio)(?:\s+(?:de\s+la\s+{acc('canción')}|del\s+tema))?){_END}"),
    "favorite_add": c(rf"{_START}(?:{_KEEP}(?:\s+{_THIS})?\s+{_FAVS}"
                      rf"|me\s+(?:gusta|encanta)(?:\s+mucho)?(?:\s+{_THIS})?[,\s]+(?:y\s+)?(?:{acc('guarda')}|{acc('añade')})(?:me)?l[ao]"
                      rf"|{acc('guarda')}(?:me)?(?:l[ao]|\s+est[ae]\s+{_SONG})){_END}"),
    "favorite_other": c(rf"{_START}{_KEEP}\s+.+\s+{_FAVS}{_END}"),
    "help": c(rf"{_START}(?:ayuda|{acc('ayúdame')}|help|{acc('qué')}\s+(?:puedes|sabes)\s+hacer"
              rf"|{acc('qué')}\s+(?:te\s+)?puedo\s+(?:decir|pedir|preguntar|hacer)(?:te)?"
              rf"|{acc('qué')}\s+comandos\s+(?:hay|tienes|entiendes|conoces)"
              rf"|{acc('cómo')}\s+funcionas?(?:\s+esto)?){_END}"),
}
