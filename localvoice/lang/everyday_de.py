"""German phrases for how the music plays — see ``everyday_it.py`` for why each
is the whole sentence, and why «spiel Shuffle» is still a song.

The verb splits here too: «mach den Ton WIEDER aus», «stell es bitte stumm».
What may stand in between is ``words_de._ADV``, the pack's one list. «Ton» is
not in ``_DEVICE`` for this file's reason: turning the sound off is not
stopping the music.
"""

from __future__ import annotations

from .base import c
from .words_de import _ADV, _LEAD, _WANT

_SONG = r"(?:lied|song|st(?:ü|ue)ck|titel|track)"
_THIS = rf"(?:(?:das|den|dieses|diesen)\s+{_SONG}|das|dies(?:es)?|es)"
_THIS_ONE = rf"(?:diese[sn]\s+{_SONG}|das|dies(?:es)?|es)"
#: «spiel das Lied Von vorn» may be a title; with «noch mal» it is not.
_LOTS = (r"(?:alles|(?:die|alle|meine)\s+(?:lieder|songs|titel|tracks|st(?:ü|ue)cke)"
         r"|die\s+(?:musik|playlist|warteschlange|platte)|das\s+album)")
_DO = r"(?:(?:mach|schalt|stell|dreh)e?)"
_A = rf"(?:{_ADV}\s+)*"
_RANDOM = (r"(?:zufallswiedergabe|zufallsmodus|shuffle|zuf(?:ä|ae)llige\s+(?:wiedergabe"
           r"|reihenfolge))")
_IN_RANDOM = (r"(?:in\s+zuf(?:ä|ae)lliger\s+reihenfolge|zuf(?:ä|ae)llig|im\s+zufallsmodus"
              r"|durcheinander)")
_LOOP = r"(?:wiederholung|wiederholen|dauerschleife|endlosschleife|schleife)"
_IN_LOOP = r"(?:in\s+(?:der\s+)?(?:dauer|endlos)?schleife|auf\s+(?:wiederholung|repeat)|im\s+loop)"
_AGAIN = r"(?:noch\s*mals?|nochmals|wieder|erneut)"
_START = r"(?:ganz\s+)?(?:von\s+(?:vorne?|(?:ganz\s+)?anfang(?:\s+an)?)|vom\s+anfang(?:\s+an)?)"
_FAVS = r"(?:zu|in|bei|unter)\s+(?:den\s+|die\s+|meinen\s+|meine\s+)?favoriten"
_KEEP = r"(?:f(?:ü|ue)ge?|packe?|nimm|setze?|lege?|speicher[en]?|speichere|merke?)"
_MUTING = r"(?:die\s+)?stummschaltung"

PATTERNS = {
    "shuffle_off": c(rf"^{_LEAD}(?:(?:die\s+)?{_RANDOM}\s+{_A}(?:aus(?:schalten|machen)?|beenden"
                     rf"|deaktivieren)"
                     rf"|{_DO}\s+(?:(?:die|den|das)\s+)?{_RANDOM}\s+{_A}aus|nicht\s+(?:mehr\s+)?mischen"
                     rf"|h(?:ö|oe)re?\s+{_A}auf\s+zu\s+mischen|misch(?:e)?\s+(?:{_LOTS}\s+)?nicht(?:\s+mehr)?"
                     rf"|(?:spiele?\s+(?:{_LOTS}\s+)?)?(?:der\s+reihe\s+nach|in\s+(?:der\s+)?normaler?\s+reihenfolge))\s*$"),
    "shuffle_on": c(rf"^{_LEAD}(?:(?:die\s+)?{_RANDOM}(?:\s+{_A}(?:an|ein|aktivieren"
                    rf"|starten)(?:schalten|machen)?)?"
                    rf"|{_DO}\s+(?:(?:die|den|das)\s+)?{_RANDOM}\s+{_A}(?:an|ein)"
                    rf"|misch(?:e)?(?:\s+{_ADV})*(?:\s+{_LOTS})?(?:\s+{_ADV})*(?:\s+durch)?"
                    rf"|{_LOTS}\s+(?:durch)?mischen"
                    rf"|spiele?\s+{_A}{_LOTS}\s+{_IN_RANDOM}(?:\s+ab)?|spiele?\s+in\s+zuf(?:ä|ae)lliger\s+reihenfolge"
                    rf"|{_IN_RANDOM})\s*$"),
    "repeat_off": c(rf"^{_LEAD}(?:(?:die\s+)?{_LOOP}\s+{_A}(?:aus(?:schalten|machen)?|beenden"
                    rf"|deaktivieren)"
                    rf"|{_DO}\s+(?:die\s+)?{_LOOP}\s+{_A}aus|(?:{_THIS}\s+)?nicht\s+(?:mehr\s+)?wiederholen"
                    rf"|h(?:ö|oe)re?\s+{_A}auf\s+zu\s+wiederholen"
                    rf"|wiederhole?\s+(?:(?:{_LOTS}|{_THIS})\s+)?nicht(?:\s+mehr)?)\s*$"),
    "repeat_all": c(rf"^{_LEAD}(?:wiederhole?\s+{_A}{_LOTS}|{_LOTS}\s+wiederholen"
                    rf"|(?:die\s+)?wiederholung\s+{_A}(?:an|ein)(?:schalten)?|{_DO}\s+(?:die\s+)?wiederholung\s+{_A}(?:an|ein)"
                    rf"|(?:spiele?|{_DO})\s+{_A}{_LOTS}\s+{_IN_LOOP}(?:\s+ab)?)\s*$"),
    "repeat_one": c(rf"^{_LEAD}(?:wiederhole?(?:\s+{_ADV})*(?:\s+{_THIS})?(?:\s+{_ADV})*"
                    rf"|{_THIS}\s+wiederholen|(?:(?:spiele?|{_DO})\s+{_A})?{_THIS}\s+{_A}{_IN_LOOP}(?:\s+ab)?"
                    rf"|(?:spiele?\s+)?{_IN_LOOP}|{_WANT}\s+{_THIS}\s+{_IN_LOOP}\s+(?:ab)?spielen)\s*$"),
    "unmute": c(rf"^{_LEAD}(?:(?:den\s+)?ton\s+{_A}(?:an|ein)(?:schalten|machen|stellen)?"
                rf"|{_DO}\s+{_A}(?:den\s+)?ton\s+{_A}(?:an|ein)|nicht\s+(?:mehr\s+)?stumm(?:\s*schalten)?|entstummen?"
                rf"|{_MUTING}\s+{_A}(?:aus(?:schalten)?|auf(?:heben)?|deaktivieren|beenden)"
                rf"|(?:{_DO}\s+{_MUTING}\s+{_A}aus|hebe?\s+{_MUTING}\s+{_A}auf))\s*$"),
    "mute": c(rf"^{_LEAD}(?:(?:auf\s+)?stumm(?:\s*(?:schalten|stellen|machen))?|lautlos|mute|ruhe"
              rf"|{_DO}\s+{_A}(?:(?:es|(?:die|das|den)\s+(?:musik|radio|anlage|ton|lautsprecher))\s+)?{_A}"
              r"(?:auf\s+)?(?:stumm|lautlos)"
              rf"|(?:den\s+)?ton\s+{_A}(?:aus|ab|weg)(?:schalten|machen|stellen|drehen)?"
              rf"|{_DO}\s+{_A}(?:den\s+)?ton\s+{_A}(?:aus|ab|weg)"
              rf"|{_MUTING}(?:\s+{_A}(?:an|ein)(?:schalten)?)?)\s*$"),
    "restart": c(rf"^{_LEAD}(?:(?:{_THIS}\s+)?(?:{_AGAIN}\s+)?{_START}(?:\s+(?:anfangen|beginnen"
                 rf"|spielen|abspielen))?"
                 rf"|(?:fange?|beginne?)\s+{_A}(?:mit\s+dem\s+{_SONG}\s+)?(?:{_AGAIN}\s+)?{_START}(?:\s+an)?"
                 rf"|(?:spiele?|starte?|lege?|{_DO})\s+{_A}(?:{_THIS_ONE}\s+{_A}|(?:{_THIS}\s+{_A})?{_AGAIN}\s+){_START}(?:\s+(?:ab|an|auf|los))?"
                 rf"|spiele?\s+{_A}{_THIS}\s+{_A}{_AGAIN}(?:\s+ab)?"
                 rf"|{_WANT}\s+{_THIS}\s+{_A}{_AGAIN}(?:\s+{_START})?\s+(?:ab)?(?:spielen|h(?:ö|oe)ren)|starte?\s+{_THIS}\s+neu|{_THIS}\s+neu\s*starten"
                 rf"|(?:geh(?:e)?\s+)?zur(?:ü|ue)ck\s+(?:zum|an\s+den)\s+anfang(?:\s+des\s+(?:liedes|songs|titels))?)\s*$"),
    "favorite_add": c(rf"^{_LEAD}(?:{_KEEP}\s+{_A}(?:{_THIS}\s+)?{_A}{_FAVS}(?:\s+(?:hinzu|auf"
                      rf"|ab))?"
                      rf"|(?:{_THIS}\s+)?{_FAVS}(?:\s+(?:hinzuf(?:ü|ue)gen|aufnehmen|speichern))?"
                      rf"|{_THIS}\s+(?:gef(?:ä|ae)llt\s+mir(?:\s+(?:sehr|gut))*|mag\s+ich)[,\s]+(?:und\s+)?"
                      rf"(?:merke?|speicher[en]?|speichere)\s+(?:(?:es|das|dir|mir|{_THIS})\s*)+"
                      rf"|(?:merke?\s+dir|speicher[en]?|speichere)\s+(?:das|dieses|den|diesen)\s+{_SONG})\s*$"),
    "favorite_other": c(rf"^{_LEAD}{_KEEP}\s+.+\s+{_FAVS}(?:\s+(?:hinzu|auf|ab))?\s*$"),
    "help": c(rf"^{_LEAD}(?:hilfe|hilf\s+mir|help|was\s+kannst\s+du(?:\s+(?:alles|so|denn"
              rf"|noch))*(?:\s+(?:machen|tun))?"
              r"|was\s+kann\s+ich(?:\s+(?:alles|so|denn|hier|dir|dich))*\s+(?:sagen|fragen|machen|tun)"
              r"|welche\s+(?:befehle|kommandos)(?:\s+(?:gibt\s+es|kennst\s+du|verstehst\s+du))?"
              r"|wie\s+funktionier(?:st\s+du|t\s+(?:das|es)))\s*$"),
}
